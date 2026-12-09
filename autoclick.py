"""Tk-free helpers for scheduling a mouse click against HKO time."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
import re
import sys
import threading
import time

import monitor


_PRESET_TIME_RE = re.compile(
    r"^([0-9]{2}):([0-9]{2}):([0-9]{2})\.([0-9]{3})$"
)


def _component_prefix_is_valid(value: str, maximum: int) -> bool:
    if not value:
        return True
    return any(
        f"{candidate:02d}".startswith(value)
        for candidate in range(maximum + 1)
    )


def is_valid_preset_time_prefix(value: str) -> bool:
    """Return whether value can still become a valid HH:MM:SS.mmm time."""
    if len(value) > 12:
        return False
    for index, character in enumerate(value):
        if index in (2, 5):
            if character != ":":
                return False
        elif index == 8:
            if character != ".":
                return False
        elif character < "0" or character > "9":
            return False

    hours = value[: min(2, len(value))]
    minutes = value[3 : min(5, len(value))] if len(value) > 3 else ""
    seconds = value[6 : min(8, len(value))] if len(value) > 6 else ""
    milliseconds = value[9:] if len(value) > 9 else ""
    return (
        _component_prefix_is_valid(hours, 23)
        and _component_prefix_is_valid(minutes, 59)
        and _component_prefix_is_valid(seconds, 59)
        and len(milliseconds) <= 3
    )


def is_valid_preset_time_format(value: str) -> bool:
    """Return whether value is a complete, in-range HH:MM:SS.mmm string."""
    return (
        _PRESET_TIME_RE.fullmatch(value) is not None
        and is_valid_preset_time_prefix(value)
    )


@dataclass(frozen=True)
class RectangleArea:
    x1: int
    y1: int
    x2: int
    y2: int

    def __post_init__(self) -> None:
        x1, x2 = sorted((self.x1, self.x2))
        y1, y2 = sorted((self.y1, self.y2))
        object.__setattr__(self, "x1", x1)
        object.__setattr__(self, "x2", x2)
        object.__setattr__(self, "y1", y1)
        object.__setattr__(self, "y2", y2)

    def center(self) -> tuple[int, int]:
        return (
            self.x1 + (self.x2 - self.x1) // 2,
            self.y1 + (self.y2 - self.y1) // 2,
        )

    def is_valid(self) -> bool:
        return self.x1 < self.x2 and self.y1 < self.y2


def parse_preset_time(raw: str, reference_dt: datetime) -> datetime:
    """Parse an HKO local clock time and require it to be in the future."""
    match = _PRESET_TIME_RE.fullmatch(raw)
    if match is None or not is_valid_preset_time_format(raw):
        raise ValueError("invalid preset time")

    hour, minute, second, millisecond = map(int, match.groups())
    try:
        target_dt = reference_dt.replace(
            hour=hour,
            minute=minute,
            second=second,
            microsecond=millisecond * 1000,
        )
    except ValueError:
        raise ValueError("invalid preset time") from None
    if target_dt <= reference_dt:
        raise ValueError("preset time must be in the future")
    return target_dt


def _restore_mouse_control() -> None:
    """Re-associate hardware pointer movement after synthetic click events."""
    if sys.platform != "darwin":
        return
    try:
        import Quartz
    except ImportError:
        return
    Quartz.CGAssociateMouseAndMouseCursorPosition(True)


def move_and_click(x: int, y: int) -> None:
    """Move the pointer and perform one left click."""
    from pynput.mouse import Button, Controller

    controller = Controller()
    try:
        controller.position = (x, y)
        time.sleep(0.02)
        controller.click(Button.left, 1)
    finally:
        _restore_mouse_control()


class ScheduledClicker:
    """Schedule a single click at the center of an area using HKO time."""

    def __init__(
        self,
        offset: float = 0.0,
        poll_interval: float = 0.001,
        coarse_window: float = 0.05,
        on_triggered: Callable[[], None] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        if poll_interval <= 0:
            raise ValueError("poll_interval must be positive")
        if coarse_window < 0:
            raise ValueError("coarse_window must not be negative")
        self._offset = offset
        self._poll_interval = poll_interval
        self._coarse_window = coarse_window
        self._on_triggered = on_triggered
        self._on_error = on_error
        self._lock = threading.Lock()
        self._generation = 0
        self._cancel_event = threading.Event()
        self._thread: threading.Thread | None = None

    def arm(self, target_dt: datetime, area: RectangleArea) -> None:
        """Arm a new schedule, replacing any schedule already in progress."""
        if not area.is_valid():
            raise ValueError("area must have positive width and height")

        with self._lock:
            self._cancel_event.set()
            self._generation += 1
            generation = self._generation
            cancel_event = threading.Event()
            self._cancel_event = cancel_event
            thread = threading.Thread(
                target=self._run,
                args=(generation, target_dt, area, cancel_event),
                name="ScheduledClicker",
                daemon=True,
            )
            self._thread = thread
            thread.start()

    def cancel(self) -> None:
        """Cancel the currently armed schedule, if any."""
        with self._lock:
            self._cancel_event.set()

    def _run(
        self,
        generation: int,
        target_dt: datetime,
        area: RectangleArea,
        cancel_event: threading.Event,
    ) -> None:
        try:
            now = monitor.hko_now(self._offset)
        except Exception as error:
            self._report_error(error)
            return
        coarse_delay = (target_dt - now).total_seconds() - self._coarse_window
        if coarse_delay > 0 and cancel_event.wait(coarse_delay):
            return

        while not cancel_event.is_set():
            try:
                now = monitor.hko_now(self._offset)
            except Exception as error:
                self._report_error(error)
                return
            if now >= target_dt:
                triggered = False
                click_error: Exception | None = None
                with self._lock:
                    if (
                        generation == self._generation
                        and not cancel_event.is_set()
                    ):
                        try:
                            move_and_click(*area.center())
                        except Exception as error:
                            click_error = error
                        cancel_event.set()
                        triggered = click_error is None
                if click_error is not None:
                    self._report_error(click_error)
                    return
                if triggered and self._on_triggered is not None:
                    self._on_triggered()
                return
            cancel_event.wait(self._poll_interval)

    def _report_error(self, error: Exception) -> None:
        if self._on_error is not None:
            self._on_error(error)
        else:
            raise error
