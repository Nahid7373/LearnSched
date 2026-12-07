# LearnSched

LearnSched is a Python project for simulating classic CPU scheduling algorithms and evaluating CPU-burst prediction methods.

> **Project status:** The process/workload model, classic and EMA-predictive schedulers, benchmark schemas, and burst-prediction evaluation are implemented on separate feature branches. Synthetic generation and workload CSV input are available. No real-workload benchmark results are claimed.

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

## Burst prediction evaluation

The evaluator compares the validation-selected model family (linear regression
or random forest) with an EMA baseline. It splits each process history
chronologically into 60% train, 20% validation, and 20% test; tasks with fewer
than four bursts are excluded. Features are built from earlier bursts only,
model selection uses validation data, and only the selected methods are scored
on the test split.

Input is a CSV with `process_id,burst_ms` columns, one burst per row in temporal
order within each process. Use anonymous or synthetic process IDs. The output
contains aggregate workload/model/split metrics and does not include process
IDs. For example:

```powershell
python -m scripts.evaluate_bursts data\bursts.csv results\prediction_metrics.csv --workload-id synthetic-demo
```

The input CSV is not included in the repository. See
[prediction_methodology.md](docs/prediction_methodology.md) for the evaluation
protocol and [benchmark_schema.md](docs/benchmark_schema.md) for output fields.

## Setup

Python 3.13 or newer is required.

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
