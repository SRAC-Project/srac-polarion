# Limited read-only evaluation readiness

This remains a technical pilot. Distribution is intended to be **free of charge**.
The independent evaluator and live dedicated-reader checks below are release gates,
not completed claims. No Extensions Portal listing or certification is implied.

| Check | Recorded outcome | Boundary |
| --- | --- | --- |
| Fresh extracted kit | Passed using administrator credentials, outside the checkout with site packages disabled | Same development agent; not independent reproduction or least-privilege validation |
| Process interruption | Passed actual child-process termination during a component write | No final directory; staging rejected. No hardware power-loss guarantee |
| Consumer | Actual SRAC-SPARTA CLI inspection adapter read the real export | Source-artifact inspection only; no mission assertion ingestion or external schema conformance |
| Dedicated reader | Pending replacement PAT in local token file | No administrator result is substituted for reader validation |
| Independent evaluator | Pending external person | Follow [the evaluator guide](EVALUATOR_GUIDE.md) and record the sign-off |

The local evaluation kit excludes tokens, administrative configuration, and
write-enabled fixture setup. The separate `validation_tools` scenario is a test
setup tool and is not part of the distributed read-only workflow.

## Restricted account and link visibility

Configured account ID: `sracapireader`; global role: `srac_api_reader`.
Local repository permission configuration was committed at SVN revision 28.
The role grants Login and REST GET, scoped Project/WorkItem/Module/Baseline reads
in `sracvalidation`; it denies REST POST/PATCH/DELETE, WorkItem create/modify/delete,
and resetApprovals. This configuration alone does not prove effective permissions.
Audit inherited roles/groups and run with that account's PAT before declaring it
least privilege. SOAP repository metadata may remain inaccessible; record gaps.

Visible links are retained when neighbour retrieval returns 403 or 404. They gain
`relatedArtifactAccess`: 403 is `access_denied`; 404 is
`not_found_or_not_visible`, never proof of absence. One-hop probes are bounded by
`--linked-target-limit` (100 by default). Incoming/outgoing enumeration declares
visible-principal scope and does not assert that hidden relationships are absent.
Fixture tests cover these outcomes; live restricted-target confirmation is pending.

## Completion protocol 1

New exports stage in `*.incomplete` directories. All five evidence views, their
manifest, payload digest, and cross-view agreement are checked before publication
through a same-filesystem rename. `EXPORT_STATUS.json` marks assembled packaging;
coverage may still be partial. Strict directory verification and the consumer
reject missing/inconsistent markers, staging paths, and altered components.

```powershell
py -3 exporter/verify_evidence.py exports/reader-run1
```

Individual JSON verification checks only its payload digest. Existing canonical
format 0.3 artifacts remain unchanged historical payloads; they do not retrospectively
gain completion markers. Completion protocol 1 is separate from format version 0.3.

## Consumer scope

Selected consumer: [SRAC-SPARTA](https://github.com/SRAC-Project/srac-sparta),
`impact-analysis.py --polarion-evidence PACKAGE_DIRECTORY`. The adapter independently
verifies completion and hashes and reads source identity, links, ordinary approvals,
coverage, and unknown signature properties. It imports no exporter Python modules.
It does not assign safety relevance, infer component associations, create authorized
mission/safety determinations, or validate signatures or an external SRAC schema.
Its proposed implementation requires review in the consumer repository.

## Retained limits

The controlled scenario exercised ordinary API approval/reset/reapproval records,
not a native workflow-driven approval lifecycle. Signature validity, exact approval
action time, complete baseline membership, and global atomic REST/SOAP snapshots
remain unproven. The existing controlled comparisons apply only to their tested fields.

See [machine-readable readiness](../validation/evaluation-readiness/readiness-report.json)
and the preserved supporting smoke/interruption reports in that directory.

Consumer implementation proposed in [SRAC-SPARTA draft PR #2](https://github.com/SRAC-Project/srac-sparta/pull/2).
