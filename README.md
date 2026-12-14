# When Should a Price Estimate Ask for Review?

This project began as coursework. The current independent portfolio revision was developed with help from AI coding agents. I’m continuing to review that revision while learning and applying leakage prevention, feature selection and regression evaluation.

[![Project checks](https://github.com/dw733/ontario-housing-price-regression/actions/workflows/tests.yml/badge.svg)](https://github.com/dw733/ontario-housing-price-regression/actions/workflows/tests.yml)

The original notebook constructed a Zolo-style estimate from the target price and included it as an input. That leaked the answer. The revised implementation replaces that workflow with an explicit allowlist of pre-estimate features and separate training, selection, calibration and test blocks.

The current published run uses **480 synthetic demonstration records**. It verifies the software; it does not establish Ontario market accuracy. The original housing CSV was not available in the repository or recovered saved files.

## Try the estimate review report

Download or clone the repository and open [report.html](report.html). Select a held-out record to inspect its estimate, calibration error band, city support count and observed target. Baseline comparisons, city-level errors and feature ablations share the same recorded split.

```bash
# From the repository root, in a Python 3.12 environment:
python -m pip install -r requirements.txt
python analysis.py --demo
python -m unittest -v
```

## Use an actual authorised dataset

```bash
python analysis.py --data data/data_on.csv
```

Required fields are price, beds, baths, sqft, latitude and longitude. The original property-beds/property-baths/property-sqft names are supported. Optional city, property_type and sold_date fields are documented in [DATA_CONTRACT.md](DATA_CONTRACT.md).

Real-data outputs go to an ignored results/private folder. Raw housing files are also ignored. Confirm whether price means asking or sold price and confirm source permissions before drawing or publishing conclusions.

## Decisions made explicit

- Only the listed features can enter the model. Unknown and price-derived fields are excluded.
- Complete sale dates create chronological blocks. Otherwise, disjoint 0.1-degree cells create a geographic-transfer experiment.
- A global median and training-city median sit beside linear regression, Ridge and random forest.
- Preprocessing fits on training data. Selection chooses a family before calibration and test.
- Calibration sets a symmetric residual-error band. Its actual test coverage is measured.
- City support counts do not pretend to be professionally matched comparable properties.
- Feature ablations diagnose the fixed selected family; they do not choose another model on the test set.

The rewritten [notebook](Ontario-Housing.ipynb) follows the same pipeline. The [historical coursework report](Original-Report.md) is explicitly superseded; its original performance and model-ranking claims are not current results.

[Demo evidence](results/demo/evidence.json) · [Walkthrough](INTERVIEW_GUIDE.md). The later portfolio revision and its documentation used AI assistance.

[Verification record](docs/VERIFICATION.md)
