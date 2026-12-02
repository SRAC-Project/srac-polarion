# SRAC Polarion Exporter — v0.3-live-pilot

Read-only REST/SOAP evidence extraction from an existing Polarion server.
Technical-review pilot validated on DP-313 through DP-317 in local Polarion 2612
demo data. Python 3.10+; tested with Python 3.13.1. No pip dependencies.

- [Installation](docs/INSTALL.md)
- [User Guide](docs/USER_GUIDE.md)
- [Release Notes](docs/RELEASE_NOTES.md)
- [Five-item Validation](docs/VALIDATION.md)
- [DP-313 consolidated evidence](evidence/DP-313-consolidated-evidence.json)
- [Live extraction contract v0.1](docs/live-contract-v0.1.md)
- [Evidence index](evidence/README.md)
- [Screenshots and their provenance](docs/SCREENSHOTS.md)
- [Exporter options](exporter/README.md)

```powershell
py -3 exporter/polarion_export.py --project drivepilot --work-item DP-313 --with-soap --token-file temp/polarion-token.txt --output exports/DP-313-run1
```

The integrated live pilot source, documentation, screenshots, and demo evidence
are proposed through PR #3 on `live-rest-pilot`. The PR remains open for review;
no merge, review approval, or published GitHub release/tag is claimed.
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
