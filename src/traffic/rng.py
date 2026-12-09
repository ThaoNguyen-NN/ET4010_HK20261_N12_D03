import random
from math import isfinite, log1p
from typing import Optional


class RNG:
    """Reproducible random number generator for the simulation."""

    def __init__(self, seed: Optional[int] = None) -> None:
        if seed is not None:
            if isinstance(seed, bool) or not isinstance(seed, int):
                raise ValueError("seed must be an integer or None")

        self.seed = seed
        self._random = random.Random(seed)

    def random(self) -> float:
        """Return a random number in [0, 1)."""
        return self._random.random()

    def exponential(self, rate: float) -> float:
        """
        Generate an exponential random variable.

        Args:
            rate: Event arrival rate, in events per millisecond.

        Returns:
            Inter-arrival time in milliseconds.
        """
        if isinstance(rate, bool) or not isinstance(rate, (int, float)):
            raise ValueError("rate must be a number")

        if not isfinite(rate) or rate <= 0:
            raise ValueError("rate must be finite and > 0")

        u = self.random()
        return -log1p(-u) / rate
