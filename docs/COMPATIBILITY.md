# Polarion compatibility and verification scope

**API-reviewed minimum: Polarion ALM 2512 (3.25.12).** Petr Šibík's review of
the released exporter's REST and SOAP operations identified 2512 as the first
release providing all required operations. This establishes API availability,
not end-to-end execution on that release.

**Last end-to-end tested: on-premise Polarion ALM 2612 (3.26.12), build
`20261120-0412-2612-58ca7664`**, on Windows with Python 3.13.1. The client requires
Python 3.10+. See the [installed environment record](portal/tested-environment.json).

| Polarion release | API minimum / execution evidence |
| --- | --- |
| 2506 | Below the minimum: the incoming Work Item links REST endpoint is unavailable, according to the API review. No workaround is included in v0.3-live-pilot. |
| 2512 | API-reviewed minimum; not end-to-end tested. |
| 2606 | At or above the API-reviewed minimum; not end-to-end tested. |
| 2612 | Last end-to-end tested release, at the exact build above. |

Do not describe 2512 or 2606 as end-to-end tested. Being above the minimum is not
a claim that every intervening or future release has been exercised. Separate
Polarion QA/REQUIREMENTS deployments, Polarion X and other client operating systems
remain unvalidated. No server-side plugin is required; that does not establish
Polarion X compatibility.

## Interpretation and future changes

Unavailable API operations and inaccessible evidence are coverage limitations,
not proof that no evidence exists. A successful query returning an empty collection
is a different observation. The exporter retains failed request/coverage notes;
an HTTP 404 can also mean a resource is not visible, so it must not automatically
be classified as either an absent resource or an unavailable operation.

For future versions, review new REST and SOAP calls against the intended minimum
and older target releases, including 2512 and 2606. Where an operation differs or
is unavailable, use a supported alternative where practical; otherwise report
the limitation clearly or raise the minimum if the operation is essential.
This is maintenance guidance, not a claim that version detection or fallbacks
have been added to v0.3-live-pilot.

## Export completion and file integrity

The supplied verifier checks **export completion and file integrity**, including
required files, completion state, recorded hashes and agreement between exported
views. Successful verification does not establish complete evidence coverage,
source authenticity, signature validity, certification or compliance.

Independent-person reproduction remains pending. The source documentation reflects
the subsequent API review; the already published v0.3-live-pilot tag and download
remain unchanged and retain the documentation captured at publication.
