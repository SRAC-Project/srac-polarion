"""Read-only Polarion REST/SOAP to SRAC proof-of-concept exporter (Python 3.10+)."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from signature_evidence import signature_evidence
from soap_evidence import SoapClient, retrieve_soap_evidence


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Client:
    def __init__(self, base_url, token):
        self.base = base_url.rstrip('/') + '/rest/v1/'
        self.token = token
        self.opener = build_opener(NoRedirect())
        self.responses = []

    def get(self, url):
        url = urljoin(self.base, url)
        if (urlsplit(url).scheme, urlsplit(url).netloc) != (urlsplit(self.base).scheme, urlsplit(self.base).netloc) or not urlsplit(url).path.startswith(urlsplit(self.base).path):
            raise ValueError('Refusing API link outside the configured server/API root')
        request = Request(url, headers={'Authorization': 'Bearer ' + self.token, 'Accept': 'application/json'}, method='GET')
        try:
            with self.opener.open(request, timeout=60) as response:
                body = json.load(response)
        except HTTPError as exc:
            hints = {401: 'Check the personal access token.', 403: 'Check REST GET and project read permissions.', 404: 'Check project/work item identity.', 503: 'Enable com.siemens.polarion.rest.enabled=true, restart Polarion, and wait for startup.'}
            raise RuntimeError(f'HTTP {exc.code}: {hints.get(exc.code, "Polarion request failed.")}') from None
        if not isinstance(body, dict) or body.get('errors') or 'data' not in body:
            raise RuntimeError('Polarion returned an invalid or error response')
        self.responses.append({'url': url, 'retrievedAt': datetime.now(timezone.utc).isoformat(), 'body': body})
        return body

    def collect(self, url):
        rows, seen = [], set()
        while url:
            url = urljoin(self.base, url)
            if url in seen:
                raise RuntimeError('Pagination loop detected')
            seen.add(url)
            body = self.get(url)
            if not isinstance(body['data'], list):
                raise RuntimeError('Expected a list response')
            rows.extend(body['data'])
            next_link = body.get('links', {}).get('next')
            if isinstance(next_link, dict):
                next_link = next_link.get('href')
            url = urljoin(url, next_link) if next_link else None
        return rows


def relation(row, name):
    return row.get('relationships', {}).get(name, {}).get('data') or {}


def map_link(row, direction):
    attrs = row.get('attributes', {})
    source, target = relation(row, 'sourceWorkItem'), relation(row, 'workItem')
    # Backlink resources anchor sourceWorkItem at the queried item and workItem
    # at its incoming neighbour. Normalize actual edge direction explicitly.
    if direction == 'incoming':
        source, target = target, source
    project, _, item = target.get('id', '').partition('/')
    return {'sourceArtifact': source.get('id'), 'targetArtifact': target.get('id'),
            'targetProject': project or None, 'targetObject': item or None,
            'targetRevision': attrs.get('revision') if direction == 'outgoing' else None, 'role': attrs.get('role'),
            'direction': direction, 'suspect': attrs.get('suspect'), 'sourceResource': row}


def export(client, project, item, revision=None, soap_client=None, history_limit=10, baseline_limit=10, history_revisions=()):
    path = f'projects/{quote(project, safe="")}/workitems/{quote(item, safe="")}'
    query = {'fields[workitems]': '@all'}
    if revision:
        query['revision'] = revision
    raw = client.get(path + '?' + urlencode(query))['data']
    if raw.get('id') != f'{project}/{item}':
        raise RuntimeError('Response identity differs from requested work item')
    if raw.get('meta', {}).get('errors'):
        raise RuntimeError('The work item contains resource-level errors')
    resolved = raw.get('revision')
    if revision and str(resolved) != revision:
        raise RuntimeError('Response revision differs from requested revision')
    attrs = raw.get('attributes', {})
    record = {'sourceInstance': client.base.removesuffix('/rest/v1/'), 'projectId': project,
              'objectId': item, 'objectType': attrs.get('type'), 'resolvedRevision': resolved,
              'extractionTime': datetime.now(timezone.utc).isoformat(), 'title': attrs.get('title'),
              'status': attrs.get('status'), 'description': attrs.get('description'),
              'sourceAttributes': attrs, 'sourceRelationships': raw.get('relationships', {}),
              'links': [], 'approvals': []}
    coverage = {'artifactIdentity': 'complete' if resolved else 'partial', 'workItems': 'partial',
                'relationships': 'partial', 'approvalStatus': 'partial',
                **{key: 'unavailable' for key in ('collections', 'baselines', 'approvalTiming', 'workflowSignatures', 'electronicSignatures')}}
    gaps = ['REST-only export; collections, baselines, approval timing, and native workflow signatures are not extracted. Supporting signature evidence is extracted from approval records and matching comments.',
            'The export is not a certification or a claim of complete project evidence.']
    if not resolved:
        gaps.append('No source revision returned; related requests cannot be pinned to the same revision.')
    def fetch(endpoint, kind):
        params = {f'fields[{kind}]': '@all', 'page[size]': '100'}
        if resolved:
            params['revision'] = resolved
        try:
            rows = client.collect(path + '/' + endpoint + '?' + urlencode(params))
            valid = not any(row.get('meta', {}).get('errors') for row in rows)
            if not valid:
                gaps.append(endpoint + ': resource-level errors returned; raw evidence retained.')
            return rows, valid
        except (RuntimeError, URLError, ValueError) as exc:
            gaps.append(endpoint + ': ' + str(exc))
            return [], False
    outgoing, out_ok = fetch('linkedworkitems', 'linkedworkitems')
    incoming, in_ok = fetch('backlinkedworkitems', 'linkedworkitems')
    record['links'] = [map_link(row, direction) for rows, direction in ((outgoing, 'outgoing'), (incoming, 'incoming')) for row in rows]
    approvals, approval_ok = fetch('approvals', 'workitem_approvals')
    record['approvals'] = [{'approver': relation(row, 'user').get('id'),
                            'state': row.get('attributes', {}).get('status'),
                            'approvalChangeTime': None, 'approvalChangeSource': None,
                            'timeConfidence': 'unknown', 'evidenceSource': 'Polarion REST approvals',
                            'sourceResource': row} for row in approvals]
    coverage['approvalStatus'] = 'complete' if approval_ok else 'partial'
    comments, comments_ok = fetch('comments', 'workitem_comments')
    record['comments'] = comments
    record['signatureEvidence'] = signature_evidence(project, item, approvals, comments,
                                                     approval_ok, comments_ok, record['extractionTime'])
    coverage['signatureSupportingEvidence'] = 'partial'
    coverage['comments'] = 'complete' if comments_ok else 'partial'
    gaps.append('API-observed approvals and e-sign comments are supporting evidence only. Signer authentication, signing time, signed content binding, and signature validity remain unknown.')
    # Only internal traceability links are queried; external and OSLC links remain out of scope.
    gaps.append('Relationship coverage includes internal incoming/outgoing work item links only; external and OSLC links are not extracted.')
    if out_ok and in_ok:
        coverage['relationships'] = 'partial'
    provenance = {key: record[key] for key in ('sourceInstance', 'projectId', 'resolvedRevision', 'extractionTime')}
    provenance.update(sourceSystem='Polarion', artifact=item, retrievalMethod='REST',
                      requestedRevision=revision, revisionConsistency='pinned' if resolved else 'unverified')
    scope = 'Single work item, REST only'
    if soap_client is not None:
        soap = retrieve_soap_evidence(soap_client, project, item, history_limit, baseline_limit, history_revisions)
        record['soapEvidence'] = soap
        coverage['baselineDiscovery'] = ('partial' if any(e['method'] == 'queryBaselines' for e in soap['errors'])
                                         else 'complete' if soap['checks'].get('queryBaselines') == 'success' else 'unavailable')
        coverage['baselines'] = 'partial' if soap['baselines'] else 'unavailable'
        coverage['historicalWorkItems'] = ('partial' if soap['historicalWorkItems'] else 'unavailable')
        coverage['approvalHistory'] = ('partial' if soap['history'] else 'unavailable')
        gaps[0] = 'REST/SOAP export; historical snapshots, raw history, and project baseline discovery supplement REST evidence. Baseline membership, collections, approval event timing, and native workflow signatures are not fully extracted.'
        gaps.extend(soap['limitations'])
        gaps.extend('SOAP '+error['method']+': '+error['message'] for error in soap['errors'])
        provenance.update(retrievalMethod='REST + SOAP', soapAuthentication=soap['authentication'],
                          soapStartedAt=soap['startedAt'], soapFinishedAt=soap['finishedAt'],
                          soapHistoricalRevisions=[s['revision'] for s in soap['historicalWorkItems'] if s['status'] == 'retrieved'],
                          crossProtocolSnapshotConsistency='unverified')
        scope = 'Single work item, REST + SOAP history and baseline discovery'
    return record, {'evidenceScope': scope, 'coverage': coverage, 'notes': gaps}, provenance


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def single_evidence(record, coverage, provenance, responses):
    payload = {'format': 'srac-polarion-consolidated-evidence', 'formatVersion': '0.3',
               'schemaStatus': 'Repository proof-of-concept format; external SRAC schema conformance is unvalidated.',
               'assembledAt': datetime.now(timezone.utc).isoformat(),
               'evidenceRecord': record, 'coverageReport': coverage, 'provenance': provenance,
               'restResponses': responses,
               'verificationMeaning': 'API observations are preserved as evidence. Signature validity and unknown event times are not inferred.'}
    return {'payload': payload, 'integrity': {'algorithm': 'SHA-256', 'scope': 'payload',
            'serialization': 'UTF-8 JSON using Python json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False), without trailing newline.',
            'sha256': hashlib.sha256(canonical(payload)).hexdigest(),
            'meaning': 'Integrity check, not a digital signature or independent proof of authenticity/completeness.'}}


def verify_single_evidence(bundle):
    if hashlib.sha256(canonical(bundle['payload'])).hexdigest() != bundle['integrity']['sha256']:
        raise ValueError('Consolidated evidence payload digest mismatch')


def write_outputs(directory, record, coverage, provenance, responses):
    directory.mkdir(parents=True, exist_ok=False)
    payloads = {'evidence-record.json': record, 'coverage-report.json': coverage,
                'provenance-report.json': provenance, 'raw-responses.json': responses,
                'consolidated-evidence.json': single_evidence(record, coverage, provenance, responses)}
    hashes = {}
    for name, payload in payloads.items():
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
        (directory / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    (directory / 'sha256-manifest.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')
    verify_single_evidence(json.loads((directory / 'consolidated-evidence.json').read_text(encoding='utf-8')))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://localhost/polarion')
    parser.add_argument('--project', required=True)
    parser.add_argument('--work-item', required=True)
    parser.add_argument('--revision')
    parser.add_argument('--with-soap', action='store_true', help='Retrieve SOAP history, historical snapshots, and project baselines in the same run')
    parser.add_argument('--history-limit', type=int, default=10, help='Maximum historical snapshots (default: 10)')
    parser.add_argument('--baseline-limit', type=int, default=10, help='Maximum unique baseline-revision snapshots (default: 10)')
    parser.add_argument('--history-revision', action='append', default=[], help='Explicit SOAP historical revision; repeatable, otherwise use available revisions')
    parser.add_argument('--token-file', type=Path, help='Local token file; alternatively set POLARION_TOKEN')
    parser.add_argument('--output', required=True, type=Path, help='New output directory; existing exports are never overwritten')
    args = parser.parse_args()
    try:
        if args.history_limit < 0 or args.baseline_limit < 0:
            raise ValueError('SOAP retrieval limits cannot be negative')
        if args.history_revision and not args.with_soap:
            raise ValueError('--history-revision requires --with-soap')
        token = args.token_file.read_text(encoding='utf-8-sig').strip() if args.token_file else os.environ.get('POLARION_TOKEN', '').strip()
        if not token:
            raise ValueError('Provide --token-file or set POLARION_TOKEN')
        if args.output.exists():
            raise ValueError('Output directory already exists; choose a new directory')
        client = Client(args.base_url, token)
        soap_client = SoapClient(args.base_url, token) if args.with_soap else None
        record, coverage, provenance = export(client, args.project, args.work_item, args.revision, soap_client,
                                              args.history_limit, args.baseline_limit, args.history_revision)
        write_outputs(args.output, record, coverage, provenance, client.responses)
        print(f'Exported {args.project}/{args.work_item} (REST revision: {record["resolvedRevision"] or "unverified"}) to {args.output}')
        if soap_client is not None:
            soap = record['soapEvidence']
            print(f'SOAP: {soap["status"]}; {len(soap["historicalWorkItems"])} historical snapshot attempts; {len(soap["baselines"])} baselines discovered.')
        return 0
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f'Export failed: {str(exc).replace(locals().get("token") or "TOKEN_NOT_SET", "[REDACTED]")}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
