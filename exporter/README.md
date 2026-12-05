# SRAC Polarion exporter

Read-only Python 3.10+ proof of concept using the standard library. Exports
work items with REST and optionally retrieves SOAP history and baseline
information in the same run. External SRAC schema conformance is unvalidated.

API-reviewed minimum: **Polarion ALM 2512 (3.25.12)**. Last end-to-end tested:
**2612 (3.26.12), build 20261120-0412-2612-58ca7664**, Windows/Python 3.13.1.
2512 and 2606 have not been end-to-end tested. See
[compatibility scope](../docs/COMPATIBILITY.md). The verifier checks export completion
and file integrity; it does not establish complete evidence coverage.

## Run

The REST API must be enabled and the token user must have REST GET, project
read permissions, and access to the corresponding SOAP resources.

From the repository root:

```powershell
py -3 exporter/polarion_export.py --base-url http://localhost/polarion --project drivepilot --work-item DP-313 --with-soap --token-file temp/polarion-token.txt --output exports/DP-313-integrated
```

Use any accessible project/work item IDs. Omit `--with-soap` for REST-only
extraction. Alternatively set `POLARION_TOKEN` and omit `--token-file`. Keep
tokens out of Git. Use HTTPS remotely. Each run requires a new output directory.

Optional controls:

```powershell
py -3 exporter/polarion_export.py --project library --work-item SysRS-29 --with-soap --history-revision 1 --history-limit 5 --baseline-limit 5 --token-file temp/polarion-token.txt --output exports/SysRS-29-integrated
```

`--history-revision REV` is repeatable and requires `--with-soap`. Otherwise,
available numeric revisions are selected newest first. `--history-limit` and
`--baseline-limit` default to 10 and bound work item snapshot retrieval; zero
skips those snapshots. Baseline metadata and raw history retrieval are separate
from snapshot limits. Truncation is recorded. `--revision` is the REST revision
selector and requires the response to confirm that revision.

## Evidence output

Each run produces:

- `consolidated-evidence.json`: a self-contained evidence file with work item
  data, signature supporting evidence, coverage, provenance, raw REST responses,
  and SOAP response bodies when enabled.
- `evidence-record.json`, `coverage-report.json`, `provenance-report.json`, and
  `raw-responses.json`: separate views of the same extraction.
- `sha256-manifest.json`: hashes of all preceding output files.

Consolidated format version 0.3 uses `payload.evidenceRecord`,
`payload.coverageReport`, `payload.provenance`, and `payload.restResponses`.
SOAP evidence is under `payload.evidenceRecord.soapEvidence`. Earlier pilot
bundles used a different layout; readers must consider format versions.

The payload digest excludes the integrity section and uses sorted, compact
UTF-8 JSON as described in the file. The saved bundle is verified. Digests
verify bytes, not authenticity, evidence completeness, or certification.

## Integrated SOAP retrieval

`soap_evidence.py` authenticates with
`logInWithToken("AccessToken", null, token)`, shares the session across calls,
and closes it in a finally block. Only authentication, session closure, and
allowlisted read operations can be called. Authentication requests, session
headers, and cookies are not written into evidence.

The workflow retrieves:

- `getWorkItemById` to establish the URI and verify object/project identity.
- `isHistoryAvailable`, `generateHistory`, and `getRevisions` for raw history and
  available revisions. Approval-related diffs remain source evidence; event
  times are not inferred automatically.
- `queryWorkItemsInRevision` for selected snapshots, preserving revision-qualified
  URIs and rejecting identity/revision mismatches.
- `queryBaselines` scoped to the project, `queryWorkItemsInBaseline` for selected
  unique base revisions, and `getRevision` repository metadata.

The repository name comes from the source URI. Successful discovery with zero
baselines differs from failed discovery. Supplemental SOAP failures preserve
REST evidence and record explicit gaps. Read coverage even when the command
successfully writes an export.

Historical queries search current identities; subsequently deleted items may
be omitted. `not_returned` means an empty successful response, not proof that
an object never existed. Base-revision snapshots do not establish complete
baseline or collection membership. Project-wide baseline discovery does not
prove membership of the work item in every discovered baseline.

REST and SOAP observations remain separate. SOAP revision 1 does not resolve
an unversioned REST response. No atomic snapshot is claimed. Approval times
remain unknown; import commit times are never substituted for approval events.

## Signature supporting evidence

`signature_evidence.py` maps approvals and heuristic e-sign comment matches,
retaining title, content, author, creation time, and source resources.
`verified_api_observation` means the API returned the fields; it does not validate
the assertion or authenticate a signer. Comment creation time is not signing
time. Equal author/approver IDs establish only identifier equality. Failed
retrieval differs from a successful empty result.

Signer authentication, signing time, signature validity, and signed content
binding remain unknown. The installed SDK identifies native workflow signatures
as unsupported for `IWorkItem`; installed REST/SOAP interfaces expose no dedicated
signature-retrieval operation. Document signatures are a separate scope.

## Validation

```powershell
py -3 -m unittest discover -s exporter -p "test_*.py" -v
```

Tests cover REST pagination, signature evidence boundaries, SOAP session/token
protection, multiple revisions, limits, identity/revision rejection, empty/failed
baseline discovery, SOAP failures, and integrity checks.

Read-only live demo validation:

```powershell
py -3 exporter/validate_live.py --repo . --output exports/live-validation
```

It reads DP-313 through DP-317 in drivepilot by default and checks
not-found and invalid-revision behavior. It expects the bundled demo data and
defaults to localhost and `temp/polarion-token.txt`; `--base-url` and `--token-file`
override these. It writes `validation-report.json` alongside evidence files.
The original imported demo validation exposed revision 1 only. A separate controlled scenario now compares live revisions 9–19; see ../docs/CONTROLLED_SCENARIO.md. Production behavior is not validated.

`build_dp313_evidence.py` remains an offline legacy pilot builder. It is not
required for the integrated workflow. Earlier repository examples are
illustrative rather than live evidence or certification claims.

## Existing offline demonstration

`export.py`, `config.json`, `rest_client.py`, and `soap_client.py` are preserved
from main. `py -3 exporter/export.py` generates deterministic synthetic files
under `examples/` without network access. These files and placeholder adapters
are separate from the live `polarion_export.py` and `soap_evidence.py` workflow.
The root `export.py` shortcut remains available. Test the offline generator with
`py -3 -m unittest discover -s tests -v`.
