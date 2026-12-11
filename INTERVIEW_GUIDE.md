# Explain the information boundary

Start by showing the removed failure: price-derived estimates cannot predict price fairly. In analysis.py, FEATURES is an allowlist rather than a list formed by dropping only the target.

prepare normalises and validates the input. split_blocks keeps dates or geographic cells separate. model_for puts imputation and scaling inside a pipeline. evaluate chooses the family using selection data, freezes the model, calibrates error bands and only then computes test diagnostics.

The current result is synthetic. Explain what can be verified now—feature exclusion, split boundaries, preprocessing and interface behaviour—and what still needs the authorised original dataset: real market errors, useful city support and an external evaluation.
