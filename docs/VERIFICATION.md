# Verification

Checked on December 11, 2026 with Python 3.12.

## Automated tests

`python -m unittest -v`: **5 tests passed**.

## Run and interaction checks

- python analysis.py --demo: completed the four-block experiment on 480 synthetic demonstration records.
- JavaScript DOM check: selecting another held-out record updates the estimate table.
- The original market dataset is unavailable. Synthetic demo scores verify the workflow and do not establish Ontario market accuracy.

Interface interactions were checked with a JavaScript DOM runtime against the actual pages and running APIs. This checks controls and application logic; it does not establish native browser layout or rendering.

A dataset-byte check also verifies that the bundled CSV matches the recorded evidence hash. `.gitattributes` preserves the reference file without line-ending conversion.
