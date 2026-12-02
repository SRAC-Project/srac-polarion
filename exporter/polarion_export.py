"""Read-only Polarion REST to SRAC proof-of-concept exporter (Python 3.10+)."""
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
    project, _, item = target.get('id', '').partition('/')
    return {'sourceArtifact': source.get('id'), 'targetArtifact': target.get('id'),
            'targetProject': project or None, 'targetObject': item or None,
            'targetRevision': attrs.get('revision'), 'role': attrs.get('role'),
            'direction': direction, 'suspect': attrs.get('suspect'), 'sourceResource': row}


def export(client, project, item, revision=None):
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
    gaps = ['REST-only export; collections, baselines, approval timing, and signatures are not extracted.',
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
    # Only internal traceability links are queried; external and OSLC links remain out of scope.
    gaps.append('Relationship coverage includes internal incoming/outgoing work item links only; external and OSLC links are not extracted.')
    if out_ok and in_ok:
        coverage['relationships'] = 'partial'
    provenance = {key: record[key] for key in ('sourceInstance', 'projectId', 'resolvedRevision', 'extractionTime')}
    provenance.update(sourceSystem='Polarion', artifact=item, retrievalMethod='REST',
                      requestedRevision=revision, revisionConsistency='pinned' if resolved else 'unverified')
    return record, {'evidenceScope': 'Single work item, REST only', 'coverage': coverage, 'notes': gaps}, provenance


def write_outputs(directory, record, coverage, provenance, responses):
    directory.mkdir(parents=True, exist_ok=False)
    payloads = {'evidence-record.json': record, 'coverage-report.json': coverage,
                'provenance-report.json': provenance, 'raw-responses.json': responses}
    hashes = {}
    for name, payload in payloads.items():
        data = (json.dumps(payload, indent=2, ensure_ascii=False) + '\n').encode('utf-8')
        (directory / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    (directory / 'sha256-manifest.json').write_text(json.dumps(hashes, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base-url', default='http://localhost/polarion')
    parser.add_argument('--project', required=True)
    parser.add_argument('--work-item', required=True)
    parser.add_argument('--revision')
    parser.add_argument('--token-file', type=Path, help='Local token file; alternatively set POLARION_TOKEN')
    parser.add_argument('--output', required=True, type=Path, help='New output directory; existing exports are never overwritten')
    args = parser.parse_args()
    try:
        token = args.token_file.read_text(encoding='utf-8-sig').strip() if args.token_file else os.environ.get('POLARION_TOKEN', '').strip()
        if not token:
            raise ValueError('Provide --token-file or set POLARION_TOKEN')
        if args.output.exists():
            raise ValueError('Output directory already exists; choose a new directory')
        client = Client(args.base_url, token)
        record, coverage, provenance = export(client, args.project, args.work_item, args.revision)
        write_outputs(args.output, record, coverage, provenance, client.responses)
        print(f'Exported {args.project}/{args.work_item} revision {record["resolvedRevision"]} to {args.output}')
        return 0
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(f'Export failed: {str(exc).replace(locals().get("token") or "TOKEN_NOT_SET", "[REDACTED]")}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
