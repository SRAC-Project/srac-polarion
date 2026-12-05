# Read-only evaluation handoff

This kit contains the read-only Polarion exporter and its verifier. It excludes
write-enabled test setup, administrative permission scripts, tokens, and
development configuration. Python 3.10+ is sufficient; no pip installation.

## Compatibility

API-reviewed minimum: **Polarion ALM 2512 (3.25.12)**. Last end-to-end tested:
**on-premise Polarion ALM 2612 (3.26.12), build 20261120-0412-2612-58ca7664**,
Windows with Python 3.13.1. Python 3.10+ is required. 2512 and 2606 have not been
end-to-end tested; the minimum is based on API availability review, not older-version
execution. See [compatibility scope](COMPATIBILITY.md).

## Evaluator prerequisites

An evaluator other than the developer should perform and record this run.
The automated fresh-process smoke test is not a substitute for that person.
Use the dedicated `sracapireader` account and its own PAT. This evaluation role
has Login and REST GET, evidence read access in `sracvalidation`, and explicit
write denies. It should have no read access to the cross-project target
`drivepilot/DP-313`. Other deployments must audit inherited role/group grants.

Do not share a token value or a token-creation screenshot. Store the PAT in a
local file outside the distributable, containing only the value. If a token
was exposed, revoke it and use a replacement.

## Small read-only export

Extract the kit, open a terminal in that directory, and run:

```powershell
py -3 --version
py -3 exporter/polarion_export.py --base-url http://localhost/polarion --project sracvalidation --work-item SRAC-511 --with-soap --history-limit 2 --baseline-limit 0 --token-file C:/private/polarion-reader-token.txt --output exports/reader-run1
py -3 exporter/verify_evidence.py exports/reader-run1
```

Use the real evaluation server URL when running on another workstation. A
different machine's localhost will not reach the developer's installation.
Paths, server access, PAT creation, and permissions must be available to the
evaluator without sharing an administrator token or development checkout.

Expected source identity: `sracvalidation/SRAC-511`. Preserve the entire export
and all coverage/error notes. SOAP repository metadata may be inaccessible to
this restricted account; an explicit gap is acceptable and must remain visible.
No permissions should be broadened simply to eliminate a coverage gap.

## Linked target access

Inspect `payload.evidenceRecord.links[].relatedArtifactAccess` in
`consolidated-evidence.json`. The known cross-project link must be retained.
For its neighbour `drivepilot/DP-313`, expect `access_denied` (HTTP 403),
`not_found_or_not_visible` (HTTP 404), or an explicit source/API visibility error.
A 404 does not prove absence. A completely filtered source relationship cannot
be reconstructed by the exporter; `relationshipEnumeration` therefore declares
visible-principal scope and does not claim a complete relationship set.

Record the observed result against the administrator-controlled fixture. Do not
claim the link is absent when the source/account cannot expose it. The exporter
probes one hop only, up to `--linked-target-limit` (default 100), and records
unresolved/limited probes explicitly.

## Export completion and file integrity

Outputs are written into a sibling `*.incomplete` staging directory, flushed,
and verified. A completed status and manifest are prepared before the directory
is renamed to the requested final path. Process termination leaves staging
output; the strict verifier rejects it. Never treat an isolated JSON file or an
old payload digest as proof of completed packaging.

`EXPORT_STATUS.json` with status `complete`, a matching manifest, all five
components, matching consolidated/component views, and a matching payload digest
are required by the strict directory verifier. Completion means
files were assembled, not that evidence coverage is complete. No hardware
power-loss durability, authenticity, or digital-signature claim is made.

Earlier canonical pilot files are preserved as legacy payloads without this
completion protocol. Their file/payload hashes can still be checked, but they
are not accepted as newly completed evaluation packages by the strict directory verifier.
The consolidated JSON format remains 0.3; completion protocol is separately 1.

## Polarion evidence inspection

Open `coverage-report.json` and `consolidated-evidence.json` to inspect identity,
ordinary approvals, historical snapshots, links and explicit gaps. Run the strict
directory verifier before accepting packaging as complete. The verifier establishes
local integrity/completion, not external SRAC compatibility or digital-signature
validity. Downstream interoperability remains unvalidated and is outside this kit.

## Record the independent result

Complete `EVALUATOR_SIGNOFF.template.json` with evaluator identity, environment,
server/version, Python version, token account ID (never token value), commands,
result paths/digests, coverage gaps, restricted-target observation, and verifier
result. Mark failure or blocked honestly. Do not mark independent reproduction
complete solely because the development agent ran this kit in a fresh process.

The controlled scenario tested ordinary approval record status changes through
the API. It did not exercise a native workflow-driven approval lifecycle or
validated electronic signatures. Exact approval action time, full baseline
membership, global atomic REST/SOAP consistency, and external SRAC conformance
remain unproven. The intended extension distribution is **free of charge**.
