# v0.3-live-pilot

Prepared **December 1, 2026** (America/Los_Angeles). Technical-review pilot;
not a production or compliance release. This source/evidence milestone is
proposed through PR #3 on `live-rest-pilot`. The PR remains open for technical
review; no merge, review approval, or GitHub release/tag is claimed.

## Included

- Runnable standard-library Python exporter and 27 automated tests.
- Integrated `--with-soap` authentication, history, historical snapshots,
  project baseline discovery, and base-revision snapshot retrieval.
- Single consolidated evidence JSON, separate coverage/provenance views, raw
  source responses, payload digest, and SHA-256 export manifests.
- Supporting signature evidence from ordinary approvals and matching e-sign
  comments, with explicit verification boundaries.
- Installation and user guides; reproducible validation commands; three
  screenshots of release reports derived from the actual sample outputs.
- Fresh DP-313, DP-314, DP-315, DP-316, DP-317 evidence and validation results.

## Validated

Python **3.13.1**, Windows, local Polarion **2612** evaluation/demo environment.
All **five requested work items** passed integrated REST/SOAP retrieval.
Each returned one ordinary approval and one matching e-sign comment, revision 1,
and project baseline Version 1.0 (ID 1). Two negative cases passed: missing work
item and invalid historical revision. Automated tests: **27 passed**.

The five items are system requirements from the same demo project. This cohort
improves repeatability beyond DP-313 but is not independent production validation.
See [the full validation scope](VALIDATION.md).

## Known limits

- Live history exposed revision **1** only, recording demo import activity.
  Multiple-revision ordering and limits have fixture-based test coverage only.
- Approval event time and signature validity remain **unknown**. Comment dates
  and repository import dates are not substituted for approval/signing dates.
- Native Work Item workflow-signature retrieval is unsupported through the
  inspected interfaces. Supporting comments are not validated signatures.
- REST responses were unversioned; REST/SOAP snapshot consistency remains
  **unverified**. Historical SOAP revisions are preserved separately.
- Baseline discovery and base-revision snapshots do not establish complete
  baseline/collection membership. Collections are not extracted.
- Historical queries search current identities and may omit subsequently
  deleted items. Permissions limit what each account can observe.
- No production-scale, cross-version, compliance, or electronic-signature
  certification is claimed. External SRAC schema conformance is unvalidated.

## Compatibility and release contents

Python **3.10+** is required; no third-party runtime dependencies. Format version
**0.3** places data under `payload.evidenceRecord`, `coverageReport`, `provenance`,
and `restResponses`. Earlier pilot layouts differ. Do not assume layout stability
without checking `formatVersion`.

The distribution includes source, docs, screenshots, one primary sample,
five-item validation evidence, and a release manifest. It excludes PATs,
installation binaries, user-specific configuration, and session headers.
SHA-256 manifests are integrity checks, not signatures.

This project is independently maintained and is not affiliated with, endorsed,
certified, or maintained by Siemens. Polarion is a Siemens trademark.

Four upstream offline-generator regression tests also passed after merging main (31 tests total: 27 live-export tests plus 4 offline tests).

## December 2 controlled-scenario follow-up (consolidated format stays 0.3)

- Created dedicated sracvalidation fixtures with predeclared expected results.
- Compared 11 explicit revisions for content, ordinary approval state, and
  directed links, including incoming and cross-project relationships.
- Corrected reversed normalized incoming-link endpoints; requested historical
  descriptions and derived links explicitly in SOAP snapshots.
- Preserved the failed approval-create receipt and documented the separate
  user-creation/status-update recovery.
- Linked the five-item primary, three-project exploratory, and controlled sets
  separately and identified canonical format 0.3 by hashes.
- Current tests: 29 exporter + 3 controlled comparison + 4 offline = 36 passed.

Exact signing/approval action time, signature validity, complete baseline
membership, and global atomic REST/SOAP consistency remain unproven. The original
DP-313 canonical pilot bytes are preserved; the new controlled evidence is a
separate artifact. See [CONTROLLED_SCENARIO.md](CONTROLLED_SCENARIO.md).

## Limited read-only evaluation

See [evaluation readiness](EVALUATION_READINESS.md) and the
[evaluator handoff](EVALUATOR_GUIDE.md). New exports use completion protocol 1;
use directory verification to establish completed packaging. Dedicated-reader validation passed with explicit gaps;
independent-person reproduction remains pending. Distribution is
intended to be free of charge.
