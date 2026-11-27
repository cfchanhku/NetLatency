"""Pure helpers for the latency chart's dynamic band and time labels.

Values outside the visible band are clamped to its edges, so out-of-range
samples remain visually pinned to the plot boundary. The scrolling X axis uses
a fixed 60-second time window rather than sample indices.
"""

from collections import deque
from math import ceil, floor
from typing import Generic, TypeVar


T = TypeVar("T")
WINDOW_S = 60.0
"""Duration, in seconds, represented by the scrolling chart."""


class RingBuffer(Generic[T]):
    """Keep the newest ``capacity`` items in insertion order."""

    def __init__(self, capacity: int) -> None:
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._items: deque[T] = deque(maxlen=capacity)

    def append(self, item: T) -> None:
        self._items.append(item)

    def items(self) -> list[T]:
        return list(self._items)

    def clear(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)


def y_bounds(
    average: float | None, span: float = 4.0
) -> tuple[float, float] | None:
    """Return the visible latency band around the average."""
    if average is None:
        return None
    lower = average - span
    if lower < 0:
        lower = 0.0
    return lower, average + span


def map_y(
    value: float,
    y_min: float,
    y_max: float,
    top: float,
    bottom: float,
) -> float:
    """Map a value to a clamped vertical canvas coordinate."""
    if y_max == y_min:
        return (top + bottom) / 2
    coordinate = bottom - (
        (value - y_min) * (bottom - top) / (y_max - y_min)
    )
    return min(bottom, max(top, coordinate))


def map_x(index: int, total: int, left: float, right: float) -> float:
    """Deprecated: index-spaced; use map_x_time."""
    if total <= 1:
        return right
    return left + index * (right - left) / (total - 1)


def time_window(
    now_ts: float, window_s: float = WINDOW_S
) -> tuple[float, float]:
    """Return the absolute start and end timestamps of a chart window."""
    return now_ts - window_s, now_ts


def map_x_time(
    ts: float,
    t_min: float,
    t_max: float,
    left: float,
    right: float,
) -> float | None:
    """Map an in-window timestamp to X without clamping outside values."""
    if t_max == t_min:
        return right
    if ts < t_min or ts > t_max:
        return None
    return left + (ts - t_min) * (right - left) / (t_max - t_min)


def select_window_samples(
    samples: list[tuple], t_min: float, t_max: float
) -> list[tuple]:
    """Select in-window samples and at most one neighbour on each side."""
    before = None
    after = None
    visible = []
    for sample in samples:
        ts = sample[2]
        if ts < t_min:
            before = sample
        elif ts > t_max:
            if after is None:
                after = sample
                break
        else:
            visible.append(sample)

    return (
        ([before] if before is not None else [])
        + visible
        + ([after] if after is not None else [])
    )


def clip_x(
    x: float | None, left: float, right: float
) -> float | None:
    """Pin an X coordinate to the plot boundaries, preserving missing values."""
    if x is None:
        return None
    return min(max(x, left), right)


def time_axis_ticks(
    t_min: float, t_max: float, step_s: float = 15.0
) -> list[float]:
    """Return window-anchored ticks and always append the exact window end.

    The step grid starts at ``t_min``. The final tick is ``t_max`` even when
    it is not on that grid, so a 60-second window with 15-second steps has
    five ticks, including both endpoints.
    """
    if step_s <= 0:
        raise ValueError("step_s must be positive")
    ticks = []
    tick_index = 0
    while True:
        tick = t_min + tick_index * step_s
        if tick > t_max:
            break
        ticks.append(tick)
        tick_index += 1
    if not ticks or ticks[-1] != t_max:
        ticks.append(t_max)
    return ticks


def format_tick_offset(ts: float, t_max: float) -> str:
    """Format an offset as whole seconds, rounding half away from zero."""
    offset = t_max - ts
    if offset == 0:
        return "0s"
    seconds = floor(abs(offset) + 0.5)
    sign = "-" if offset > 0 else "+"
    return f"{sign}{seconds}s"


def center_sample_index(total: int) -> int | None:
    """Return floor((total - 1) / 2), or None when there are no samples."""
    if total <= 0:
        return None
    return (total - 1) // 2


def label_stride(
    sample_count: int,
    plot_width_px: float,
    min_spacing_px: float = 26.0,
) -> int:
    """Label every point by default; widen the step only to prevent overlap."""
    if sample_count <= 1 or plot_width_px <= 0:
        return 1
    spacing = plot_width_px / (sample_count - 1)
    return max(1, ceil(min_spacing_px / spacing))


def format_age_label(seconds: float) -> str:
    """Format an age to tenths, rounding first and stripping a trailing .0."""
    age = round(abs(seconds), 1)
    if age == 0:
        return "0s"
    if age.is_integer():
        return f"-{int(age)}s"
    return f"-{age:.1f}s"


def x_axis_ticks(
    offsets_s: list[float],
    plot_width_px: float,
    max_ticks: int = 5,
) -> list[tuple[int, str]]:
    """Select evenly spaced, readable tick indices and format real-time ages.

    Narrow plots reduce the tick count using an approximate label width;
    clipping is still left to the renderer. Multi-sample input always keeps
    both endpoints, so ``max_ticks`` should be at least two.
    """
    total = len(offsets_s)
    if total == 0:
        return []
    if total == 1:
        return [(0, "0s")]
    if max_ticks < 2:
        raise ValueError("max_ticks must be at least 2 for multiple samples")

    tick_count = min(max_ticks, total)
    if plot_width_px > 0:
        widest_label_px = max(
            7 * len(
                "0s"
                if index == total - 1
                else format_age_label(offsets_s[index])
            )
            * 0.6
            for index in range(total)
        )
        ticks_by_width = max(
            2, int(plot_width_px / widest_label_px) + 1
        )
        tick_count = min(tick_count, ticks_by_width)
    indices = sorted(
        {
            round(position * (total - 1) / (tick_count - 1))
            for position in range(tick_count)
        }
    )
    return [
        (
            index,
            "0s" if index == total - 1 else format_age_label(offsets_s[index]),
        )
        for index in indices
    ]
