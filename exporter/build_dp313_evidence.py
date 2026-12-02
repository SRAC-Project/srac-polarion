"""Combine previously retrieved evidence; no new Polarion requests."""
import hashlib
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

root = Path(__file__).resolve().parents[1] / 'outputs'
parser = argparse.ArgumentParser(description='Consolidate DP-313 REST and SOAP evidence with explicit signature verification limits.')
parser.add_argument('--rest-dir', type=Path, default=root / 'DP-313-signatures')
parser.add_argument('--soap-dir', type=Path, default=root / 'DP-313-SOAP')
parser.add_argument('--output', type=Path, default=root / 'DP-313-consolidated-evidence.json')
args = parser.parse_args()
rest, soap = args.rest_dir, args.soap_dir


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(data):
    return hashlib.sha256(data).hexdigest()


manifest = load(rest / 'sha256-manifest.json')
for name, expected in manifest.items():
    assert digest((rest / name).read_bytes()) == expected, name

record = load(rest / 'evidence-record.json')
checks = load(soap / 'soap-check-results.json')
assert (record['projectId'], record['objectId']) == ('drivepilot', 'DP-313')
assert (checks['project'], checks['workItem']) == ('drivepilot', 'DP-313')
assert all(entry['success'] for entry in checks['checks'].values())
historical = checks['checks']['historical-1']['response']['queryWorkItemsInRevisionReturn']
assert historical['id'] == 'DP-313' and historical['@uri'].endswith('%1')
baseline = checks['checks']['queryBaselines']['response']['queryBaselinesReturn']
revision = checks['checks']['revision-1']['response']['getRevisionReturn']
history = checks['checks']['generateHistory']['response']['generateHistoryReturn']

files = []
source_paths = {}
for directory in (rest, soap):
    for path in sorted(directory.iterdir()):
        if path.is_file():
            data = path.read_bytes()
            name = directory.name + '/' + path.name
            if name in source_paths:
                raise ValueError('Source directories must have different names')
            source_paths[name] = path
            files.append({'name': name, 'sha256': digest(data),
                          'encoding': 'utf-8', 'content': data.decode('utf-8')})

