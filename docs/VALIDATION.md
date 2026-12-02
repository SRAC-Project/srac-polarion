# Release validation — v0.3-live-pilot

Fresh authenticated read-only REST/SOAP validation on local Polarion 2612 demo
data, observed at **2026-12-02T04:40:02.255151+00:00**. Python 3.13.1 on Windows.

## Requested five-item cohort

| Work item | Source status | Approvals | E-sign comments | SOAP revision | Project baselines | Validation |
| --- | --- | --- | --- | --- | --- | --- |
| DP-313 | approved | 1 | 1 | 1 | 1 | Passed |
| DP-314 | approved | 1 | 1 | 1 | 1 | Passed |
| DP-315 | approved | 1 | 1 | 1 | 1 | Passed |
| DP-316 | approved | 1 | 1 | 1 | 1 | Passed |
| DP-317 | approved | 1 | 1 | 1 | 1 | Passed |

The source project is **drivepilot**. All five items are system requirements.
Baseline discovery returned **Version 1.0**, ID **1**, base revision **1**.
Base-revision snapshots were retrieved for all five items. This is project
baseline discovery and snapshot retrieval, not complete membership validation.

For each item the validator checked REST/SOAP identity, historical snapshot
retrieval, baseline discovery, source/output hashes, absence of token/session
headers in evidence, and preservation of unknown signing and approval times.

## Negative cases

- A nonexistent work item returned HTTP 404 and aborted main evidence retrieval.
- An invalid historical revision preserved the REST evidence, recorded SOAP
  failures, and did not fabricate a historical snapshot. The partial export is
  included at `validation/invalid-history-revision/`.

## Automated tests

**27 tests passed.** They cover REST pagination and errors, evidence integrity,
signature claim boundaries, SOAP authentication/session cleanup, fault redaction,
multiple revisions, limits, empty/failed baseline discovery, and rejection of
wrong object/revision/project identities. Multiple-revision tests use fixtures.

Reproduce from the package root:

```powershell
py -3 -m unittest discover -s exporter -p "test_*.py" -v
py -3 exporter/validate_live.py --repo . --output exports/five-item-validation
```

## What this does not establish

The requested five-item cohort passed. All five came from the same demo project
and expose revision 1 only. This is not production-scale, independent multi-project,
multi-revision, cross-version, complete-baseline, or compliance validation.
The available history reflects demo-data import activity. Approval event timing,
signer authentication, actual signing time, and signature validity remain unknown.
REST/SOAP snapshot consistency remains unverified.

See [the machine-readable report](../validation/validation-report.json),
[release notes](../RELEASE_NOTES.md), and [screenshot provenance](SCREENSHOTS.md).

After merging main, all four existing offline-generator regression tests also passed. Total automated checks: 27 live-export unit tests plus 4 offline regression tests.
