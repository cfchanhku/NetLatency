from datetime import datetime, timedelta, timezone
import sys
import threading
from types import ModuleType

import pytest

import autoclick


HKO_TIMEZONE = timezone(timedelta(hours=8))


def patch_pynput(monkeypatch, clicked_event=None, action_log=None):
    calls = []

    class FakeController:
        def __init__(self):
            self._position = None

        @property
        def position(self):
            return self._position

        @position.setter
        def position(self, value):
            self._position = value
            if action_log is not None:
                action_log.append(("move", value))

        def click(self, button, count):
            calls.append((self.position, button, count))
            if action_log is not None:
                action_log.append(("click", button, count))
            if clicked_event is not None:
                clicked_event.set()

    class FakeButton:
        left = object()

    mouse = ModuleType("pynput.mouse")
    mouse.Controller = FakeController
    mouse.Button = FakeButton
    pynput = ModuleType("pynput")
    pynput.mouse = mouse
    monkeypatch.setitem(sys.modules, "pynput", pynput)
    monkeypatch.setitem(sys.modules, "pynput.mouse", mouse)
    return calls, FakeButton.left


def test_move_and_click_waits_after_moving_pointer(monkeypatch):
    actions = []
    calls, left_button = patch_pynput(monkeypatch, action_log=actions)
    monkeypatch.setattr(
        autoclick.time,
        "sleep",
        lambda delay: actions.append(("sleep", delay)),
    )

    autoclick.move_and_click(50, 60)

    assert actions == [
        ("move", (50, 60)),
        ("sleep", 0.02),
        ("click", left_button, 1),
    ]
    assert calls == [((50, 60), left_button, 1)]


def test_move_and_click_restores_mouse_control_on_darwin(monkeypatch):
    associated = []
    fake_quartz = ModuleType("Quartz")
    fake_quartz.CGAssociateMouseAndMouseCursorPosition = (
        lambda state: associated.append(state)
    )
    monkeypatch.setitem(sys.modules, "Quartz", fake_quartz)
    monkeypatch.setattr(autoclick.sys, "platform", "darwin")
    monkeypatch.setattr(autoclick.time, "sleep", lambda _delay: None)
    patch_pynput(monkeypatch)

    autoclick.move_and_click(10, 20)

    assert associated == [True]


def test_rectangle_area_normalizes_coordinates_and_finds_center():
    area = autoclick.RectangleArea(12, 20, 2, 4)

    assert (area.x1, area.y1, area.x2, area.y2) == (2, 4, 12, 20)
    assert area.center() == (7, 12)
    assert area.is_valid()


def test_rectangle_area_rejects_zero_width_or_height():
    assert not autoclick.RectangleArea(2, 4, 2, 10).is_valid()
    assert not autoclick.RectangleArea(2, 4, 10, 4).is_valid()


def test_parse_preset_time_preserves_timezone_and_milliseconds():
    reference = datetime(
        2025, 1, 2, 12, 30, 0, 123000, tzinfo=HKO_TIMEZONE
    )

    result = autoclick.parse_preset_time("12:30:01.456", reference)

    assert result == reference.replace(second=1, microsecond=456000)
    assert result.tzinfo is reference.tzinfo


@pytest.mark.parametrize(
    "value",
    (
        "",
        "0",
        "2",
        "23:",
        "23:5",
        "23:59:",
        "23:59:5",
        "23:59:59.",
        "23:59:59.9",
        "23:59:59.999",
    ),
)
def test_preset_time_prefix_accepts_only_viable_partial_values(value):
    assert autoclick.is_valid_preset_time_prefix(value)


@pytest.mark.parametrize(
    "value",
    (
        "24",
        "12x",
        "12:6",
        "12:60",
        "12:34:6",
        "12:34:60",
        "12.34",
        "12:34:56:789",
        "12:34:56.1000",
        "１２:34:56.789",
    ),
)
def test_preset_time_prefix_rejects_impossible_values(value):
    assert not autoclick.is_valid_preset_time_prefix(value)


@pytest.mark.parametrize(
    ("value", "expected"),
    (
        ("12:30:01.250", True),
        ("12:60:01.250", False),
        ("12:30:01.25", False),
    ),
)
def test_preset_time_format_requires_complete_in_range_value(
    value, expected
):
    assert autoclick.is_valid_preset_time_format(value) is expected


