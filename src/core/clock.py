from math import isfinite


class SimulationClock:
    """Global simulation clock. Time unit: milliseconds."""

    def __init__(self, start_time_ms: float = 0.0):
        self._validate_time(start_time_ms)
        self._current_time_ms = float(start_time_ms)

    @staticmethod
    def _validate_time(time_ms: float) -> None:
        if isinstance(time_ms, bool) or not isinstance(time_ms, (int, float)):
            raise TypeError("time_ms must be a number")

        if not isfinite(time_ms):
            raise ValueError("time_ms must be finite")

        if time_ms < 0:
            raise ValueError("time_ms must be non-negative")

    @property
    def current_time_ms(self) -> float:
        return self._current_time_ms

    def advance_to(self, time_ms: float) -> None:
        self._validate_time(time_ms)

        if time_ms < self._current_time_ms:
            raise ValueError("Simulation time cannot move backwards")

        self._current_time_ms = float(time_ms)
