# Screenshot provenance

The PNG files in `docs/screenshots/` are genuine headless Chromium browser
captures of the adjacent HTML release reports. Those reports are generated
from the packaged live JSON evidence and validation report. They are **not
screenshots of Polarion's user interface**, and no UI verification is inferred.

| Screenshot | Source data | Purpose |
| --- | --- | --- |
| `01-dp313-evidence.png` | `samples/DP-313/consolidated-evidence.json` | Requirement, parent, approval/comment observations, unknown signature properties |
| `02-coverage.png` | `samples/DP-313/coverage-report.json` | Coverage levels and the boundaries of completeness |
| `03-five-item-validation.png` | `validation/validation-report.json` | Exact DP-313–DP-317 results and scope limits |

Each HTML page names its source and observation time. The HTML is included so
the view can be opened directly and compared with its underlying JSON. No
external scripts, resources, user sessions, or authentication tokens are used.
