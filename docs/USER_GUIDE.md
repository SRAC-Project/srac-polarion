# User Guide — v0.3-live-pilot

The exporter reads Polarion engineering records and packages what was observed,
where it came from, and what remains unknown. Start with [Installation](INSTALL.md).

API-reviewed minimum: **Polarion ALM 2512 (3.25.12)**. **2612 (3.26.12)** is the
last end-to-end tested release, at build `20261120-0412-2612-58ca7664`.
2512 and 2606 have not been end-to-end tested. See [compatibility scope](COMPATIBILITY.md).

Use the supplied verifier to check **export completion and file integrity**;
successful verification does not establish complete evidence coverage.

## Extract DP-313

Run from the package root:

```powershell
py -3 exporter/polarion_export.py --base-url http://localhost/polarion --project drivepilot --work-item DP-313 --with-soap --token-file temp/polarion-token.txt --output exports/DP-313-run1
```

This retrieves the current REST work item, incoming/outgoing internal links,
ordinary approval states, and comments. SOAP adds raw history, available
revisions, selected historical snapshots, project baseline discovery,
base-revision snapshots, and repository revision metadata.

The included [DP-313 sample](../samples/DP-313/consolidated-evidence.json) contains:

- Requirement title: **DrivePilot shall easily engage operations while the vehicle is at rest.**
- Outgoing `parent` link to **drivepilot/DP-312**.
- Approval state **approved** for **rProject**.
- A comment titled **Item was e-signed**, authored by the same account.
- A historical snapshot at **revision 1**.
- Project baseline **Version 1.0**, ID **1**, with base revision **1**.

These are API observations from local demo data. A matching comment author and
approver do not establish a verified signer. The comment's recorded creation time
does not establish signing or approval time.

![DP-313 evidence report screenshot](screenshots/01-dp313-evidence.png)

The screenshots are browser captures of included release reports built from the
sample JSON, not screenshots of Polarion's own UI. See [screenshot provenance](SCREENSHOTS.md).

## Read the coverage report

Open `coverage-report.json`. In PowerShell:

```powershell
Get-Content exports/DP-313-run1/coverage-report.json -Raw | ConvertFrom-Json | Format-List
```

| Coverage value | Meaning |
| --- | --- |
| `complete` | The defined extraction request completed within the token user's visibility; not a claim of complete project evidence |
| `partial` | Only part of the evidence area is extracted, or explicit gaps remain |
| `unavailable` | That evidence was not obtained by the current workflow |

For the sample, ordinary approval retrieval and comment retrieval completed.
Historical work item and baseline coverage remain partial. Approval event timing,
collections, native Work Item workflow signatures, and electronic signature
validation are not established. `baselineDiscovery: complete` means the project
baseline query completed, not that all baseline membership was reconstructed.

![Coverage report screenshot](screenshots/02-coverage.png)

Always read `notes` and `soapEvidence.errors`. A successful command can still
write a useful REST record with partial SOAP evidence.

## Use the single evidence file

Share `consolidated-evidence.json` when one self-contained artifact is wanted.
Its version 0.3 structure is:

```text
payload
  format / formatVersion / assembledAt
  evidenceRecord
    projectId / objectId / sourceAttributes
    links / approvals / comments
    signatureEvidence
    soapEvidence
      history / availableRevisions / historicalWorkItems
      baselines / baselineSnapshots / revisionMetadata
      errors / sourceResponses
  coverageReport
  provenance
  restResponses
integrity
  algorithm / scope / serialization / sha256
```

`verified_api_observation` applies to fields returned by the API. It does not
validate a signature claim. Signing time, signer authentication, signed-content
binding, signature validity, and approval event time remain unknown in this pilot.

REST did not return a resolved revision in the sample. SOAP's revision-qualified
snapshot does not retroactively assign a revision to that REST response.
`crossProtocolSnapshotConsistency` therefore stays **unverified**.

The SHA-256 digest covers the payload serialized exactly as described by
`integrity.serialization`. It excludes the integrity block itself. To verify it:

```powershell
py -3 exporter/verify_evidence.py exports/DP-313-run1/consolidated-evidence.json
```

To verify the package's individual export files against their manifest:

```powershell
$dir = 'exports/DP-313-run1'
$manifest = Get-Content "$dir/sha256-manifest.json" -Raw | ConvertFrom-Json
$manifest.PSObject.Properties | ForEach-Object {
    $actual = (Get-FileHash -LiteralPath (Join-Path $dir $_.Name) -Algorithm SHA256).Hash.ToLower()
    if ($actual -ne $_.Value) { throw "Hash mismatch: $($_.Name)" }
}
```

Digest verification detects changes against the recorded reference. It does not
establish authenticity, completeness, compliance, or signature validity.

## Select historical revisions and limits

```powershell
py -3 exporter/polarion_export.py --project drivepilot --work-item DP-314 --with-soap --history-revision 1 --history-limit 5 --baseline-limit 5 --token-file temp/polarion-token.txt --output exports/DP-314-rev1
```

Repeat `--history-revision` to select more than one revision. Otherwise numeric
revisions are selected newest first. Limits default to ten snapshot requests
per category; truncation is recorded. A zero limit skips those snapshots but
does not suppress baseline metadata discovery or raw history retrieval.

`--revision` separately requests a REST revision and requires the response to
confirm it. It is not the SOAP history selector.

## Pilot validation results

![Five-item validation screenshot](screenshots/03-five-item-validation.png)

The original five-item cohort covered DP-313–DP-317 in one demo Project.
Read [the validation scope](VALIDATION.md) for subsequent controlled, historical
and dedicated-reader runs. Those validation harnesses are separate source-repository
tools, not required or bundled in the evaluator kit. The evaluator workflow is to
export one accessible item and verify its output directory as described in INSTALL.md.

## Limited read-only evaluation

See [evaluation readiness](EVALUATION_READINESS.md) and the
[evaluator handoff](EVALUATOR_GUIDE.md). New exports use completion protocol 1;
use directory verification to establish completed packaging. Dedicated-reader validation passed with explicit gaps;
independent-person reproduction remains pending. Distribution is
intended to be free of charge.
