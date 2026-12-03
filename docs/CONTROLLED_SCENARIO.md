# Controlled evaluation scenario — December 2, 2026

This is a bounded evaluation exercise in `sracvalidation`, separate from the
imported demo pilot. No production-scale validation is claimed. The read-only
exporter is unchanged in its write boundary; setup mutations are in the explicit
`validation_tools/controlled_scenario.py --execute` harness.

## Expected results before writes

[Expected results](../validation/controlled-sracvalidation/expected-results.json)
were written and hashed before the first mutation. They specify content values,
approval states, and link topology independently of exporter results. Request
receipts are retained in a hash-chained [setup journal](../validation/controlled-sracvalidation/setup-journal.jsonl).
Repository revision numbers were bound after each operation; expected content
and approval values were never calculated from extracted content. This is not
an independent human/UI audit or a signed external attestation.

Three newly created items:

| Role | Item |
| --- | --- |
| Subject | `sracvalidation/SRAC-511` |
| Outgoing target | `sracvalidation/SRAC-509` |
| Incoming source | `sracvalidation/SRAC-510` |

The cross-project target is existing `drivepilot/DP-313`. Only newly created
`sracvalidation` items were directly patched; the cross-project edge was created
on SRAC-511. No existing demo item was directly patched or deleted.

## Recorded sequence

| Step | Expected state | Observed repository revision |
| --- | --- | --- |
| Create | v1; response threshold 500 ms; no approval | 9 |
| Content edit | v2; threshold 400 ms | 10 |
| Add approver | admin / waiting | 11 |
| Explicit waiting update | admin / waiting | 12 |
| Approve | waiting → approved | 13 |
| Content edit | v3; threshold 300 ms | 14 |
| Reset ordinary approval | approved → waiting | 15 |
| Reapprove | waiting → approved | 16 |
| Outgoing link | SRAC-511 → SRAC-509 (`parent`) | 17 |
| Incoming link | SRAC-510 → SRAC-511 (`parent`) | 18, on source item |
| Cross-project link | SRAC-511 → drivepilot/DP-313 (`duplicates`) | 19 |

All eight extraction checkpoints passed against their predeclared content and
approval states. The final directed topology was checked separately.

## Same-revision REST/SOAP comparison

[Comparison report](../validation/controlled-sracvalidation/comparison-report.json):
**11/11 revisions (9–19) passed** for the compared observations:

- REST returns the explicitly requested revision; SOAP URI identifies the same
  requested revision and work item.
- Title, description, and ordinary approval state match predeclared expected
  states at the bound checkpoints.
- Incoming, outgoing, and cross-project directed internal links agree between
  REST and SOAP at each requested revision.
- SOAP history contains the expected ordinary-approval sequence: none → waiting,
  waiting → approved, approved → waiting, waiting → approved.

The [revision-19 single evidence file](../validation/controlled-sracvalidation/revision-19-export/consolidated-evidence.json)
is format **0.3**, contains all 11 historical snapshots, and is the canonical
controlled-run export. Its REST record is explicitly pinned to revision 19.
The [raw revision-specific REST observations](../validation/controlled-sracvalidation/same-revision-rest-responses.json)
and raw SOAP bodies in the export support the comparison.

This demonstrates equality of the compared observations in this controlled
scenario. It does **not** demonstrate an atomic REST/SOAP snapshot of all fields,
all linked objects, attachments, collections, or the repository. General
cross-protocol snapshot consistency remains unverified.

## Findings and retained gaps

1. The controlled test exposed reversed source/target endpoints on normalized
   incoming links. That mapping is corrected and regression-tested. Historical
   descriptions and derived incoming links are now explicitly requested by SOAP.
2. An approval POST carrying both approver and status returned HTTP 500. A
   read-back confirmed that no approval had been created. The journal preserves
   the failure. Recovery created the approver first, then set status separately.
3. The observed approval changes are ordinary API-driven state transitions.
   Repository-recorded timestamps are retained, but exact approval action time,
   signer authentication, and electronic-signature validity remain unknown.
4. No baseline was created for this scenario. Complete baseline membership and
   collection membership remain untested. Project discovery/base-revision
   retrieval is not promoted to membership proof.
5. Earlier checkpoint files remain local original observations. The published
   checkpoint summary and final revision-19 export identify the corrected
   comparison; preliminary normalized-link output is not the canonical export.

## Reproduce a new run deliberately

Use a fresh run label and output directory in the evaluation installation.
Preparing expectations alone performs no Polarion writes:

```powershell
py -3 validation_tools/controlled_scenario.py --repo . --scenario-id srac-controlled-next-run --output exports/controlled-next
```

Inspect the expectation file before the explicit mutation step:

```powershell
py -3 validation_tools/controlled_scenario.py --repo . --output exports/controlled-next --execute
```

The setup tool refuses automatic replay of an existing journal. `--resume` is
for an inspected interrupted run and checks the journal chain and test-item
labels. The tool does not delete fixtures. The published analyzer currently
targets this recorded revision-19 export; a different run needs its own recorded
revision mapping and export directory rather than reusing these revision numbers.

Current automated checks: **29 exporter tests + 3 controlled-comparison tests +
4 offline regression tests = 36 passing tests**.

```powershell
py -3 -m unittest discover -s exporter -p "test_*.py" -v
py -3 -m unittest discover -s validation_tools -p "test_*.py" -v
py -3 -m unittest discover -s tests -v
```
