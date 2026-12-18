# Ontario asking prices by location

How much can location explain on its own? Across **21,451 historical Ontario listings**, the model’s mean absolute error was $298,950 CAD versus $316,274 for the training median. That gap is small compared with the remaining error.

[**Explore asking prices**](https://dw733.github.io/applied-data-science-portfolio/housing.html) · [Download HTML](https://github.com/dw733/ontario-housing-price-regression/raw/refs/heads/main/explore.html)

![Ontario asking prices by location interactive preview](preview.png)

The [July 2016 source](https://www.kaggle.com/datasets/mnabaee/ontarioproperties) records asking prices. The [Canadian Urban Data Catalogue](https://data.urbandatacentre.ca/dataset/house-sales-in-ontario) lists CC0. There are no confirmed sale prices or property types. Run `python listings.py` to download the archive or supply its ZIP path. [Area results](listings.json) exclude addresses and show only labels with 30+ records.

I restricted prices to $50,000–$5 million, kept complete records within the geographic bounds in the script and deduplicated on area, coordinates and price. A random forest fits log prices using coordinates only. Five folds hold out entire 0.1-degree cells. Nearby cells can still be similar. Coordinate permutation scores measure changes in log error.

## Earlier coursework and synthetic pipeline

[![Project checks](https://github.com/dw733/ontario-housing-price-regression/actions/workflows/tests.yml/badge.svg)](https://github.com/dw733/ontario-housing-price-regression/actions/workflows/tests.yml)

The original notebook constructed a Zolo-style estimate from the target price and included it as an input. That leaked the answer. The revised implementation replaces that workflow with an explicit allowlist of pre-estimate features and separate training, selection, calibration and test blocks.

The separate pipeline demonstration uses **480 synthetic demonstration records**. It verifies the software; it does not establish Ontario market accuracy. The original housing CSV was not available in the repository or recovered saved files.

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

[Demo evidence](results/demo/evidence.json) · [Walkthrough](INTERVIEW_GUIDE.md).

[Verification record](docs/VERIFICATION.md)

Coursework with a personal extension. AI assistance used for development and documentation.
