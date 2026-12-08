"""Deterministic mock sensors for local development and tests.

The mock LIDAR follows the ``read()`` interface used by ``LidarReader`` and
returns distances in meters without requiring hardware.
"""

from typing import Iterable, List, Optional


class MockLidarSensor:
    """A configurable, hardware-free LIDAR sensor.

    Args:
        readings: Distances in meters returned by :meth:`read`. Defaults to a
            small sample scan.
        max_distance: Maximum supported distance in meters.
        port: Optional port value retained for compatibility with
            ``LidarReader``.

    Raises:
        ValueError: If the maximum distance is not positive, or a reading is
            negative or greater than the configured maximum.
    """

    def __init__(
        self,
        readings: Optional[Iterable[float]] = None,
        max_distance: float = 10.0,
        port: str = "mock://lidar",
    ) -> None:
        if max_distance <= 0:
            raise ValueError("max_distance must be positive")

        self.port = port
        self.max_distance = float(max_distance)
        self._readings: List[float] = []
        self.set_readings([1.0, 2.0, 3.0] if readings is None else readings)

    def set_readings(self, readings: Iterable[float]) -> None:
        """Replace the scan that subsequent calls to :meth:`read` return."""
        values = [float(distance) for distance in readings]
        if any(distance < 0 or distance > self.max_distance for distance in values):
            raise ValueError(
                f"readings must be between 0 and {self.max_distance} meters"
            )
        self._readings = values

    def read(self) -> List[float]:
        """Return a copy of the current distance scan in meters."""
        return self._readings.copy()

    def reset(self) -> None:
        """Reset the scan to the default sample values."""
        self.set_readings([1.0, 2.0, 3.0])


# Alias with a reader-oriented name for code that mirrors ``LidarReader``.
MockLidarReader = MockLidarSensor
