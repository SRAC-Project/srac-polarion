# SRAC Polarion Exporter — v0.3-live-pilot

Read-only REST/SOAP evidence extraction from an existing Polarion server.
Free evaluation exporter. **API-reviewed minimum: Polarion ALM 2512 (3.25.12).**
**Last end-to-end tested: Polarion ALM 2612 (3.26.12), build
`20261120-0412-2612-58ca7664`**, on Windows with Python 3.13.1. Python 3.10+ is
required; no pip dependencies. 2512 and 2606 have not been end-to-end tested.
See [compatibility and verification scope](docs/COMPATIBILITY.md). The verifier
checks **export completion and file integrity**, not complete evidence coverage.

Publisher: **Devashri Datta**. License: [Apache License 2.0](LICENSE).
Versioned download: [v0.3-live-pilot](https://github.com/SRAC-Project/srac-polarion/releases/tag/v0.3-live-pilot)
(evaluation prerelease). Evidence format **0.3** is separately versioned.

- [Portal listing and original icon](docs/portal/LISTING.md)
- [Exact tested environment](docs/portal/tested-environment.json)
- [Installation](docs/INSTALL.md)
- [User Guide](docs/USER_GUIDE.md)
- [Release Notes](docs/RELEASE_NOTES.md)
- [Five-item Validation](docs/VALIDATION.md)
- [DP-313 consolidated evidence](evidence/DP-313-consolidated-evidence.json)
- [Live extraction contract v0.1](docs/live-contract-v0.1.md)
- [Evidence index and canonical format](evidence/CANONICAL.json)
- [Controlled multi-revision validation](docs/CONTROLLED_SCENARIO.md)
- [Screenshots and their provenance](docs/SCREENSHOTS.md)
- [Exporter options](exporter/README.md)

```powershell
py -3 exporter/polarion_export.py --project drivepilot --work-item DP-313 --with-soap --token-file temp/polarion-token.txt --output exports/DP-313-run1
```

The integrated live pilot source, documentation, screenshots, and demo evidence
are proposed through PR #3 on `live-rest-pilot`. The PR remains open for review;
no merge or review approval is claimed. The versioned evaluation release is
published separately from the PR.
Approval timing and signature validity remain unknown. REST/SOAP snapshot
consistency remains unverified. See the evidence index and live contract for
the exact demonstrated scope.

Repository: https://github.com/SRAC-Project/srac-polarion

This project is independently maintained and is not affiliated with, endorsed by,
certified by, or maintained by Siemens. Polarion is a Siemens trademark.

## Existing offline demonstration

The pre-existing synthetic generator is preserved: `py -3 export.py` or
`py -3 exporter/export.py`. It uses `exporter/config.json` and writes only
`examples/generated-*.json`; it does not contact Polarion. Its legacy
`rest_client.py` and `soap_client.py` are placeholders, separate from the live
`polarion_export.py` / `soap_evidence.py` workflow.
Run its four regression tests with `py -3 -m unittest discover -s tests -v`.

## Controlled follow-up and review identity

The original five-item pilot, earlier six-item/three-project exploration, and
controlled `sracvalidation` scenario are separate datasets. See
[the validation summary](docs/VALIDATION.md). Canonical consolidated format is
**0.3**, identified by file hashes in [CANONICAL.json](evidence/CANONICAL.json);
an older format 0.2 emailed attachment is not canonical for this PR.

The controlled test demonstrates content changes, approval/reset/reapproval,
and directed incoming/outgoing/cross-project links, with 11 same-revision
comparisons over revisions 9–19. Equality applies only to compared fields;
global atomic consistency, complete baseline membership, electronic signatures,
and external SRAC conformance are not claimed. Test data setup writes require
the separate `validation_tools/controlled_scenario.py --execute` command. The
exporter remains read-only.

## Limited read-only evaluation

See [evaluation readiness](docs/EVALUATION_READINESS.md) and the
[evaluator handoff](docs/EVALUATOR_GUIDE.md). New exports use completion protocol 1;
use directory verification to establish completed packaging. Dedicated-reader validation passed with explicit gaps;
independent-person reproduction remains pending. Distribution is
intended to be free of charge.
