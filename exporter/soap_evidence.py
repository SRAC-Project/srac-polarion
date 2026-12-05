"""Read-only, session-based SOAP history and baseline evidence retrieval."""
from datetime import datetime, timezone
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPCookieProcessor, HTTPRedirectHandler
import xml.etree.ElementTree as ET

ENV = 'http://schemas.xmlsoap.org/soap/envelope/'
XSI = 'http://www.w3.org/2001/XMLSchema-instance'
ALLOWED = {
    'SessionWebService': {'logInWithToken', 'endSession'},
    'TrackerWebService': {'getWorkItemById', 'isHistoryAvailable', 'generateHistory',
                          'getRevisions', 'getRevision', 'queryWorkItemsInRevision',
                          'queryBaselines', 'queryWorkItemsInBaseline'},
}


def now():
    return datetime.now(timezone.utc).isoformat()


def local(tag):
    return tag.rsplit('}', 1)[-1]


def xml_value(node):
    if node.get('{'+XSI+'}nil') == 'true':
        return None
    if not list(node):
        return node.text
    result = {'@'+local(k): v for k, v in node.attrib.items()}
    grouped = {}
    for child in node:
        grouped.setdefault(local(child.tag), []).append(xml_value(child))
    result.update({key: values[0] if len(values) == 1 else values for key, values in grouped.items()})
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class SoapClient:
    def __init__(self, base_url, token):
        parsed = urlsplit(base_url)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError('SOAP base URL must be an HTTP(S) application URL without credentials, query, or fragment')
        self.base = base_url.rstrip('/')
        self.token = token
        self.opener = build_opener(NoRedirect(), HTTPCookieProcessor(CookieJar()))
        self.session_header = None
        self.logged_in = False
        self.responses = []

    def call(self, service, method, params=()):
        if method not in ALLOWED.get(service, set()):
            raise ValueError('SOAP operation is outside the read-only allowlist')
        envelope = ET.Element('{'+ENV+'}Envelope')
        header = ET.SubElement(envelope, '{'+ENV+'}Header')
        if self.session_header is not None:
            header.append(ET.fromstring(ET.tostring(self.session_header)))
        body = ET.SubElement(envelope, '{'+ENV+'}Body')
        operation = ET.SubElement(body, '{http://ws.polarion.com/'+service+'-impl}'+method)
        for key, val in params:
            node = ET.SubElement(operation, key)
            if val is None:
                node.set('{'+XSI+'}nil', 'true')
            else:
                node.text = str(val)
        req = Request(self.base+'/ws/services/'+service,
                      data=ET.tostring(envelope, encoding='utf-8', xml_declaration=True),
                      headers={'Content-Type': 'text/xml; charset=utf-8', 'SOAPAction': '""'}, method='POST')
        try:
            with self.opener.open(req, timeout=45) as response:
                status, content = response.status, response.read(20 * 1024 * 1024 + 1)
        except HTTPError as exc:
            status, content = exc.code, exc.read(20 * 1024 * 1024 + 1)
        if len(content) > 20 * 1024 * 1024 or b'<!DOCTYPE' in content.upper():
            raise RuntimeError('SOAP response exceeded the size limit or contains a prohibited DTD')
        try:
            root = ET.fromstring(content)
        except ET.ParseError:
            raise RuntimeError(f'SOAP HTTP {status}: response is not valid XML') from None
        response_body = root.find('{'+ENV+'}Body')
        if response_body is None or len(response_body) != 1:
            raise RuntimeError('SOAP response has no single response body')
        fault = response_body.find('{'+ENV+'}Fault')
        if fault is not None:
            message = next((n.text for n in fault.iter() if local(n.tag) == 'faultstring'), 'SOAP fault') or 'SOAP fault'
            for secret in (self.token, self.session_header.text if self.session_header is not None else None):
                if secret:
                    message = message.replace(secret, '[REDACTED]')
            raise RuntimeError(f'SOAP {method} HTTP {status}: {message}')
        result = response_body[0]
        if status != 200 or local(result.tag) != method+'Response':
            raise RuntimeError(f'Unexpected SOAP {method} response (HTTP {status})')
        response_header = root.find('{'+ENV+'}Header')
        if response_header is not None:
            for node in response_header:
                if local(node.tag).lower() == 'sessionid':
                    self.session_header = node
        values = [xml_value(n) for n in result if local(n.tag) == method+'Return']
        # Never retain authentication requests, session headers, cookies, or login responses.
        if service != 'SessionWebService':
            self.responses.append({'service': service, 'method': method, 'parameters': list(params),
                                   'retrievedAt': now(), 'httpStatus': status,
                                   'bodyXml': ET.tostring(response_body, encoding='unicode')})
        return values

    def login(self):
        self.call('SessionWebService', 'logInWithToken', [('mechanism', 'AccessToken'), ('username', None), ('token', self.token)])
        self.logged_in = True

    def close(self):
        try:
            if self.logged_in:
                self.call('SessionWebService', 'endSession')
        finally:
            self.logged_in = False
            self.session_header = None


def literal(value):
    return '"' + value.replace('\\', '\\\\').replace('"', '\\"') + '"'


