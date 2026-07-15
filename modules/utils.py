"""Pure utility functions for the NTE Cafe automation bot."""
import logging
import random
from datetime import datetime


def ratio_to_pixel(ratio_x: float, ratio_y: float, screen_width: int, screen_height: int) -> tuple[int, int]:
    """Convert ratio coordinates (0.0-1.0) to pixel coordinates."""
    return (int(ratio_x * screen_width), int(ratio_y * screen_height))


def pixel_to_ratio(x: int, y: int, screen_width: int, screen_height: int) -> tuple[float, float]:
    """Convert pixel coordinates to ratio coordinates (0.0-1.0)."""
    return (x / screen_width, y / screen_height)


def clamp(val: float, min_val: float, max_val: float) -> float:
    """Clamp value to range [min_val, max_val]."""
    return max(min_val, min(max_val, val))


def jitter_coords(x: int, y: int, jitter_range: int) -> tuple[int, int]:
    """Add random ±jitter to coordinates for humanization."""
    return (
        x + random.randint(-jitter_range, jitter_range),
        y + random.randint(-jitter_range, jitter_range),
    )


def rand_range(min_val: float, max_val: float) -> float:
    """Return random float in range [min_val, max_val]."""
    return random.uniform(min_val, max_val)


def setup_logging(log_level: str = "INFO", log_file: str | None = None) -> None:
    """Configure Python logging with a consistent format.

    Args:
        log_level: Level string such as ``"INFO"`` or ``"DEBUG"``.
        log_file: Optional file path to also write logs to.
    """
    fmt = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_file is not None:
        handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
    logging.basicConfig(level=getattr(logging, log_level.upper(), logging.INFO),
                        format=fmt, handlers=handlers)


def get_timestamp() -> str:
    """Return ISO 8601 timestamp string for logging."""
    return datetime.now().isoformat()


def parse_coord_dict(d: dict | None) -> tuple[float, float]:
    """Safe dict parsing for config coordinates.

    Handles ``None``, empty dicts, or partial dicts gracefully.
    """
    if d is None:
        return (0.0, 0.0)
    return (float(d.get("x", 0.0)), float(d.get("y", 0.0)))


if __name__ == "__main__":
    # Inline assertions
    assert ratio_to_pixel(0.5, 0.5, 1920, 1080) == (960, 540)
    assert pixel_to_ratio(960, 540, 1920, 1080) == (0.5, 0.5)
    assert clamp(150, 0, 100) == 100
    assert clamp(50, 0, 100) == 50
    assert clamp(-10, 0, 100) == 0
    jx, jy = jitter_coords(500, 500, 3)
    assert abs(jx - 500) <= 3
    assert abs(jy - 500) <= 3
    assert parse_coord_dict({"x": 0.5, "y": 0.5}) == (0.5, 0.5)
    assert parse_coord_dict(None) == (0.0, 0.0)
    assert parse_coord_dict({}) == (0.0, 0.0)
    r = rand_range(0.0, 1.0)
    assert 0.0 <= r <= 1.0
    print("All utils OK")
