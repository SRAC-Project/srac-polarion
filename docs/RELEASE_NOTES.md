# v0.3-live-pilot — read-only evaluation release

Prepared 4 December 2026. Publisher: Devashri Datta. Free of charge; Apache-2.0.
Release date: **4 December 2026**. Published as an evaluation prerelease, not
general production availability. Extension tag
v0.3-live-pilot, evidence format 0.3 and completion protocol 1 are separate identifiers.

## What's new

- Export selected Polarion Work Item content, links, ordinary approvals and comments.
- Supplement REST evidence with accessible SOAP history, historical snapshots and
  project baseline discovery.
- Inspect one consolidated JSON plus coverage, provenance and source-response views.
- Retain inaccessible linked targets as explicit access/visibility limitations.
- Verify export completion and file integrity; reject incomplete or inconsistent output.
- Run with a dedicated read-only User; no server plugin or pip dependencies.

## Compatibility clarification following API review

The API-reviewed minimum is **Polarion ALM 2512 (3.25.12)**, based on Petr Šibík's
review of the released operations. **2512 and 2606 have not been end-to-end tested**;
API availability is distinct from execution testing. 2506 lacks incoming Work Item
link retrieval and is below the minimum. See [compatibility scope](COMPATIBILITY.md).
This documentation clarification does not replace the published tag or assets.

## End-to-end tested scope

Local on-premise Polarion ALM 2612, build 20261120-0412-2612-58ca7664; Windows with Python 3.13.1.
Python 3.10+ is required. 44 automated checks passed, plus fresh DP-313–DP-317
exports, two negative cases and 11 historical compared revisions. Dedicated-reader
REST/SOAP authentication, export, restricted-target handling and REST verb denial
were demonstrated. Fresh-kit and interruption checks passed. These are local
development-agent results; another person's reproduction remains pending.

## Known limitations

Partial historical coverage remains explicit, including rejected restricted revision
metadata. Ordinary approval reset is not a tested native workflow lifecycle.
Electronic signatures and exact/native workflow approval timing are not validated.
Complete baseline membership and atomic REST/SOAP snapshots are not guaranteed.
External SRAC interoperability/schema conformance, other products/deployments,
end-to-end execution on older versions and other client OSes remain unvalidated. This is not certification,
production qualification or a compliance determination.

## Package

The versioned evaluation kit includes runtime source, installation/evaluator guides,
release notes, a preserved demo sample, report screenshots, original project icon,
license/notice, environment metadata and file hashes. Credentials, development
configuration, write-enabled fixture setup and administrative tools are excluded.
Independent-person sign-off is deliberately left pending in the supplied template.
