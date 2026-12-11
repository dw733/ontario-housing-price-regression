# Verification

Checked on December 11, 2026 with Python 3.12.

## Automated tests

`python -m unittest -v`: **4 tests passed**.

## Run and interaction checks

- python analysis.py --demo: completed the four-block experiment on 480 synthetic demonstration records.
- JavaScript DOM check: selecting another held-out record updates the estimate table.
- The original market dataset is unavailable. Synthetic demo scores verify the workflow and do not establish Ontario market accuracy.

Interface interactions were checked with a JavaScript DOM runtime against the actual pages and running APIs. This checks controls and application logic; it does not establish native browser layout or rendering.
