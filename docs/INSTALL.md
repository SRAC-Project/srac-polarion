# Installation — v0.3-live-pilot

This is a read-only Python exporter for an existing Polarion server. The package
includes runnable source, guides, sample evidence, five-item validation results,
and screenshots. It does not include or install Polarion.

## 1. Python and package

- Python **3.10 or newer** is required. The release was tested with **Python
  3.13.1** on Windows and Polarion **2612** in a local evaluation environment.
- All runtime modules use the Python standard library. No pip dependencies or
  package installation are required.
- Check out the `live-rest-pilot` branch from the
  [repository](https://github.com/SRAC-Project/srac-polarion/tree/live-rest-pilot),
  or extract the separately prepared local review ZIP. Run commands from the
  repository/package root containing `exporter/`, `docs/`, and `samples/`.
- PR #3 contains the proposed live-pilot source and demo evidence. It remains
  under review; no public release/tag or merge is claimed.

```powershell
git clone --branch live-rest-pilot https://github.com/SRAC-Project/srac-polarion.git
Set-Location srac-polarion
```

```powershell
py -3 --version
py -3 exporter/polarion_export.py --help
```

On systems without the Windows launcher, use `python3` instead of `py -3`.

## 2. Create a personal access token

1. Sign in to your Polarion installation in the browser. Complete activation
   first if the installation still shows the activation page.
2. Open your user account page and its personal Access Tokens section. Create
   a token with a recognizable name and an expiry appropriate for the pilot.
   Exact labels can vary; the installed Polarion Help has **Create and manage
   personal Access Tokens** instructions.
3. Copy the token into a local UTF-8 text file. Store **only the token**, without
   a `Bearer` prefix, quotation marks, or extra explanatory text.

```powershell
New-Item -ItemType Directory -Path temp -Force | Out-Null
notepad temp/polarion-token.txt
```

Save the token in that file. Do not add it to source control, screenshots, email,
or an evidence package. `temp/` is ignored by Git. The exporter can alternatively
read the token from the process environment variable `POLARION_TOKEN`.

The user associated with the token needs project read access and REST GET
permissions in the relevant Polarion permission contexts. A token does not grant
permissions beyond that user. The same PAT is used for SOAP authentication.
See Siemens [authentication](https://developer.siemens.com/polarion/authentication.html)
and [authorization](https://developer.siemens.com/polarion/authorization.html).

## 3. REST setup

For the verified local Windows installation, configuration is at:

```text
C:\Polarion\polarion\configuration\polarion.properties
```

Have the Polarion administrator back up this file and set:

```properties
com.siemens.polarion.rest.enabled=true
```

Swagger UI is optional; the exporter does not need it:

```properties
com.siemens.polarion.rest.swaggerUi.enabled=true
```

After configuration changes, restart the **Polarion** service with administrator
privileges and wait for startup to finish. This interrupts existing sessions.
The local server used for this pilot is `http://localhost/polarion`.
Use your server's actual application URL and HTTPS for remote access.
See Siemens [Enable REST API](https://developer.siemens.com/polarion/enable-rest-api.html).

## 4. SOAP setup

The exporter uses the Polarion SOAP services at:

```text
http://localhost/polarion/ws/services/SessionWebService?wsdl
http://localhost/polarion/ws/services/TrackerWebService?wsdl
```

Open these URLs on your server to confirm that WSDL definitions are reachable.
WSDL access alone does not prove authenticated access. In the validated
installation, existing SOAP services worked without an additional configuration
change. Deployments may have proxy or access-control rules to resolve.

Use `--with-soap` to enable the integrated calls. The exporter logs in with:

```text
SessionWebService.logInWithToken("AccessToken", null, token)
```

It reuses the SOAP session and ends it after retrieval. Authentication requests,
cookies, and session headers are excluded from output. It only allows the
implemented read operations plus authentication/session closure. Installed SDK
reference: `C:\Polarion\polarion\SDK\doc\javadoc`.

## 5. Export DP-313

The project ID is **drivepilot**, including the `e`.

```powershell
py -3 exporter/polarion_export.py --base-url http://localhost/polarion --project drivepilot --work-item DP-313 --with-soap --token-file temp/polarion-token.txt --output exports/DP-313-run1
```

Choose a new output directory for each run. Existing exports are not overwritten.
Omit `--with-soap` to perform REST-only extraction. The [User Guide](USER_GUIDE.md)
explains revision selection and how to interpret the result.

## 6. Output files

| File | Purpose |
| --- | --- |
| `consolidated-evidence.json` | Self-contained evidence, coverage, provenance, REST responses, and SOAP bodies when enabled |
| `evidence-record.json` | Work item, links, approvals, comments, signature supporting evidence, SOAP history and baseline information |
| `coverage-report.json` | Complete, partial, and unavailable extraction areas, plus explicit gaps |
| `provenance-report.json` | Source instance, identity, observation times, methods, and revision limits |
| `raw-responses.json` | REST source responses; SOAP bodies are within the evidence record |
| `sha256-manifest.json` | SHA-256 hashes of the five preceding files |

The consolidated file also contains a payload digest. This is an integrity
mechanism, not a digital signature or proof of evidence completeness.

## 7. Verify the installation

```powershell
py -3 -m unittest discover -s exporter -p "test_*.py" -v
```

For a fresh five-item live validation using the bundled Drive Pilot demo data:

```powershell
py -3 exporter/validate_live.py --repo . --base-url http://localhost/polarion --token-file temp/polarion-token.txt --output exports/live-validation-run1
```

Default items are DP-313, DP-314, DP-315, DP-316, and DP-317. No source data is
created or edited. Review [Validation](VALIDATION.md) for the demonstrated scope.

## Troubleshooting

| Result | Check |
| --- | --- |
| HTTP 401 | PAT validity, expiry, file content, and correct server |
| HTTP 403 | REST GET and project read permissions for the token user |
| HTTP 404 | Exact project/work item IDs; `drivpilot` is not `drivepilot` |
| HTTP 503 | REST enablement, completed server startup, and proxy/server status |
| SOAP authentication failure | PAT, SOAP endpoints, and deployment authentication policy |
| SOAP errors with an exported REST record | Read `soapEvidence.errors` and coverage; writing an export does not imply all supplemental retrievals succeeded |
| Output directory already exists | Select a new directory; preserve the earlier evidence |

Approval times and signature validity are intentionally unknown where the source
cannot establish them. This is not an installation failure.

## Limited read-only evaluation

See [evaluation readiness](EVALUATION_READINESS.md) and the
[evaluator handoff](EVALUATOR_GUIDE.md). New exports use completion protocol 1;
use directory verification to establish completed packaging. Dedicated-reader validation passed with explicit gaps;
independent-person reproduction remains pending. Distribution is
intended to be free of charge.
