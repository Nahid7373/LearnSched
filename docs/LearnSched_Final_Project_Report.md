# LearnSched
## CPU Scheduling Simulator with Burst-Time Prediction

**CSE 321 - Operating Systems**  
**Final project report**  
**Team:** Copywriters (Team #21), Batch 61  
**Members:** Sadaf (Student ID: 232-115-185); Nahid (Student ID: 242-115-291)  
**Date:** December 8, 2026

---

## Abstract

LearnSched is an educational Python simulator for comparing classic CPU scheduling algorithms and evaluating methods for predicting CPU-burst durations. It implements FCFS, SJF, SRTF, Round Robin, Priority, and EMA-based predictive scheduling. Its prediction experiments compare an exponential moving average (EMA) baseline with Linear Regression and Random Forest models using chronological, per-task histories. The project evaluates anonymized Linux trace-derived data and a deterministic synthetic scheduler workload. In the three bundled prediction captures, the final test partitions contain 5,423 bursts. Results vary by capture: Random Forest has lower MAE on the two perf-sched captures, while EMA has lower RMSE on CPU-active and lower MAE and RMSE on the fresh procfs capture. These results are preliminary and do not show that one method is universally best.

## 1. Introduction and problem statement

An operating system scheduler selects a ready process to run on the CPU. The choice affects how long processes wait, how quickly each first receives CPU time, and when they complete. Shortest Job First (SJF) minimizes average waiting time when all jobs are ready and their burst lengths are known. In a real system, however, the next CPU burst is not known in advance. [1]

LearnSched explores this gap in an educational simulator. It compares scheduling policies on controlled workloads and tests whether past burst observations can help estimate a later burst. It is not a Linux scheduler replacement and does not change kernel scheduling behavior.

## 2. Objectives and scope

### Objectives

- Implement classic CPU scheduling policies and calculate waiting, turnaround, and response times.
- Represent preemption and CPU execution segments in a Gantt-style schedule.
- Implement EMA-based predictive SJF/SRTF and compare them with classic policies.
- Build burst-history features and evaluate Linear Regression and Random Forest predictors.
- Use time-ordered evaluation so each prediction uses only prior observations.
- Evaluate bundled anonymized perf-sched and Linux `/proc`-derived captures, as well as deterministic synthetic workloads.

### Scope

The simulator covers FCFS, non-preemptive SJF, preemptive SRTF, Round Robin, non-preemptive Priority, EMA-predictive SJF/SRTF, and burst-prediction evaluation. It models process arrivals, CPU bursts, priorities, and basic scheduling metrics. It does not model kernel dispatch overhead, implement every operating-system policy, or modify the Linux scheduler. Page replacement, Banker's algorithm, a web dashboard, and sched_ext/eBPF scheduling are outside the current scope. [2]

### Technology

The project uses Python 3.13 or newer. The simulator and tests use Python's standard library; prediction uses NumPy and scikit-learn, and the experiment dashboard uses Matplotlib and Seaborn. Tests use `unittest`. Dependencies and setup are recorded in `pyproject.toml` and `requirements.lock`. [2]

## 3. Operating-system concepts

- **Ready queue and dispatch:** the scheduler chooses among processes that have arrived and are ready to run.
- **Non-preemptive scheduling:** FCFS, SJF, and Priority keep a selected process on the CPU until its burst completes.
- **Preemption:** SRTF can switch when a shorter remaining job becomes ready; Round Robin switches after its configured time quantum.
- **Scheduling metrics:** turnaround is completion minus arrival; waiting is turnaround minus CPU burst; response is first start minus arrival.
- **Convoy effect and starvation:** FCFS can make short jobs wait behind a long job. SJF and Priority can delay long or low-priority jobs; aging is a possible mitigation but is not implemented.
- **Burst estimation:** EMA updates an estimate using the previous prediction and the most recently observed burst. ML predictors use features derived from prior bursts.
- **Procfs observation:** `/proc/<pid>/stat` exposes cumulative CPU-time counters. Sampling differences estimates CPU activity; it does not directly provide exact dispatch-to-block burst boundaries. [3]

## 4. System architecture and design

The system has four main layers:

1. **Process and workload model:** a process stores its ID, arrival time, burst duration, optional priority, and scheduling state. Workloads provide independent process copies for fair algorithm comparisons.
2. **Schedulers:** classic and EMA-predictive schedulers operate on the same workload model and produce execution segments and metrics.
3. **Prediction and evaluation:** burst-history features feed EMA, Linear Regression, or Random Forest predictors. Evaluation preserves temporal order, selects models/settings on validation data, and scores the selected methods on held-out test data.
4. **Data and experiment scripts:** scripts load synthetic or anonymized trace-derived data, run comparisons, print reports, and save CSV and dashboard outputs.

The primary experiment entry point is `python -m scripts.run_all`. It creates a deterministic synthetic scheduler workload, prints a separate history-based Predictive SJF comparison, evaluates the three bundled prediction captures, and saves reproducible outputs under `results/run_all/`. The command does not collect a new Linux trace. [2]

## 5. Implementation and features

### Scheduling

The classic scheduler suite includes FCFS, SJF, SRTF, Round Robin with a configurable positive quantum, and Priority where a lower numeric value means higher priority. Schedulers work on fresh process copies so that results from one algorithm do not mutate inputs for another. Results include per-process and average waiting, turnaround, and response metrics, as well as CPU segments.

Predictive SJF orders ready jobs by an EMA estimate of their next burst. Predictive SRTF uses estimated remaining durations. Actual bursts determine simulated completion; predictions affect ordering rather than replacing the simulated workload.

### Burst prediction

The EMA baseline uses:

`next estimate = alpha * latest actual burst + (1 - alpha) * previous estimate`

The ML feature extractor uses a recent history window, prior bursts, an exponential average, variance, and an optional nice-value hint. Linear Regression and Random Forest are trained on log-transformed burst durations; predictions are converted back to duration units.

### Evaluation and trace collection

Each eligible task history is split chronologically into 60% training, 20% validation, and 20% test segments. Histories shorter than four bursts are excluded. Validation selects the ML family and EMA setting; selected methods are evaluated on the test segment. For sequential one-step prediction, the target enters history only after that target has been predicted. Prediction quality is reported using MAE and RMSE.

The Linux collector samples anonymized `/proc` CPU-time counters. The bundled perf-sched data are also anonymized. Trace-derived durations remain subject to source-specific measurement limitations; the project does not treat sampled procfs deltas as exact CPU bursts. [3]

## 6. Experiments and results

### 6.1 Experimental data and protocol

The prediction evaluation uses three bundled captures:

| Capture | Full input observations | Histories (eligible / excluded) | Held-out test bursts |
|---|---:|---:|---:|
| CPU-active perf-sched | 8,766 reported bursts | 84 / 44 | 1,768 |
| Interactive perf-sched | 17,183 reported bursts | 109 / 50 | 3,461 |
| Fresh Linux `/proc` | 962 positive sampled deltas | 20 / 20 | 194 |
| **Total test set** | Different source measurements | **213 / 114** | **5,423** |

The two perf-sched counts are reported burst records. The procfs count is positive sampled CPU-time deltas, so it is not an identical measurement type. Short histories are excluded before 60/20/20 evaluation. Results from the three captures should not be interpreted as a large or representative sample of all Linux workloads.

The separate scheduler comparison uses a deterministic synthetic workload of 10 processes with seed 42. A separate history-based Predictive SJF demonstration generates 5-8 synthetic prior bursts per process from a different seed. Those generated histories are independent of the current target burst and are illustrative, not real process histories.

### 6.2 Held-out prediction results

All durations below are milliseconds. EMA settings were selected using validation data; test scores were calculated after selection.

| Capture | Selected ML | Test bursts | ML MAE | ML RMSE | EMA alpha | EMA MAE | EMA RMSE |
|---|---|---:|---:|---:|---:|---:|---:|
| CPU-active | Random Forest | 1,768 | 0.459 | 2.082 | 0.3 | 0.547 | 2.039 |
| Interactive | Random Forest | 3,461 | 0.308 | 1.805 | 0.8 | 0.434 | 2.150 |
| Fresh `/proc` | Linear Regression | 194 | 6.225 | 14.795 | 0.1 | 5.667 | 13.928 |

Random Forest has lower MAE on the two perf-sched captures. On CPU-active, its RMSE is slightly higher than EMA; on interactive, it is lower on both metrics. For the fresh `/proc` capture, EMA has lower MAE and RMSE than Linear Regression. The mixed outcomes do not establish a universal ML advantage. The procfs capture is one 60-second collection from a single Ubuntu VM sampled at 100 ms intervals. [2]

### 6.3 Synthetic scheduler comparison

Average metrics for the seed-42, 10-process synthetic workload:

| Algorithm | Waiting (ms) | Turnaround (ms) | Response (ms) |
|---|---:|---:|---:|
| FCFS | 34.30 | 42.20 | 34.30 |
| True SJF | 19.40 | 27.30 | 19.40 |
| SRTF | 13.70 | 21.60 | 9.10 |
| Round Robin | 29.10 | 37.00 | 10.90 |
| Priority | 28.60 | 36.50 | 28.60 |
| Predictive SJF, cold start | 34.30 | 42.20 | 34.30 |
| Predictive SJF, synthetic history | 27.80 | 35.70 | 27.80 |

True SJF is an oracle because it uses the actual bursts. In this run the cold-start Predictive SJF result matches FCFS, while the independent synthetic-history variant changes the ordering. The history result demonstrates a controlled feature, not a measured improvement on real process histories. [4]

### 6.4 Verification and reproducibility

The complete test command was run from the project root:

`python -m unittest discover -s tests -v`

**Result:** 69 tests passed. The complete demo command, `python -m scripts.run_all`, also completed and generated scheduler reports, prediction reports, and a PNG dashboard. Demo results can be regenerated from the bundled inputs. [2]

## 7. Individual contribution summary

This summary reflects GitHub-authored commits and the associated changes. It describes project tasks, not effort percentages; commit counts do not measure time or total contribution.

### Sadaf

- Implemented the classic schedulers and their focused tests. [5]
- Added the initial EMA predictor, predictive SJF/SRTF, synthetic workload support, and related tests. [6]
- Added Gantt output and predictive scheduler comparison tooling/tests. [7]

### Nahid

- Added the initial process/workload model and metrics with tests. [8]
- Implemented the ML feature and model pipeline, baselines, and chronological burst evaluation. [9]
- Added the anonymized Linux `/proc` trace collector and tests. [10]
- Added the separate independent-history Predictive SJF comparison and integration tests. [11]
- Maintained experiment documentation and reproducible result/demo reporting.

Some project files were subsequently modified by both contributors. The commit record documents authorship of particular changes; it cannot establish a precise percentage of overall effort.

## 8. Limitations and future improvements

### Limitations

- Procfs data are sampled at 100 ms; short bursts can be missed, merged, or quantized, and the measurements are not exact dispatch-to-block events.
- Only two perf-sched workloads and one fresh single-VM procfs capture are included.
- Synthetic data and the synthetic-history scheduler demonstration are controlled examples, not evidence of real-world generalization.
- The simulator does not charge context-switch latency, model all kernel behavior, or modify Linux scheduling.
- Scheduler results depend on workload assumptions. Trace-based first-burst ordering is illustrative where arrival timestamps are unavailable.
- Results do not show that ML always outperforms EMA or improves a production operating system.

### Future improvements

- Collect and evaluate more independent traces across machines and workload types.
- Use higher-resolution, validated scheduler-event traces and quantify burst-reconstruction uncertainty.
- Evaluate realistic arrivals and process histories in scheduler comparisons.
- Compare against additional prediction baselines and report uncertainty across multiple captures.
- Consider future educational extensions such as page-replacement algorithms or Banker's algorithm.

## 9. References

1. A. Silberschatz, P. B. Galvin, and G. Gagne, *Operating System Concepts*, 10th ed., Wiley, 2018, Chapter 5.
2. Nahid7373 and Sarwarsadaf, *LearnSched source repository and README*, https://github.com/Nahid7373/LearnSched (accessed December 8, 2026).
3. Linux man-pages project, `proc_pid_stat(5)`, https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html (accessed December 8, 2026).
4. LearnSched, `scripts/run_all.py` and `scripts/predictive_sjf_with_history.py`, https://github.com/Nahid7373/LearnSched (accessed December 8, 2026).
5. Sarwarsadaf, “Days 3-4: add classic schedulers,” commit `68fd836`, https://github.com/Nahid7373/LearnSched/commit/68fd836b78029e5c93603eb961627e7ce04c7bf2.
6. Sarwarsadaf, “Days 5-6: add predictive scheduling and workloads,” commit `fbfec8f`, https://github.com/Nahid7373/LearnSched/commit/fbfec8ff441ae6bc5da3f25d00846cd8f1d21122.
7. Sarwarsadaf, “Add Gantt output and predictive scheduler comparison,” commit `1745ed4`, https://github.com/Nahid7373/LearnSched/commit/1745ed4393ee6444bd78d1dd696b99605b196501.
8. Nahid7373, “Day 2: add process workload and metrics,” commit `9999d76`, https://github.com/Nahid7373/LearnSched/commit/9999d76056f5396d31d925564133ce3af90fa2fb.
9. Nahid7373, “Days 7-9: add burst prediction evaluation,” commit `ef0fe0b`, https://github.com/Nahid7373/LearnSched/commit/ef0fe0bb6e6aec8da8a2d97015037d462d875e48.
10. Nahid7373, “Add anonymized Linux proc trace collector,” commit `2215a4e`, https://github.com/Nahid7373/LearnSched/commit/2215a4ed957e1948c5da9b2edb9d77327e9ec35c.
11. Nahid7373, “Add independent-history Predictive SJF comparison,” commit `8e62b26`, https://github.com/Nahid7373/LearnSched/commit/8e62b26053bf7e15a12ad1072ceba46c2a0e220f.

