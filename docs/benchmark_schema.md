# Benchmark row schemas

All time values and prediction errors are expressed in milliseconds. These
schemas define future CSV output contracts; they do not contain or imply
benchmark results.

## Scheduler comparison

Write one row per workload and scheduling algorithm, with columns in this order:

```text
workload_id,algorithm,process_count,average_waiting_ms,average_turnaround_ms,average_response_ms
```

The three average metrics are computed over the same workload. An empty
workload has `process_count=0` and empty average-metric cells; a non-empty
workload must report all three metrics.

## Burst-prediction evaluation

Write one row per workload, model, and evaluation split, with columns in this
order:

```text
workload_id,model,split,sample_count,mae_ms,rmse_ms
```

`split` is `validation` or `test`; training scores are not comparison results.
Use validation scores for selecting models and baseline settings. Score the
test split only after selection is fixed. `sample_count` records the number of
identical held-out targets used for both MAE and RMSE.

For actual durations `y` and predictions `y_hat` over `n` targets:

```text
MAE  = sum(abs(y_hat - y)) / n
RMSE = sqrt(sum((y_hat - y) ** 2) / n)
```

The scheduler and prediction reports are separate because they measure
different outcomes: scheduling delays versus burst-duration prediction error.
