"""LearnSched CPU scheduling simulator."""

from .process import Process
from .predictive_scheduler import PredictiveSJF, PredictiveSRTF
from .predictor import BurstPredictor
from .scheduler import FCFS, Priority, RoundRobin, SJF, SRTF, ScheduleResult, Segment
from .synthetic import generate_synthetic_workload
from .workload import Workload, load_workload_csv

__version__ = "0.1.0"

__all__ = [
    "BurstPredictor",
    "FCFS",
    "Priority",
    "PredictiveSJF",
    "PredictiveSRTF",
    "Process",
    "RoundRobin",
    "SJF",
    "SRTF",
    "ScheduleResult",
    "Segment",
    "Workload",
    "generate_synthetic_workload",
    "load_workload_csv",
    "__version__",
]
