# Burst prediction methodology

## Input and units

The evaluator accepts a CSV with `process_id` and `burst_ms` columns. Rows must
be in temporal order within each process, and burst durations must be finite
positive values in milliseconds. Use synthetic or anonymous process IDs. IDs
are used only to group histories and are not written to aggregate reports.

## History features

For each target burst, the feature extractor uses only prior observations from
the same process: the latest four bursts, an exponential average, recent-window
population variance, and an optional nice-value hint (default zero). Missing
history slots are zero-filled. Training examples are built by extending the
history one burst at a time; the target burst is never part of its own features.

## Chronological evaluation

Tasks with at least four bursts are split independently in their original
order: the first 60% for training, the next 20% for validation, and the final
20% for testing. Shorter tasks are excluded and counted.

Linear regression and a seeded random forest are trained on the training
segments to predict log burst duration. Predictions are exponentiated back to
milliseconds. During validation and test scoring, each prediction uses the
observed earlier history, appending each actual burst only after scoring it.

The validation split selects the ML family by MAE and tunes the EMA alpha over
0.0 through 1.0 in increments of 0.1. EMA initialization is computed only from
training data. After selection, only the selected ML model and EMA setting are
scored on test, once. Both methods use identical target bursts for each split;
MAE and RMSE are in milliseconds.

## Limits

This evaluates one-step burst prediction, not scheduler performance. The input
trace source, sampling resolution, workload mix, and small sample counts can
limit generalization. The script does not copy, anonymize, or validate the
provenance of input traces; only provide data you are permitted to use.
