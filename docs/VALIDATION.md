# Release validation â€” v0.3-live-pilot

Fresh authenticated read-only REST/SOAP validation on local Polarion 2612 demo
data, observed at **2026-12-02T04:40:02.255151+00:00**. Python 3.13.1 on Windows.

## Compatibility versus execution evidence

**2512 (3.25.12) is the API-reviewed minimum**, based on Petr Šibík's review of
the required REST/SOAP operations. **2612 (3.26.12), build
20261120-0412-2612-58ca7664, is the last end-to-end tested version.**
Neither 2512 nor 2606 has been end-to-end tested; this clarification adds no
execution results to the preserved validation datasets. See [compatibility scope](COMPATIBILITY.md).

## Review datasets and canonical format

Use [evidence/CANONICAL.json](../evidence/CANONICAL.json) as the current review
package index. Consolidated format **0.3** is canonical. The reviewer-reported
emailed format 0.2 attachment is superseded for this PR and must not be mixed
with current evidence. The stable DP-313 pilot file is identified by its exact
file and payload hashes in the index; its bytes have not been rewritten.

| Dataset | Scope | Results |
| --- | --- | --- |
| [Five-item primary pilot](../validation/validation-report.json) | DP-313–DP-317; one Drive Pilot demo project | Five cases, revision 1 only; original release milestone |
| [Three-project exploratory](../validation/three-project-exploratory/validation-report.json) | Six earlier cases across drivepilot, elibrary, library | Separate overlapping validation set; not counted as five items across three projects |
| [Controlled sracvalidation](../validation/controlled-sracvalidation/comparison-report.json) | SRAC-511 plus new SRAC-509/SRAC-510 fixtures and a cross-project target | Eight checkpoints and 11 revision-specific REST/SOAP comparisons passed with explicit gaps |

The exploratory set predates the incoming-link mapping correction. Its original
export bytes are preserved and labelled; it has not been rerun or relabelled as
controlled evidence. Historical test counts below describe the original pilot.
Current automated checks are **44 passing tests**: 37 exporter, 3 controlled
comparison, and 4 offline. See [the controlled scenario](CONTROLLED_SCENARIO.md)
for expected values, failure receipts, defects found, and exact scope.

## Original requested five-item cohort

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

## Evaluation readiness follow-up

See [the bounded readiness report](EVALUATION_READINESS.md). The final fresh-kit
smoke check used the verified reader PAT. It does not establish independent-person
reproduction. The earlier administrator smoke is separately labelled. Live reader REST/SOAP authentication, export, retained restricted-target
ambiguity and REST write-verb denial have now passed; see the final reader report. The older counts and results above describe their original milestones.

Fresh Polarion-only revalidation also passed all five DP-313–DP-317 exports,
two negative cases, and the 11 historical same-revision comparisons against the
controlled expectations. The reader run preserved partial historical metadata
coverage. Independent-person reproduction remains pending.
