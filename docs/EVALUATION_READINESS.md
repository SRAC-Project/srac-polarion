# Limited read-only evaluation readiness

This remains a technical pilot. Distribution is intended to be **free of charge**.
Live dedicated-reader checks have passed with the explicit gaps below.
Independent evaluator reproduction remains pending. No Extensions Portal listing or certification is implied.

| Check | Recorded outcome | Boundary |
| --- | --- | --- |
| Fresh extracted kit | Passed using the verified reader PAT outside the checkout with site packages disabled | Same development agent; independent-person reproduction remains pending |
| Process interruption | Passed actual child-process termination during a component write | No final directory; staging rejected. No hardware power-loss guarantee |
| Dedicated reader | REST/SOAP authentication, allowed export, retained restricted link, and REST verb denial passed | sracapireader; explicit historical metadata gaps retained |
| Independent evaluator | Pending external person | Follow [the evaluator guide](EVALUATOR_GUIDE.md) and record the sign-off |

The local evaluation kit excludes tokens, administrative configuration, and
write-enabled fixture setup. The separate `validation_tools` scenario is a test
setup tool and is not part of the distributed read-only workflow.

## Compatibility qualification

The API-reviewed minimum is **Polarion ALM 2512 (3.25.12)**. Last end-to-end
tested is **2612 (3.26.12), build 20261120-0412-2612-58ca7664**. The minimum is
based on API availability review; 2512 and 2606 have not been end-to-end tested.
See [compatibility scope](COMPATIBILITY.md). Verification checks export completion
and file integrity, not complete evidence coverage.

## Restricted account and link visibility

Configured account ID: `sracapireader`; global role: `srac_api_reader`.
Permission configuration was committed at SVN revision 28. A missing repository
read rule was added for this role only at `/Sandbox/sracvalidation` in revision 29;
all other access rules were preserved. The initial reader failure is retained in
the local run records; the final verified run follows that scoped correction.
The role grants Login and REST GET, scoped Project/WorkItem/Module/Baseline reads
in `sracvalidation`; it denies REST POST/PATCH/DELETE, WorkItem create/modify/delete,
and resetApprovals. The dedicated PAT was verified as `sracapireader`. REST and SOAP login succeeded;
SRAC-511 exported and passed strict package verification. POST/PATCH/DELETE probes
using empty resource arrays each returned 403. No source item was selected for
creation/update/deletion. These results establish the tested API scope; they are
not an exhaustive authorization audit of every interface or object type.
SOAP revision metadata rows failed identity validation and were rejected; the
resulting historical coverage remains partial rather than broadening permissions.

Visible links are retained when neighbour retrieval returns 403 or 404. They gain
`relatedArtifactAccess`: 403 is `access_denied`; 404 is
`not_found_or_not_visible`, never proof of absence. One-hop probes are bounded by
`--linked-target-limit` (100 by default). Incoming/outgoing enumeration declares
visible-principal scope and does not assert that hidden relationships are absent.
Live validation retained the known DP-313 cross-project edge with HTTP 404
`not_found_or_not_visible`. A separate administrator control retrieved DP-313,
confirming that the target currently exists. The reader result preserves the
visibility ambiguity and never labels the target absent. That control credential
was not used for the reader export or verb-denial probes.

## Completion protocol 1

New exports stage in `*.incomplete` directories. All five evidence views, their
manifest, payload digest, and cross-view agreement are checked before publication
through a same-filesystem rename. `EXPORT_STATUS.json` marks assembled packaging;
coverage may still be partial. Strict directory verification rejects missing/inconsistent markers, staging paths, and altered components.

```powershell
py -3 exporter/verify_evidence.py exports/reader-run1
```

Individual JSON verification checks only its payload digest. Existing canonical
format 0.3 artifacts remain unchanged historical payloads; they do not retrospectively
gain completion markers. Completion protocol 1 is separate from format version 0.3.

## Validation boundary

The package contains only this repository's Polarion exporter and verifier.
Downstream application interoperability and external SRAC schema conformance
remain unvalidated. They are not required to reproduce the Polarion export or
its local integrity checks. No downstream application is bundled or required.

## Reproduce within this repository

```powershell
py -3 validation_tools/build_evaluation_kit.py --output exports/srac-readonly-evaluation-kit.zip
py -3 validation_tools/validate_reader.py --token-file temp/polarion-reader-token.txt --output exports/reader-validation-run1 --probe-write-verb-denial
```

The second command is an evaluation-only harness excluded from the kit. Its optional
write-verb denial probes use empty resource arrays: no item is selected for creation,
update or deletion. Only HTTP 403 counts as a verified REST verb denial; 400/404 or
other responses remain unresolved. Effective inherited grants still require audit.

## Retained limits

The controlled scenario exercised ordinary API approval/reset/reapproval records,
not a native workflow-driven approval lifecycle. Signature validity, exact approval
action time, complete baseline membership, and global atomic REST/SOAP snapshots
remain unproven. The existing controlled comparisons apply only to their tested fields.

See [machine-readable readiness](../validation/evaluation-readiness/readiness-report.json)
and the preserved supporting smoke/interruption reports in that directory.


## Fresh Polarion revalidation

DP-313 through DP-317 passed fresh REST/SOAP extraction, baseline discovery,
historical retrieval and hash checks; missing-item and invalid-revision cases also
passed. Eleven historical revisions (9–19) again matched the sealed controlled
expectations for compared content, ordinary approvals and directed links. No
fixture setup writes were rerun. Scope remains the explicitly compared fields.

The primary repository has **44 passing automated tests**. Only this repository's
checks are counted. See `validation/evaluation-readiness/` for final reader,
five-item, historical comparison and completion reports.
