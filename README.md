# LearnSched

LearnSched is a Python project for simulating classic CPU scheduling algorithms and evaluating CPU-burst prediction methods.

> **Project status:** The process/workload model and classic schedulers are implemented. Prediction and evaluation features are planned; no benchmark results are claimed yet.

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
- Prediction features for a burst may use only earlier bursts from that process; evaluation splits must preserve time order.
- Linux trace collection is an optional data source and requires Linux. The simulator and tests should remain usable on other platforms.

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

## Contributors

Nahid and Sadaf will work in separate feature branches, review each other's pull requests, and share integration and final validation. Contributions will be credited based on the work actually completed.

## Limitations

This is an educational simulator, not a replacement for the operating system scheduler. Results depend on workload assumptions and trace quality. The project will document those assumptions alongside its experiments.