@pytest.mark.parametrize(
    "raw",
    ("1:02:03.004", "12:02:03", "12:02:03.4", "24:00:00.000", "12:60:00.000"),
)
def test_parse_preset_time_rejects_invalid_format_or_time(raw):
    reference = datetime(2025, 1, 2, 11, 0, tzinfo=HKO_TIMEZONE)

    with pytest.raises(ValueError):
        autoclick.parse_preset_time(raw, reference)


def test_parse_preset_time_rejects_now_or_past():
    reference = datetime(2025, 1, 2, 12, 30, 1, 456000, tzinfo=HKO_TIMEZONE)

    with pytest.raises(ValueError, match="future"):
        autoclick.parse_preset_time("12:30:01.456", reference)


def test_scheduled_clicker_polls_hko_time_and_clicks_area_center(monkeypatch):
    target = datetime(2025, 1, 2, 12, 30, 1, tzinfo=HKO_TIMEZONE)
    observed_times = iter((target - timedelta(milliseconds=60), target))
    clock_offsets = []
    clicked = threading.Event()
    triggered = threading.Event()
    clicks, left_button = patch_pynput(monkeypatch, clicked)

    def fake_hko_now(offset):
        clock_offsets.append(offset)
        return next(observed_times)

    monkeypatch.setattr(autoclick.monitor, "hko_now", fake_hko_now)
    clicker = autoclick.ScheduledClicker(
        offset=2.5,
        poll_interval=0.001,
        on_triggered=triggered.set,
    )
    clicker.arm(target, autoclick.RectangleArea(10, 20, 30, 40))

    assert clicked.wait(1)
    clicker._thread.join(1)

    assert clicks == [((20, 30), left_button, 1)]
    assert clock_offsets == [2.5, 2.5]
    assert triggered.is_set()


def test_scheduled_clicker_cancel_stops_pending_click(monkeypatch):
    target = datetime.now(HKO_TIMEZONE) + timedelta(hours=1)
    sampled = threading.Event()
    triggered = threading.Event()
    clicks, _left_button = patch_pynput(monkeypatch)

    def fake_hko_now(_offset):
        sampled.set()
        return datetime.now(HKO_TIMEZONE)

    monkeypatch.setattr(autoclick.monitor, "hko_now", fake_hko_now)
    clicker = autoclick.ScheduledClicker(on_triggered=triggered.set)
    clicker.arm(target, autoclick.RectangleArea(0, 0, 2, 2))
    assert sampled.wait(1)

    clicker.cancel()
    clicker._thread.join(1)

    assert clicks == []
    assert not clicker._thread.is_alive()
    assert not triggered.is_set()


def test_scheduled_clicker_surfaces_click_exceptions(monkeypatch):
    target = datetime(2025, 1, 2, 12, 30, 1, tzinfo=HKO_TIMEZONE)
    error = PermissionError("pointer access denied")
    errors = []
    triggered = threading.Event()
    monkeypatch.setattr(
        autoclick.monitor,
        "hko_now",
        lambda _offset: target,
    )

    def fail_click(_x, _y):
        raise error

    monkeypatch.setattr(autoclick, "move_and_click", fail_click)
    clicker = autoclick.ScheduledClicker(
        on_triggered=triggered.set,
        on_error=errors.append,
    )
    clicker.arm(target, autoclick.RectangleArea(0, 0, 2, 2))
    clicker._thread.join(1)

    assert errors == [error]
    assert not triggered.is_set()
    assert not clicker._thread.is_alive()


def test_scheduled_clicker_surfaces_hko_clock_errors(monkeypatch):
    target = datetime(2025, 1, 2, 12, 30, 1, tzinfo=HKO_TIMEZONE)
    error = OSError("clock unavailable")
    errors = []

    def fail_clock(_offset):
        raise error

    monkeypatch.setattr(
        autoclick.monitor,
        "hko_now",
        fail_clock,
    )
    clicker = autoclick.ScheduledClicker(on_error=errors.append)
    clicker.arm(target, autoclick.RectangleArea(0, 0, 2, 2))
    clicker._thread.join(1)

    assert errors == [error]
    assert not clicker._thread.is_alive()
