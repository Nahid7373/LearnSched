# LearnSched

LearnSched is a Python project for simulating classic CPU scheduling algorithms and evaluating CPU-burst prediction methods.

> **Project status:** The process/workload model, classic and EMA-predictive schedulers, benchmark schemas, and burst-prediction evaluation are implemented. Synthetic generation and workload CSV input are available. Existing anonymized perf-sched captures have been re-evaluated, and a fresh anonymized Linux `/proc` capture has been collected and evaluated. The sampled CPU-time deltas are not exact scheduler bursts.

## Planned scope

- Simulate FCFS, non-preemptive SJF, SRTF, Round Robin, and Priority scheduling.
- Report per-process and average waiting, turnaround, and response times.
- Compare an exponential moving-average burst predictor with linear regression and random forest models.
- Evaluate prediction with MAE and RMSE using time-ordered process histories.
- Support synthetic workloads and, where available, anonymized Linux trace data.
- Generate reproducible experiment outputs for analysis.

## Data conventions

- Scheduler input represents one job per process, with a unique process ID, arrival time, CPU burst duration, and optional priority.
- Times and durations are integer milliseconds. Arrival times must be non-negative; CPU burst durations must be positive.
- Lower numeric priority values mean higher priority; Priority scheduling is non-preemptive.
- Turnaround time is completion minus arrival, waiting time is turnaround minus CPU burst, and response time is first start minus arrival. These metrics are undefined until the process has finished.
- A `Workload` preserves process order and requires unique process IDs. Use `fresh_processes()` to get independent state for each scheduler run.
- Each scheduler run uses fresh process copies and returns per-process metrics plus CPU timeline segments. Empty workloads have undefined (`None`) average metrics.
- FCFS, SJF, and Priority are non-preemptive; SRTF and Round Robin are preemptive. Round Robin requires a positive integer time quantum. Ties preserve arrival order and then input order.
- Predictive SJF orders ready jobs by EMA-estimated burst duration; predictive SRTF orders by predicted remaining duration. Estimates are rounded down to at least 1 ms for the integer simulation clock. Actual burst lengths are used only to simulate completion and report metrics. Missing process history uses the configured cold-start estimate.
- Workload CSV input requires `process_id`, `arrival_ms`, and `burst_ms`; `priority` is optional and defaults to zero. Times are integer milliseconds.
- Prediction features for a burst may use only earlier bursts from that process; evaluation splits must preserve time order.
- The optional `/proc` trace collector requires Linux and uses only the Python standard library. The simulator and tests remain usable on other platforms.

## Why SJF is optimal but not implementable

With all jobs ready and burst lengths known, SJF minimizes average waiting time.
For jobs A=3 ms and B=8 ms, SJF runs A first: waits are 0 and 3 ms (average 1.5 ms).
Running B first makes waits 0 and 8 ms (average 4 ms).
A real OS cannot know each process's future CPU-burst length in advance, so exact SJF is impractical.
LearnSched predicts bursts with EMA, linear regression, or random forest to estimate that ordering.
Actual bursts provide the SJF oracle for evaluation; prediction-based scheduling orders jobs by estimates.

## Burst prediction evaluation

The evaluator compares the validation-selected model family (linear regression
or random forest) with an EMA baseline. It splits each process history
chronologically into 60% train, 20% validation, and 20% test; tasks with fewer
than four bursts are excluded. Features are built from earlier bursts only,
model selection uses validation data, and only the selected methods are scored
on the test split. Linear-regression predictions are bounded to the minimum and
maximum log burst durations seen during training to prevent extreme
extrapolation; this does not change the random-forest or EMA predictions.

Input is a CSV with `process_id,burst_ms` columns, one burst per row in temporal
order within each process. Use anonymous or synthetic process IDs. The output
contains aggregate workload/model/split metrics and does not include process
IDs. For example:

```powershell
python -m scripts.evaluate_bursts data\bursts.csv results\prediction_metrics.csv --workload-id synthetic-demo
```

The example input CSV is not tracked in the repository. See
[prediction_methodology.md](docs/prediction_methodology.md) for the evaluation
protocol and [benchmark_schema.md](docs/benchmark_schema.md) for output fields.

### Existing perf-sched capture re-evaluation

On 2026-12-02, the current evaluator was run on two already-captured,
anonymized perf-sched datasets from 2026-11-10. This was a re-evaluation, not a
new Linux capture. The derived inputs remap task IDs, sort each task by
`seq_no`, convert `burst_us` to `burst_ms`, and omit command hashes and timing
metadata. Tasks with fewer than four bursts are excluded; test metrics use
held-out bursts after validation-based model selection.

| Workload | Eligible / excluded tasks | Test bursts | Selected EMA alpha | RF test MAE (us) | EMA test MAE (us) | RF test RMSE (us) | EMA test RMSE (us) |
|---|---:|---:|---:|---:|---:|---:|---:|
| CPU-active | 84 / 44 | 1,768 | 0.3 | 459.164 | 547.449 | 2,081.711 | 2,038.795 |
| Interactive | 109 / 50 | 3,461 | 0.8 | 307.656 | 433.735 | 1,805.110 | 2,150.290 |

Random Forest had lower test MAE on both captures, while its RMSE was higher
than EMA on both. These two captures do not establish a universal winner.
These results use the current project's evaluator and should not be combined
with archived reports from a different evaluation implementation.

The reproducible runner uses minimized inputs under
`data/processed/perf_sched_workloads/`, containing only anonymous task labels,
sequence numbers, and burst durations; command hashes and timing metadata are
excluded.

