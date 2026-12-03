# Live extraction contract v0.1

This document defines the observed behavior and evidence boundaries of the
`v0.3-live-pilot` exporter. Contract version **0.1** is distinct from consolidated
JSON format version **0.3**. This is a repository proof of concept; conformance
to an external SRAC schema has not been validated.

## Source and authentication

- The caller supplies a Polarion application URL, project ID, work item ID,
  and a personal access token through a local file or `POLARION_TOKEN`.
- REST uses a bearer token. SOAP, when enabled with `--with-soap`, uses
  `logInWithToken("AccessToken", null, token)`, reuses the session, and attempts
  `endSession` on exit.
- The token user's permissions determine observable data. Successful extraction
  does not prove the absence of records hidden from that user.
- Authentication requests, PATs, cookies, and SOAP session headers are excluded
  from saved evidence. The read-only SOAP operation allowlist excludes mutation
  operations except the necessary authentication/session lifecycle.

## Retrieval scope

| Source | Retrieved evidence | Boundary |
| --- | --- | --- |
| REST work item | Identity, attributes, custom fields, source relationships | REST revision may be absent |
| REST internal links | Incoming/outgoing work item links, role, suspect flag, source/target IDs | External/OSLC links remain outside scope |
| REST approvals | Ordinary approval state and account ID | Does not establish an approval event time or signature |
| REST comments | Comment title, content, author, recorded creation time | Text matching only selects supporting e-sign claims |
| SOAP history | History availability, raw changes, available revisions | Approval event timing is not inferred |
| SOAP historical query | Selected snapshots with revision-qualified source URIs | Queries current identities; subsequently deleted items may be omitted |
| SOAP baselines | Project-scoped discovery, base revisions, selected snapshots | Does not prove complete membership or collection reconstruction |
| SOAP revisions | Repository commit metadata | Commit dates are not automatically approval/signing dates |

List pages are followed for REST resources. Historical and baseline snapshot
counts are bounded by CLI limits, with truncation recorded. Defaults are ten
snapshots per category. A zero limit skips those snapshots, not baseline metadata
discovery or raw history retrieval. Project-wide baselines are not automatically
attributed as memberships of the requested work item.

## Identity and revision rules

The main REST response must match the requested project/work item identity.
An explicitly requested REST revision must be confirmed by the response.
SOAP current work item identity is checked against both project and object IDs.
Historical snapshot identities and revision-qualified URIs are checked; mismatched
rows are rejected and recorded as gaps. Baselines from another project and
revision metadata with a different identity are rejected.

SOAP historical revisions never silently populate `resolvedRevision` on an
unversioned REST response. The two protocols are separate observations, not an
atomic snapshot. `crossProtocolSnapshotConsistency` remains `unverified` for
the demonstrated pilot.

## Consolidated evidence format 0.3

`consolidated-evidence.json` contains:

```text
payload
  format / formatVersion / assembledAt
  evidenceRecord
    sourceInstance / projectId / objectId / resolvedRevision
    sourceAttributes / sourceRelationships
    links / approvals / comments
    signatureEvidence
    soapEvidence
      authentication / historyAvailable / history / availableRevisions
      historicalWorkItems / baselines / baselineSnapshots / revisionMetadata
      errors / checks / limits / sourceResponses
  coverageReport
  provenance
  restResponses
integrity
  algorithm / scope / serialization / sha256
```

Raw SOAP response bodies are within `soapEvidence.sourceResponses`; request
authentication material and response session headers are not retained. Separate
evidence, coverage, provenance, REST-response, and manifest files are also written.

## Verified observations and unknown claims

`verified_api_observation` means the authenticated API returned the recorded
fields. It does not validate an asserted electronic signature. The pilot
preserves ordinary approvals and matching e-sign comments separately.
Account-ID equality is an observed correlation only.

Signer authentication, actual signing time, signed-content binding, signature
validity, and approval transition time remain unknown. Comment creation dates
and demo import commit dates must not be substituted for those event times.
Native workflow signatures are unsupported for Work Items through the inspected
interfaces; document workflow signatures are a separate scope.

## Failure and integrity behavior

Failure to retrieve/validate the main work item aborts the export. Supplemental
REST/SOAP failures retain obtainable evidence and produce explicit errors and
partial/unavailable coverage. A successful command exit therefore means files
were written, not that all evidence areas are complete. Empty successful baseline
discovery is distinct from failed discovery.

Existing output directories are not overwritten. SHA-256 manifests cover output
file bytes. The consolidated payload digest uses sorted compact UTF-8 JSON as
specified by `integrity.serialization`; the integrity block is excluded from its
own digest. These checks detect changes against the recorded digest, not
authenticity, evidence completeness, compliance, or signature validity.

## Demonstrated scope

Validated with Python 3.13.1 and local Polarion 2612 demo data: **DP-313, DP-314,
DP-315, DP-316, DP-317** in `drivepilot`. All five integrated exports and two
negative cases passed. Automated checks: 27 live-export unit tests plus four
preserved offline-generator regression tests.

Only revision 1 was available in the original imported demo pilot; that pilot used fixture tests for multiple-revision ordering/limits. The separate controlled scenario now exercises live revisions 9–19. This is not production-scale, cross-version, complete-baseline,
independent multi-project, or compliance validation. See [Validation](VALIDATION.md),
[the canonical DP-313 evidence](../evidence/DP-313-consolidated-evidence.json),
and [the machine-readable cohort report](../validation/validation-report.json).

## Controlled evaluation addendum

The original demo sets remain separately scoped. The December 2 controlled
scenario validates title, description, ordinary approvals, and directed internal
links across explicitly requested revisions 9â€“19. Normalized incoming links use
the incoming neighbour as source and the queried work item as target. Historical
SOAP snapshots now request description and derived incoming links. An incoming
link's target revision remains null when the endpoint does not establish it.
Comparison equality is field-scoped and is not an atomic repository snapshot.
See [the controlled record](CONTROLLED_SCENARIO.md) and
[canonical review index](../evidence/CANONICAL.json).
