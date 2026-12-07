# Linux `/proc` trace collection

The collector samples `/proc/<pid>/stat` and writes `process_id,burst_ms`
records that can be passed to `scripts/evaluate_bursts.py`. It emits anonymous
labels, CPU-time deltas in milliseconds, and no raw PIDs or command names.

Run from the project directory in an isolated Ubuntu VM:

```bash
python3 -m scripts.collect_proc_traces "$HOME/learnsched-capture/proc_bursts.csv" \
  --duration-seconds 60 \
  --interval-ms 100
```

The output can be evaluated on a machine with the project's Python
dependencies:

```powershell
python -m scripts.evaluate_bursts data\processed\proc_bursts.csv results\proc_prediction_metrics.csv --workload-id fresh-proc-capture
```

Keep the trace in a private location and copy only the anonymized CSV if needed.
The project evaluator requires Python 3.13 or newer; the collector itself uses
only the Python standard library.

## What the measurements mean

`/proc/<pid>/stat` exposes cumulative CPU-time counters in clock ticks. The
collector subtracts consecutive counters for each process identity and records
positive deltas. It identifies a process using PID plus start time internally,
then writes a generated `P####` label so PID reuse does not combine histories.
Names and raw PIDs are never written to the CSV.

These are **sampled CPU-time deltas, not exact scheduler dispatch-to-block
bursts**. Multiple short runs can be merged between samples, activity shorter
than the kernel tick or sampling interval can be missed, and a process that
exits between samples may have its final delta omitted. The 100 ms default is
for a small classroom demonstration, not high-resolution measurement.
Inaccessible or vanished processes are skipped and counted in the completion
message. Use an isolated VM and explain these limitations when presenting.
