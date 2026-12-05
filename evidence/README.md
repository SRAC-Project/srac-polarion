# Live-pilot evidence index

These are read-only API observations from local Polarion 2612 **demo data**.
No PATs, cookies, or SOAP session headers are included.

**Current canonical review index:** [CANONICAL.json](CANONICAL.json). Consolidated
format **0.3** is current; the older emailed format 0.2 is not the review source.
The unchanged DP-313 pilot artifact and the controlled-run export have separate
identities and hashes.

- [Controlled SRAC-511 scenario](../docs/CONTROLLED_SCENARIO.md) and
  [comparison results](../validation/controlled-sracvalidation/comparison-report.json).
- [Separate three-project exploratory report](../validation/three-project-exploratory/validation-report.json).

- [DP-313 consolidated evidence](DP-313-consolidated-evidence.json): the canonical
  single-file example; byte-identical to the sample and DP-313 validation export.
- [File hash](sha256-manifest.json): SHA-256 of that file. The JSON also contains
  a payload digest with its exact serialization rule.
- [Sample component files](../samples/DP-313/): separate coverage, provenance,
  REST source responses, evidence record, and output manifest.
- [Five-item report](../validation/validation-report.json): DP-313 through DP-317
  plus missing-item and invalid-revision behavior.
- [DP-314](../validation/DP-314/consolidated-evidence.json),
  [DP-315](../validation/DP-315/consolidated-evidence.json),
  [DP-316](../validation/DP-316/consolidated-evidence.json), and
  [DP-317](../validation/DP-317/consolidated-evidence.json): additional full exports.
- [Negative-case evidence](../validation/invalid-history-revision/consolidated-evidence.json).
- [Screenshots and provenance](../docs/SCREENSHOTS.md).
- [Live contract](../docs/live-contract-v0.1.md),
  [coverage/validation explanation](../docs/VALIDATION.md), and
  [release notes](../docs/RELEASE_NOTES.md).

Workflow-signature validity, signer authentication, signing/approval event times,
and REST/SOAP snapshot consistency are not established. The original demo pilot exposed revision 1 only; the controlled scenario separately compares revisions 9–19. Baseline discovery and
base-revision snapshots do not prove full baseline membership. Existing
`examples/` files are synthetic/reference demonstrations; they are distinct
from the live demo-data evidence linked here.
