"""Process state and scheduling metrics."""

from dataclasses import dataclass, field, replace


@dataclass
class Process:
    """One schedulable process; all time values are integer milliseconds."""

    pid: str
    arrival_time: int
    burst_time: int
    priority: int = 0
    remaining_time: int = field(init=False)
    first_start_time: int | None = field(default=None, init=False)
    completion_time: int | None = field(default=None, init=False)

    def __post_init__(self) -> None:
        if not isinstance(self.pid, str) or not self.pid.strip():
            raise ValueError("pid must be a non-empty string")
        if isinstance(self.arrival_time, bool) or not isinstance(self.arrival_time, int):
            raise TypeError("arrival_time must be an integer")
        if self.arrival_time < 0:
            raise ValueError("arrival_time must be non-negative")
        if isinstance(self.burst_time, bool) or not isinstance(self.burst_time, int):
            raise TypeError("burst_time must be an integer")
        if self.burst_time <= 0:
            raise ValueError("burst_time must be positive")
        if isinstance(self.priority, bool) or not isinstance(self.priority, int):
            raise TypeError("priority must be an integer")
        self.remaining_time = self.burst_time

    def _require_finished(self) -> None:
        if self.completion_time is None or self.first_start_time is None:
            raise ValueError(f"{self.pid} has not finished yet; its metrics are undefined")

    @property
    def turnaround_time(self) -> int:
        self._require_finished()
        return self.completion_time - self.arrival_time

    @property
    def waiting_time(self) -> int:
        return self.turnaround_time - self.burst_time

    @property
    def response_time(self) -> int:
        self._require_finished()
        return self.first_start_time - self.arrival_time

    def fresh_copy(self) -> "Process":
        """Return the original job with its scheduling state reset."""
        return replace(self)
