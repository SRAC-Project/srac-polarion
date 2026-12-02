# SRAC Polarion exporter

Read-only Python 3.10+ proof of concept for a single work item. Uses only the
standard library and Polarion REST GET requests. It follows the repository's
v0.1 mapping; it does not claim conformance to an external SRAC schema.

## Run

Enable `com.siemens.polarion.rest.enabled=true` in
`C:\Polarion\polarion\configuration\polarion.properties`, restart Polarion,
and wait for startup. The token's user needs REST GET and project read access.

From the repository root, using a locally stored personal access token:

```powershell
py -3 exporter/polarion_export.py --base-url http://localhost/polarion --project drivepilot --work-item DP-313 --token-file temp/polarion-token.txt --output exports/DP-313
```

Alternatively, set `POLARION_TOKEN` in your process environment and omit
`--token-file`. Keep tokens out of Git. Use HTTPS when connecting remotely.
`--revision REV` requests a specific revision. Choose a new output directory for
each run; existing exports are never overwritten.

## Evidence

The exporter writes `evidence-record.json`, `coverage-report.json`,
`provenance-report.json`, `raw-responses.json`, and `sha256-manifest.json`.
Raw responses retain the source fields and unknown custom fields. No safety
classification is inferred from unrelated fields. Token headers are not saved.

The work item's returned revision pins subsequent link and approval requests.
Without a returned revision, consistency is explicitly unverified. All list
pages are fetched. Supplemental failures become explicit coverage gaps; failure
to retrieve the main work item prevents an export. Incoming/outgoing internal
links and ordinary approval states are mapped. External/OSLC links, collections,
baselines, approval timing, workflow signatures, and electronic signatures are
not extracted. Unknown revisions, times, and suspect states remain null.

Coverage refers only to this single-item extraction, subject to the token user's
visibility. Work item coverage is conservatively partial because attachment,
comment, and other artifact evidence is not extracted. Relationships remain
partial because external/OSLC relationships are outside this implementation.
An empty approval list means none were returned; a failed approval request is
distinguished by partial coverage and a recorded error. Ordinary approvals are
not electronic signatures. Digests verify bytes, not evidence completeness,
approval validity, safety compliance, or regulatory compliance.

The current implementation does not call SOAP. Earlier repository samples
describe planned REST + SOAP coverage and are illustrative, not live results.

## Tests

```powershell
py -3 -m unittest discover -s exporter -p "test_*.py" -v
```