Local derived inputs and aggregate reports are
[`cpu_active_bursts.csv`](data/processed/cpu_active_bursts.csv),
[`interactive_bursts.csv`](data/processed/interactive_bursts.csv),
[`manual_cpu_active_20261202.csv`](results/manual_cpu_active_20261202.csv),
and [`manual_interactive_20261202.csv`](results/manual_interactive_20261202.csv).

### Fresh Linux `/proc` capture

On 2026-12-07, the collector sampled an isolated Ubuntu VM for 60 seconds at
100 ms intervals. It recorded 962 positive CPU-time deltas across 40 anonymous
processes in 599 samples, with no skipped proc reads. The capture is available
at [`proc_bursts.csv`](data/processed/proc_bursts.csv). The evaluator found 20
eligible and 20 excluded process histories (fewer than four bursts); the
validation and test splits contained 188 and 194 bursts, respectively.

Validation selected linear regression and EMA alpha 0.1. The selected methods
were then scored on the test split:

| Method | Split | Bursts | MAE (ms) | RMSE (ms) |
|---|---|---:|---:|---:|
| Linear regression | Validation | 188 | 5.654 | 9.179 |
| Random forest | Validation | 188 | 6.318 | 10.432 |
| EMA (alpha 0.1) | Validation | 188 | 5.426 | 8.874 |
| Linear regression | Test | 194 | 6.225 | 14.795 |
| EMA (alpha 0.1) | Test | 194 | 5.667 | 13.928 |

EMA had lower test MAE and RMSE than the selected linear model in this capture.
This single VM capture is illustrative, not evidence of a general winner. The
aggregate report is [`proc_prediction_metrics.csv`](results/proc_prediction_metrics.csv).
As described in [trace_collection.md](docs/trace_collection.md), these are
sampled CPU-time deltas, not exact scheduler dispatch-to-block bursts.

## Run the available demonstrations

Run the scheduler comparison and prediction evaluations for both bundled
anonymized perf-sched captures and the fresh `/proc` trace with one command:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_all
```

The runner generates a deterministic 10-process synthetic scheduler workload,
compares FCFS, SJF, SRTF, Round Robin (quantum 4), Priority, and Predictive SJF,
then evaluates the CPU-active, interactive, and fresh `/proc` captures. It
writes the workload, four aggregate reports, and a combined PNG dashboard to
`results/run_all/`. The dashboard has separate panels for scheduler metrics and
validation/test prediction MAE and RMSE across all three datasets. To open the
dashboard after it is saved, run:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_all --show-plots
```

Without `--show-plots`, the command saves the dashboard and prints its path
without opening a window. The command does not run unit tests or collect a new
Linux trace; run tests separately using the command below.

The console also prints an additional `Predictive SJF (with history)` comparison
for the seed-42 workload. It generates 5-8 synthetic prior bursts per process
from a separate seed (4242), without using the current burst, and applies EMA
with alpha 0.5 and a 10 ms initial estimate. This illustrative row reports
27.80/35.70/27.80 ms average waiting/turnaround/response and 6.15/6.79 ms
prediction MAE/RMSE for the current seed. It is not a real-history result and
does not change the original six-row scheduler CSV or dashboard.

## Setup

Python 3.13 or newer is required.

To reproduce the pinned runtime dependency set, install [`requirements.lock`](requirements.lock) with `python -m pip install -r requirements.lock` before `python -m pip install -e .`.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
```

## Run tests

From the repository root:

```powershell
python -m unittest discover -s tests -v
```

## Project layout

```text
simulator/  Simulation and prediction package
scripts/    Data collection and experiment entry points
tests/      Unit and integration tests
data/       Input workloads and traces
results/    Reproducible experiment outputs
docs/       Design and project documentation
```

## Synthetic workload input

Generate a reproducible workload CSV with a local random seed:

```powershell
python -m scripts.generate_workload data\workload.csv --count 10 --seed 42
```

Load that CSV in Python with `load_workload_csv("data/workload.csv")`. The same
seed and options produce the same workload. The CSV reader also accepts
anonymized or converted trace workloads that follow the documented schema; the
optional Linux collector is documented in
[trace_collection.md](docs/trace_collection.md). It records sampled CPU-time
deltas rather than exact scheduler dispatch-to-block bursts.

## Scheduler comparison

Run all five classic algorithms on the same workload CSV:

```powershell
python -m scripts.compare_schedulers data\workload.csv results\scheduler_metrics.csv --round-robin-quantum 4
```

For a combined classic-versus-predictive comparison, run:

```powershell
python -m scripts.compare_predictive_schedulers data\workload.csv results\predictive_scheduler_metrics.csv --round-robin-quantum 4
```

This compares FCFS, SJF, SRTF, Round Robin, Priority, and EMA-predictive SJF
on the same workload. It prints a text Gantt chart with idle gaps and
per-process metrics for every algorithm. The aggregate CSV includes average
waiting, turnaround, and response times, plus MAE and RMSE for Predictive SJF's
burst estimates. To use prior bursts instead of the configured cold-start
estimate, pass `--history-csv` with `process_id,burst_ms` rows in chronological
order. Only the aggregate report is written to CSV; process identifiers are not
included in it.

## Future work

Page replacement, Banker's algorithm, a web dashboard, and a real Linux
scheduler using sched_ext/eBPF are intentionally outside this project's scope.

## Contributors

Nahid and Sadaf will work in separate feature branches, review each other's pull requests, and share integration and final validation. Contributions will be credited based on the work actually completed.

## Limitations

This is an educational simulator, not a replacement for the operating system scheduler. Results depend on workload assumptions and trace quality. The project will document those assumptions alongside its experiments.
