"""Read-only live validation across existing Polarion demo projects."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

parser = argparse.ArgumentParser(description='Read-only release validation; defaults to drivepilot/DP-313 through DP-317.')
parser.add_argument('--repo', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--base-url', default='http://localhost/polarion')
parser.add_argument('--token-file', type=Path)
parser.add_argument('--item', action='append', help='Project/work-item pair; repeat to override the default five-item release cohort')
args = parser.parse_args()
sys.path.insert(0, str(args.repo / 'exporter'))
from polarion_export import Client, export, write_outputs, verify_single_evidence
from soap_evidence import SoapClient

token = (args.token_file or args.repo / 'temp/polarion-token.txt').read_text(encoding='utf-8-sig').strip()
base = args.base_url
args.output.mkdir(parents=True, exist_ok=False)
results = []


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


cases = [pair.split('/') for pair in args.item] if args.item else [('drivepilot', 'DP-'+str(n)) for n in range(313, 318)]
require(all(len(pair) == 2 and all(pair) for pair in cases), '--item must be project/work-item')
for project, item in cases:
    rest = Client(base, token)
    record, coverage, provenance = export(rest, project, item, soap_client=SoapClient(base, token))
    directory = args.output / (project+'-'+item)
    write_outputs(directory, record, coverage, provenance, rest.responses)
    soap = record['soapEvidence']
    require((record['projectId'], record['objectId']) == (project, item), 'REST identity mismatch')
    require(soap['authentication'] == 'success' and not soap['errors'], 'SOAP retrieval failed')
    require(soap['historicalWorkItems'] and all(s['status'] == 'retrieved' for s in soap['historicalWorkItems']), 'Historical snapshot missing')
    require(coverage['coverage']['baselineDiscovery'] == 'complete', 'Baseline discovery did not complete')
    require(record['signatureEvidence']['signatureValidation']['signingTime'] is None, 'Unverified signing time was inferred')
    require(soap['approvalTiming']['timestamp'] is None, 'Approval event timestamp was inferred')
    require(provenance['crossProtocolSnapshotConsistency'] == 'unverified', 'Snapshot consistency was overstated')
    bundle = json.loads((directory/'consolidated-evidence.json').read_text(encoding='utf-8'))
    verify_single_evidence(bundle)
    manifest = json.loads((directory/'sha256-manifest.json').read_text(encoding='utf-8'))
    for name, expected in manifest.items():
        require(hashlib.sha256((directory/name).read_bytes()).hexdigest() == expected, 'Output digest mismatch')
    data = json.dumps(bundle)
    require(token not in data, 'Credential appeared in evidence')
    require('sessionID' not in data and 'JSESSIONID' not in data, 'Session header appeared in evidence')
    result = {'projectId': project, 'objectId': item, 'objectType': record['objectType'],
              'status': record['status'], 'restApprovalCount': len(record['approvals']),
              'eSignCommentCount': len(record['signatureEvidence']['eSignComments']),
              'historyEntryCount': len(soap['history']), 'availableRevisions': soap['availableRevisions'],
              'historicalSnapshots': [{'revision': s['revision'], 'status': s['status']} for s in soap['historicalWorkItems']],
              'baselineCount': len(soap['baselines']),
              'baselineSnapshotStatuses': [s['status'] for s in soap['baselineSnapshots']],
              'baselineDiscovery': coverage['coverage']['baselineDiscovery'],
              'digestVerification': 'passed', 'credentialExclusion': 'passed',
              'outcome': 'passed', 'evidenceFile': str(directory/'consolidated-evidence.json')}
    results.append(result)
    print(project+'/'+item, 'passed', 'baselines='+str(result['baselineCount']))

try:
    export(Client(base, token), 'drivepilot', 'DP-SRAC-NONEXISTENT')
except RuntimeError as exc:
    require('404' in str(exc), 'Missing item did not return the expected not-found response')
    negative = {'case': 'nonexistent_work_item', 'outcome': 'passed', 'observed': 'HTTP 404; main evidence export aborted'}
else:
    raise RuntimeError('Missing item unexpectedly returned evidence')

rest = Client(base, token)
record, coverage, provenance = export(rest, 'drivepilot', 'DP-313', soap_client=SoapClient(base, token),
                                      history_revisions=['999999999'], baseline_limit=0)
require(record['objectId'] == 'DP-313' and record['soapEvidence']['errors'], 'Invalid historical revision did not preserve REST evidence with a gap')
require(record['soapEvidence']['status'] == 'partial', 'Invalid historical revision must remain partial')
write_outputs(args.output/'invalid-history-revision', record, coverage, provenance, rest.responses)
report = {'checkedAt': datetime.now(timezone.utc).isoformat(), 'scope': 'Read-only live validation on existing local Polarion demo data',
          'validationScope': 'Specified work-item cohort; no claim of full project, baseline membership, or production coverage.',
          'positiveCases': results, 'negativeCases': [negative, {'case': 'invalid_history_revision', 'outcome': 'passed',
          'observed': 'REST evidence preserved; SOAP failures recorded explicitly; no historical snapshot fabricated'}],
          'limitations': ['Live historical data exposed revision 1 only; multi-revision ordering and limits were tested with synthetic fixtures.',
                         'Live results are imported demo data and do not validate a production signing audit trail.',
                         'Permission/authentication failures, missing baselines, malformed snapshots, and transport faults are covered by unit tests.']}
(args.output/'validation-report.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print('Validation complete:', len(results), 'positive cases, 2 negative cases')