payload = {
    'format': 'srac-polarion-consolidated-evidence', 'formatVersion': '0.2',
    'schemaStatus': 'Repository proof-of-concept format; external SRAC schema conformance has not been validated.',
    'assembledAt': datetime.now(timezone.utc).isoformat(),
    'source': {'system': 'Polarion', 'instance': record['sourceInstance'],
               'projectId': record['projectId'], 'objectId': record['objectId']},
    'summary': {
        'title': record['title'], 'objectType': record['objectType'], 'status': record['status'],
        'parentRelationships': [{key: link.get(key) for key in ('sourceArtifact', 'targetArtifact', 'role', 'direction', 'suspect', 'targetRevision')}
                                for link in record['links'] if link.get('role') == 'parent'],
        'approvals': [{key: approval.get(key) for key in ('approver', 'state', 'approvalChangeTime', 'timeConfidence')}
                      for approval in record['approvals']],
        'historicalRevision': {'revision': '1', 'method': 'SOAP queryWorkItemsInRevision',
                               'workItemUri': historical['@uri'], 'status': historical['status']['id']},
        'baseline': {'id': baseline['id'], 'name': baseline['name'],
                     'revision': baseline['baseRevision'], 'baseObjectUri': baseline['baseObjectURI'],
                     'snapshotRetrievalSucceeded': checks['checks']['baseline-snapshot-1']['success']},
        'approvalTiming': {'status': 'unknown', 'timestamp': None,
                           'reason': 'History contains only a creation/import entry with no approval field changes.',
                           'historyEntryCount': 1, 'historyEntryRevision': history['revision']},
        'importCommit': {'revision': revision['name'], 'timestamp': revision['created'],
                         'message': revision['message'], 'isApprovalTimestamp': False},
        'signatureEvidence': {
            'approvalRecordsObserved': len(record['signatureEvidence']['approvalRecords']),
            'eSignCommentsObserved': len(record['signatureEvidence']['eSignComments']),
            'verified': ['API-returned approval fields', 'API-returned e-sign comment title, content, author, and creation time'],
            'unknown': ['signer authentication', 'actual signing time', 'approval transition time', 'signature validity', 'signed content binding'],
        },
    },
    'capabilities': [
        {'capability': label, 'result': result, 'support': support}
        for label, result, support in (
            ('REST Authentication', 'Success', 'Successful authenticated REST work item response.'),
            ('SOAP Authentication', 'Success', 'logInWithToken and hasSubject=true.'),
            ('DP-313 Retrieval', 'Success', 'REST and SOAP work item responses.'),
            ('Parent Relationship', 'Success', 'Outgoing parent link to drivepilot/DP-312.'),
            ('Approval Retrieval', 'Success', 'Approved state for rProject.'),
            ('Historical Revision', 'Success', 'DP-313 retrieved at revision 1 only.'),
            ('Baseline Discovery', 'Success', 'Version 1.0, ID 1, baseRevision 1.'),
            ('Approval Timing', 'Unknown', 'No approval transition in available history.'),
            ('Signature Supporting Evidence', 'Extracted', 'Approval records and heuristic e-sign comment matches retrieved through REST; full source resources preserved.'),
            ('Workflow Signatures', 'Unsupported for Work Item in installed SDK', 'Native workflow-signature extraction unavailable for IWorkItem; source claims are preserved separately.'),
            ('Signature Validation', 'Unknown', 'No validated signing audit trail, signer authentication, signing time, or signature/content binding.'),
        )
    ],
    'provenance': {
        'assemblyMethod': 'Offline consolidation of previous read-only REST export and SOAP diagnostic responses.',
        'retrievalMethods': ['REST', 'SOAP'],
        'rest': load(rest / 'provenance-report.json'), 'soapCheckedAt': checks['checkedAt'],
        'crossProtocolSnapshotConsistency': 'unverified',
        'currentRestResolvedRevision': record['resolvedRevision'],
        'soapHistoricalRevision': '1',
        'restSourceManifestVerifiedBeforeAssembly': True,
        'soapSourceHashesEstablishedAtAssembly': True,
    },
    'limitations': [
        'This file preserves retrieved installation data, including imported Polarion demo data; it does not establish production project provenance.',
        'REST and SOAP were retrieved at different times; historical SOAP revision 1 does not resolve the revision of the earlier REST response.',
        'The installed SDK states queryWorkItemsInRevision searches current work items and returns historical values; items deleted since that revision are omitted.',
        'Baseline discovery and retrieval at its base revision do not establish complete baseline or collection membership.',
        'A comment titled Item was e-signed is retained as source content, not validated as an electronic or workflow signature.',
        'Approval time is unknown; the import commit timestamp must not be substituted for an approval event timestamp.',
        'This is an evidence bundle, not a certification, trusted timestamp, or digitally signed attestation.',
    ],
    'restEvidenceRecord': record,
    'signatureEvidence': record['signatureEvidence'],
    'restCoverageReport': load(rest / 'coverage-report.json'),
    'soapDiagnosticResults': checks,
    'embeddedSourceFiles': files,
}


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


bundle = {'payload': payload, 'integrity': {
    'algorithm': 'SHA-256', 'scope': 'payload',
    'serialization': 'UTF-8 JSON using Python json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False); no BOM or trailing newline.',
    'sha256': digest(canonical(payload)),
    'meaning': 'Detects byte changes when compared with a trusted digest; does not independently establish authenticity or completeness.',
}}
target = args.output
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')

# Verify the saved artifact and every embedded file independently of the writer.
saved = load(target)
assert digest(canonical(saved['payload'])) == saved['integrity']['sha256']
for entry in saved['payload']['embeddedSourceFiles']:
    assert digest(entry['content'].encode(entry['encoding'])) == entry['sha256'], entry['name']
for entry in saved['payload']['embeddedSourceFiles']:
    assert source_paths[entry['name']].read_bytes() == entry['content'].encode('utf-8')
print(json.dumps({'file': str(target), 'bytes': target.stat().st_size,
                  'embeddedFiles': len(files), 'payloadSha256': saved['integrity']['sha256'],
                  'verification': 'passed'}))