def retrieve_soap_evidence(client, project, item, history_limit=10, baseline_limit=10, revisions=()):
    if history_limit < 0 or baseline_limit < 0:
        raise ValueError('SOAP retrieval limits cannot be negative')
    evidence = {
        'status': 'partial', 'projectId': project, 'objectId': item, 'startedAt': now(),
        'authentication': 'unknown', 'historyAvailable': None, 'history': [], 'availableRevisions': [],
        'historicalWorkItems': [], 'baselines': [], 'baselineSnapshots': [], 'revisionMetadata': [],
        'approvalTiming': {'status': 'unknown', 'timestamp': None,
                           'reason': 'History is preserved as evidence; approval event timing is not inferred.'},
        'errors': [], 'checks': {},
        'limits': {'historicalSnapshots': history_limit, 'baselineSnapshots': baseline_limit},
        'limitations': [
            'Historical queries search current work items and return historical values; subsequently deleted items may be omitted.',
            'Baseline discovery and snapshots at base revisions do not prove complete baseline or collection membership.',
            'History dates are repository observations, not automatically approval or signature times.',
            'SOAP and REST observations are separate; a SOAP revision never silently resolves an unversioned REST response.',
        ],
    }

    def attempt(method, params=()):
        try:
            values = client.call('TrackerWebService', method, params)
            evidence['checks'][method] = 'success'
            return values
        except (OSError, RuntimeError, ValueError) as exc:
            evidence['errors'].append({'method': method, 'message': str(exc)})
            evidence['checks'][method] = 'partial_or_failed'
            return None

    query = 'project.id:'+literal(project)+' AND id:'+literal(item)

    def snapshots(method, rev):
        arg = 'baselineRevision' if method == 'queryWorkItemsInBaseline' else 'revision'
        params = [('query', query), ('sort', 'id'), (arg, rev)] + [('fields', field) for field in ('id', 'title', 'description', 'status', 'approvals', 'linkedWorkItems', 'linkedWorkItemsDerived')]
        rows = attempt(method, params)
        if rows is None:
            return {'revision': rev, 'status': 'unavailable', 'workItems': []}
        valid = [row for row in rows if isinstance(row, dict) and row.get('id') == item
                 and f'/{project}${{WorkItem}}{item}%' in row.get('@uri', '')
                 and row.get('@uri', '').endswith('%'+str(rev))
                 and row.get('@unresolvable') != 'true']
        if len(valid) != len(rows):
            evidence['errors'].append({'method': method, 'message': 'Snapshot response identity or revision mismatch; rejected unverified rows.'})
        return {'revision': rev, 'status': 'retrieved' if len(valid) == 1 and len(valid) == len(rows) else
                'not_returned' if not rows else 'invalid_response', 'workItems': valid}

    try:
        client.login()
        evidence['authentication'] = 'success'
        current = attempt('getWorkItemById', [('projectId', project), ('workitemId', item)])
        current = current[0] if current and len(current) == 1 else None
        if not isinstance(current, dict) or current.get('id') != item or (current.get('project') or {}).get('id') != project or current.get('@unresolvable') == 'true':
            raise RuntimeError('SOAP work item identity could not be verified')
        uri = current.get('@uri')
        if not uri:
            raise RuntimeError('SOAP work item URI is missing')
        evidence['workItemUri'] = uri
        available = attempt('isHistoryAvailable')
        evidence['historyAvailable'] = available in (['true'], ['1']) if available is not None else None
        if evidence['historyAvailable']:
            evidence['history'] = attempt('generateHistory', [('workitemURI', uri), ('ignoredFields', None), ('fieldOrder', None)]) or []
        evidence['availableRevisions'] = attempt('getRevisions', [('in0', uri)]) or []
        wanted = list(dict.fromkeys(str(r) for r in (revisions or evidence['availableRevisions'])))
        if not revisions and all(rev.isdigit() for rev in wanted):
            wanted.sort(key=int, reverse=True)
        evidence['historicalSnapshotsTruncated'] = len(wanted) > history_limit
        for rev in wanted[:history_limit]:
            evidence['historicalWorkItems'].append(snapshots('queryWorkItemsInRevision', rev))
        baselines = attempt('queryBaselines', [('query', 'project.id:'+literal(project)), ('sort', 'id')])
        if baselines is not None:
            for baseline in baselines:
                if not isinstance(baseline, dict) or (baseline.get('project') or {}).get('id') != project or baseline.get('@unresolvable') == 'true':
                    evidence['errors'].append({'method': 'queryBaselines', 'message': 'Baseline identity could not be verified; rejected row.'})
                    continue
                evidence['baselines'].append(baseline)
        baseline_revisions = list(dict.fromkeys(str(b['baseRevision']) for b in evidence['baselines'] if b.get('baseRevision')))
        evidence['baselineSnapshotsTruncated'] = len(baseline_revisions) > baseline_limit
        for rev in baseline_revisions[:baseline_limit]:
            evidence['baselineSnapshots'].append(snapshots('queryWorkItemsInBaseline', rev))
        repository = uri.removeprefix('subterra:data-service:objects:/').split('/', 1)[0]
        for rev in list(dict.fromkeys(wanted[:history_limit] + baseline_revisions[:baseline_limit])):
            metadata = attempt('getRevision', [('repositoryName', repository), ('revisionId', rev)])
            for row in metadata or []:
                if isinstance(row, dict) and str(row.get('name')) == rev and row.get('repositoryName') == repository and row.get('@unresolvable') != 'true':
                    evidence['revisionMetadata'].append(row)
                else:
                    evidence['errors'].append({'method': 'getRevision', 'message': 'Revision metadata identity mismatch; rejected row.'})
        evidence['status'] = 'retrieved' if not evidence['errors'] else 'partial'
    except (OSError, RuntimeError, ValueError) as exc:
        if evidence['authentication'] == 'unknown':
            evidence['authentication'] = 'failed'
        evidence['errors'].append({'method': 'session_or_identity', 'message': str(exc)})
    finally:
        try:
            client.close()
        except (OSError, RuntimeError, ValueError) as exc:
            evidence['errors'].append({'method': 'endSession', 'message': str(exc)})
            evidence['status'] = 'partial'
        evidence['finishedAt'] = now()
        evidence['sourceResponses'] = client.responses
    return evidence
