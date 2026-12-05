# Portal listing copy

Title: Polarion Evidence Exporter for SRAC Evaluation

Perex: Export selected Polarion Work Item evidence for SRAC evaluation without modifying data in Polarion.

Publisher: Devashri Datta. Price: Free. License: Apache License 2.0.

## Description

For engineers and reviewers evaluating selected Polarion Work Item evidence.
Select an existing Project and Work Item, optionally requesting a historical
revision and SOAP supplementation. Retrieve accessible content, incoming/outgoing
links, ordinary approvals, comments, history and project baseline information.

Review a consolidated JSON package, coverage/provenance reports and captured API
responses. Unavailable evidence and inaccessible linked targets are reported
explicitly. A verifier checks export completion and file integrity, including
hashes and matching views;
completion does not imply complete evidence coverage or source authenticity.

Start with the versioned ZIP, Python 3.10+ and a dedicated read-only User/PAT.
Follow docs/INSTALL.md to run and verify a small export. No pip dependency or
server-side plugin is required. The evaluation kit excludes administrative tools
and write-enabled fixture setup.

Known limitations: historical coverage can be partial; no electronic-signature
validation or proof of native workflow approval timing; no complete baseline
membership or atomic snapshot guarantee; no verified external SRAC consumer
interoperability/schema conformance. This is an evaluation release, not certification
or a compliance claim. Independent-person reproduction remains pending.

## Version and download

Release: v0.3-live-pilot. Release date: 4 December 2026. Evaluation prerelease. Evidence format is separately
0.3, and completion protocol is 1. Stable release URL:
https://github.com/SRAC-Project/srac-polarion/releases/tag/v0.3-live-pilot

## Compatibility

API-reviewed minimum: **Polarion ALM 2512 (3.25.12)**, based on Petr Šibík's review
of the released exporter's REST/SOAP operations. This is API availability evidence,
not an end-to-end test on older versions.

Last end-to-end tested: **on-premise Polarion ALM 2612 (3.26.12), build
20261120-0412-2612-58ca7664**, Windows, Python 3.13.1. Python 3.10+ is required.
**2512 and 2606 have not been end-to-end tested.** 2506 is below the minimum because
its REST API lacks incoming Work Item link retrieval; no workaround is included.

Other client OSes, QA/REQUIREMENTS deployments and Polarion X remain unvalidated.
No server-side plugin is required; that alone does not establish Polarion X support.
See [compatibility scope](../COMPATIBILITY.md) and
[exact tested environment](tested-environment.json).

## Listing assets and support

Primary category: Export & Import. No secondary category or directly related listings
proposed. Repository/product page: https://github.com/SRAC-Project/srac-polarion
Public support: https://github.com/SRAC-Project/srac-polarion/issues — community/best
effort, no guaranteed response time. Private listing contact is supplied directly to the Siemens listing team.
License: repository LICENSE; original artwork covered by the same Apache-2.0 terms.

Original icon: icon.svg; Portal PNG: icon-83.png; larger preview: icon-512.png.
Gallery order/captions are recorded in listing.json. The three original PNG captures
in docs/screenshots are generated demo evidence/coverage/validation reports, not
Polarion application UI captures. The third shows the original five-item milestone.
All exceed 840 × 630 pixels. No video currently available.

## What's New

### v0.3-live-pilot

- Export selected Work Item evidence with optional SOAP historical/baseline reads.
- Review consolidated evidence and explicit coverage gaps.
- Keep inaccessible linked targets visible as access/visibility limitations.
- Verify export completion and file integrity; reject incomplete or altered files.
- Use a dedicated read-only account without installing a server plugin.
- Retain explicit historical, signature, workflow timing, baseline and snapshot limits.
