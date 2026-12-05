# Install the read-only evaluation exporter

Extension: **v0.3-live-pilot**. Publisher: **Devashri Datta**. Price: **Free**.
License: **Apache License 2.0**; see LICENSE and NOTICE in the download.

## Compatibility

**API-reviewed minimum: Polarion ALM 2512 (3.25.12)**, based on Petr Šibík's review
of the REST and SOAP operations used by the released exporter. API availability
does not establish end-to-end compatibility testing.

**Last end-to-end tested: on-premise Polarion ALM 2612 (3.26.12), build
`20261120-0412-2612-58ca7664`**, on Windows with Python **3.13.1**. The client
requires Python **3.10+**. **2512 and 2606 have not been end-to-end tested.**
2506 is below the minimum because its REST API lacks incoming Work Item link
retrieval. No 2506 workaround is included in this release.

No pip dependencies or server-side plugin are required. Other client OSes,
separate QA/REQUIREMENTS deployments and Polarion X remain unvalidated. Absence of
a server plugin does not establish Polarion X compatibility. See
[compatibility scope](COMPATIBILITY.md) and the
[tested environment](portal/tested-environment.json).

## Download

Use the versioned ZIP and its SHA256 sidecar from:
https://github.com/SRAC-Project/srac-polarion/releases/tag/v0.3-live-pilot

Use that versioned evaluation download rather than a pull-request checkout.
Extract the ZIP and open PowerShell in its `srac-readonly-evaluation-kit` directory.
Check the ZIP against its published checksum before extraction, for example with
`Get-FileHash -Algorithm SHA256 .\srac-polarion-v0.3-live-pilot.zip`.

## Access prerequisites

Ask the server administrator to provide an enabled REST API and accessible SOAP
web services. The integrated exporter uses REST GET and the SOAP read operations
listed in `exporter/soap_evidence.py`; SOAP uses POST as its transport for read calls.
Setup changes are an administrator responsibility, outside this evaluator workflow.

Use a dedicated active read-only User, not an administrator credential. It needs
login, REST GET, read access to the selected project repository path and the
WorkItem/Module/Baseline evidence being requested. Include author/approver user
metadata read permissions only where required and permitted. Historical repository
metadata may remain unavailable and must be recorded as a coverage gap. Audit role
and group inheritance and withhold WorkItem writes, approval resets and REST write
verbs. A PAT does not add permissions beyond its User.

Sign in as that User, create a Personal Access Token using the account's PAT page,
and save only its value to a private local UTF-8 file outside the extracted kit.
Never put it in a command argument, screenshot, evidence file or repository.

## Export and verify

Replace the URL, project, item and token-file placeholders with your evaluation
values. Use HTTPS for remote access. The project and item must already exist.

```powershell
py -3 --version
py -3 exporter/polarion_export.py --base-url https://YOUR_SERVER/polarion --project YOUR_PROJECT --work-item YOUR_ITEM --with-soap --history-limit 2 --baseline-limit 1 --token-file C:/private/polarion-reader-token.txt --output exports/first-run
py -3 exporter/verify_evidence.py exports/first-run
```

On another validated client setup without the Windows launcher, substitute the
appropriate Python 3.10+ executable; only Windows execution has been tested here.
Select a new output directory for each run; existing output is not overwritten.

## Results

The output contains `consolidated-evidence.json`, `evidence-record.json`,
`coverage-report.json`, `provenance-report.json`, `raw-responses.json`,
`sha256-manifest.json`, and `EXPORT_STATUS.json`. The consolidated evidence format
is **0.3**, separate from extension version **v0.3-live-pilot**. Completion protocol
is **1**. Read coverage notes even when directory verification succeeds.

Incomplete output stays in a sibling `*.incomplete` staging directory and is
rejected by strict verification. HTTP 403 linked targets remain access limitations;
404 remains `not_found_or_not_visible`, never proof of absence. Enumeration is
limited to relationships visible to the authenticated principal.

The sample under `samples/DP-313/` is preserved historical demo evidence, not a new
completion-protocol-1 export. Its consolidated payload can be checked separately:

```powershell
py -3 exporter/verify_evidence.py samples/DP-313/consolidated-evidence.json
```

That file check verifies only its payload digest. It does not establish complete
packaging or source authenticity. The gallery report captures use demo data and
are not Polarion application UI screenshots.

## Evaluation boundaries and support

Historical coverage can be partial. No validated electronic signatures, exact/native
workflow approval timing, complete baseline membership, atomic cross-protocol
snapshot, external SRAC interoperability/schema conformance, certification or
compliance claim is made. The controlled reset used ordinary API approval records,
not a native workflow-driven lifecycle. Independent-person reproduction is pending.

Report issues at https://github.com/SRAC-Project/srac-polarion/issues.
Support is community/best effort, without a guaranteed response time or Siemens
support entitlement. For the independent evaluator checklist, see [the evaluator guide](EVALUATOR_GUIDE.md).
