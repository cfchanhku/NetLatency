from datetime import datetime, timedelta, timezone
import queue
import threading
import time
from unittest.mock import Mock

import pytest

pytest.importorskip("_tkinter")
import app as app_module
import pathmetrics
from chart import RingBuffer
from report import MODE_MANUAL


@pytest.fixture(autouse=True)
def disable_background_network_discovery(monkeypatch):
    monkeypatch.setattr(
        app_module.lan_diag, "get_default_gateway", lambda: None
    )
    monkeypatch.setattr(
        app_module.lan_diag,
        "discover_router_info",
        lambda *_args, **_kwargs: {
            "manufacturer": None,
            "model": None,
            "friendly_name": None,
            "source": "none",
        },
    )


class FakeRoot:
    def __init__(self):
        self.jobs = {}
        self.cancelled = []
        self._next_job = 0
        self.after_calls = []
        self.destroyed = False

    def title(self, value):
        self.window_title = value

    def after(self, delay, callback):
        self._next_job += 1
        job_id = f"after#{self._next_job}"
        self.jobs[job_id] = callback
        self.after_calls.append((delay, callback))
        return job_id

    def after_cancel(self, job_id):
        self.cancelled.append(job_id)
        self.jobs.pop(job_id, None)

    def update(self):
        jobs = list(self.jobs.values())
        self.jobs.clear()
        for callback in jobs:
            callback()

    def destroy(self):
        self.destroyed = True


class FakeVar:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class FakeWidget:
    def configure(self, **kwargs):
        self.options = getattr(self, "options", {})
        self.options.update(kwargs)

    def cget(self, key):
        return getattr(self, "options", {}).get(key)

    def grid(self, **kwargs):
        self.grid_options = kwargs
        self.grid_removed = False

    def grid_remove(self):
        self.grid_removed = True


class FakeText(FakeWidget):
    def __init__(self, content=""):
        self.content = content
        self.options = {}

    def delete(self, _first, _last):
        self.content = ""

    def insert(self, index, value):
        if index == "1.0":
            self.content = value
        else:
            self.content += value

    def get(self, _first, _last):
        return self.content

    def yview_moveto(self, fraction):
        self.view_fraction = fraction

    def yview_scroll(self, units, _what):
        self.view_scroll = units

    def yview(self):
        return (0.0, 1.0)

    def see(self, index):
        self.seen = index


class FakeCursorIndicator:
    def __init__(self):
        self.active = False
        self.destroyed = False

    def start(self):
        self.active = True

    def stop(self):
        self.active = False

    def destroy(self):
        self.stop()
        self.destroyed = True


class FakeEntry(FakeWidget):
    def __init__(self, variable):
        self.variable = variable
        self.options = {"style": "HostIdle.TCombobox"}

    def winfo_class(self):
        return "TCombobox"

    def delete(self, _first, _last):
        self.variable.set("")

    def insert(self, _index, value):
        self.variable.set(value)

    def icursor(self, index):
        self.cursor = index


class FakeCanvas:
    def __init__(self):
        self.items = {
            f"pip{index}": {"fill": app_module.PIP_DEFAULT_COLOR}
            for index in range(6)
        }

    def itemconfig(self, tag, **options):
        self.items[tag].update(options)


class FakeThread:
    last_args = None
    instances = []

    def __init__(self, *args, **kwargs):
        self.started = False
        self.args = kwargs.get("args")
        self.target = kwargs.get("target")
        self.name = kwargs.get("name")
        self.daemon = kwargs.get("daemon")
        FakeThread.last_args = self.args
        FakeThread.instances.append(self)

    def start(self):
        self.started = True

    def is_alive(self):
        return False


def _make_app():
    app = app_module.LatencyApp.__new__(app_module.LatencyApp)
    app.root = FakeRoot()
    app._results = queue.Queue()
    app._running = threading.Event()
    app._stop_event = threading.Event()
    app._stop_event.set()
    app._worker_thread = None
    app._stopping = False
    app._closing = False
    app._poll_queue_job = None
    app._gateway_ip = None
    app._router_info = None
    app._gateway_rtt = None
    app._gateway_rtt_samples = []
    app._gateway_rtt_samples_lock = threading.Lock()
    app._gateway_discovery_thread = None
    app._gateway_discovery_pending = False
    app._gateway_discovery_job = None
    app._flash_job = None
    app._pips_job = None
    app._flash_on = True
    app._pip_step = 0
    app._traceroute_result = {
        "target": "",
        "status": "not_run",
        "hops": [],
    }
    app._traceroute_generation = 0
    app._traceroute_lock = threading.Lock()
    app._traceroute_thread = None
    app.mode_var = FakeVar(MODE_MANUAL)
    app._mode_buttons = {
        mode: FakeWidget()
        for mode in ("1min", "2min", MODE_MANUAL)
    }
    app._mode_label_keys = {
        mode: f"mode_{mode}"
        for mode in ("1min", "2min", MODE_MANUAL)
    }
    app._record_samples = []
    app._record_started = None
    app._recording_active = False
    app._record_mode = MODE_MANUAL
    app._record_host = ""
    app._record_interval = 2
    app._run_started_monotonic = None
    app._click_monotonic = time.perf_counter()
    app._path_generation = 0
    app._chart_resize_job = None
    app._path_metrics = {}
    app._reset_path_metrics()
    app._run_click_router_s = None
    app._run_dns_resolve_s = None
    app._run_dns_ip = None
    app._run_wan_delta_sum = 0.0
    app._run_wan_delta_count = 0
    app._run_router_site_wan_ms = None
    app._record_requested_duration = None
    app._auto_stop_job = None
    app._run_ntp_successes = 0
    app._run_ntp_failures = 0
    app._report_meta = None
    app._report_samples = []
    app._report_lan = None
    app._report_win = None
    app._empty_host_dialog = None
    app._hko_tick_job = None
    app._hko_offset = 100.0
    app._hko_sync_thread = None
    app._hko_clock_requested = False
    app._path_clock_readout_enabled = True
    app._pending_scheduled_arm = None
    app._ntp_consecutive_failures = 0
    app._last_ntp_success_monotonic = None
    app._last_ntp_success_display = None
    app._ntp_last_error = None
    app._time_value_var = FakeVar("pending")
    app._gateway_line_var = FakeVar("")
    app._gateway_rtt_line_var = FakeVar("")
    app._path_probe_title_var = FakeVar("")
    app._path_probe_average_var = FakeVar("")
    app._path_probe_average_unit_var = FakeVar("")
    app._path_clock_expression_var = FakeVar("")
    app._path_clock_result_var = FakeVar("")
    app._scheduled_time_var = FakeVar("")
    app._scheduled_time_feedback_key = "scheduled_click_time_hint"
    app._scheduled_area = None
    app._scheduled_area_var = FakeVar("")
    app._scheduled_status_var = FakeVar("")
    app._scheduled_status_key = "scheduled_click_idle"
    app._scheduled_status_error = None
    app._scheduled_clicker = None
    app._scheduled_cursor_indicator = FakeCursorIndicator()
    app._scheduled_click_generation = 0
    app._area_picker = None
    app.scheduled_click_area_button = FakeWidget()
    app.scheduled_click_time_hint = FakeWidget()
    app.scheduled_click_time_entry = FakeWidget()
    app.scheduled_click_arm_button = FakeWidget()
    app.scheduled_click_test_button = FakeWidget()
    app.path_frame = FakeWidget()
    app.path_probe_title = FakeWidget()
    app.path_probe_text = FakeText(
        app_module.i18n.t("path_probe_empty")
    )
    app.path_average_card = FakeWidget()
    app.path_average_caption = FakeWidget()
    app.path_average_flow = FakeWidget()
    app.path_probe_average = FakeWidget()
    app.path_average_unit = FakeWidget()
    app._verdict_var = FakeVar("Assessment pending…")
    app.verdict_label = FakeWidget()
    app._assessment_rating = None
    app._assessment_weakness_count = 0
    app._status_var = FakeVar("")
    app._status_key = "status_ready"
    app._status_args = {}
    app._interval_var = FakeVar("2")
    app._host_var = FakeVar("example.com")
    app._shortcut_job = None
    app._host_entry = FakeEntry(app._host_var)
    app._host_highlight_frame = FakeWidget()
    app._host_highlight_frame.options = {
        "background": app_module.HOST_IDLE_COLOR
    }
    app._interval_spinbox = FakeWidget()
    app.start_button = FakeWidget()
    app._stats_generation = 0
    app._total = 0
    app._success_count = 0
    app._latest = None
    app._latency_sum = 0.0
    app._minimum = None
    app._maximum = None
    app._last_ntp_success_display = None
    app._last_ntp_success_monotonic = None
    app._metric_vars = {
        key: FakeVar("")
        for key in ("latest", "minimum", "maximum", "loss", "probes")
    }
    app.gateway_rtt_line_label = FakeWidget()
    app._pips_canvas = FakeCanvas()
    app.chart_buffer = RingBuffer(capacity=120)
    app._redraw_chart = lambda: None
    app._start_animations = Mock()
    return app


def _prepare_retranslation(app):
    app._help_win = None
    app._report_win = None
    app._stopping = False
    app._metric_label_keys = {}
    app.metric_labels = {}
    app.metrics_header_frame = FakeWidget()
    app.title_label = FakeWidget()
    app.subtitle_label = FakeWidget()
    app.host_label = FakeWidget()
    app.interval_label = FakeWidget()
    app.reset_button = FakeWidget()
    app.help_button = FakeWidget()
    app.lang_button = FakeWidget()
    app.metrics_frame = FakeWidget()
    app.scheduled_click_arm_button = FakeWidget()
    app.time_prefix_label = FakeWidget()
    app.lan_frame = FakeWidget()
    app.path_average_caption = FakeWidget()
    app.path_average_flow = FakeWidget()
    app.verdict_label = FakeWidget()
    app.start_button = FakeWidget()
    app._mode_buttons = {
        mode: FakeWidget()
        for mode in ("1min", "2min", MODE_MANUAL)
    }
    app._mode_label_keys = {
        mode: f"mode_{mode}"
        for mode in ("1min", "2min", MODE_MANUAL)
    }
    app._apply_ui_fonts = lambda: None


def test_request_path_panel_pending_filled_stop_and_reset(monkeypatch):
    original_language = app_module.i18n.get_language()
    app_module.i18n.set_language("en")
    app = _make_app()
    try:
        app._probe_path_history.append(
            {
                "index": 1,
                "value_ms": 1.0,
                "dns_ms": 0.0,
                "status": "ok",
                "monotonic": 1.0,
            }
        )
        app._probe_path_values.append(1.0)
        app._probe_path_count = 1
        app._path_average_1way_ms = 1.0
        monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
        app._start_monitoring()
        assert app._probe_path_history == []
        assert app._probe_path_values == []
        assert app._probe_path_count == 0
        assert app._path_average_1way_ms is None
        assert app._path_metrics["run_started"] is True
        assert app._path_metrics["click_to_server_status"] == "pending"
        app._click_monotonic = 100.0
        app._path_metrics["click_monotonic"] = 100.0
        app._refresh_path_panel()
        assert app._path_metrics["dns_received"] is False
        assert app._path_metrics["click_to_server_status"] == "pending"

        app._apply_result(
            {
                "type": "dns_result",
                "generation": app._path_generation,
                "elapsed_ms": 0.6,
                "ip": "203.0.113.8",
                "family": "ipv4",
                "monotonic": 50.0,
                "perf_counter": 100.0,
            }
        )
        assert app._path_metrics["dns_ms"] == pytest.approx(0.6)
        assert app._path_metrics["dns_ip"] == "203.0.113.8"
        assert app._path_metrics["click_to_server_status"] == "pending"

        app._apply_result(
            {
                "type": "router_probe",
                "generation": app._path_generation,
                "rtt_ms": 5.0,
                "site_rtt_ms": 25.0,
                "method": "tcp",
                "port": 443,
                "monotonic": 50.125,
                "perf_counter": 100.125,
                "site_monotonic": 50.1,
                "site_perf_counter": 100.1,
            }
        )
        assert app._path_metrics["click_to_router_ms"] == pytest.approx(125.0)
        assert app._path_metrics["wan_ms"] == pytest.approx(20.0)
        assert app._path_metrics["click_to_server_ms"] == pytest.approx(13.1)

        app._apply_result(
            {
                "type": "router_probe",
                "generation": app._path_generation,
                "rtt_ms": 10.0,
                "site_rtt_ms": 5.0,
                "method": "tcp",
                "port": 443,
                "monotonic": 50.5,
                "perf_counter": 100.5,
            }
        )
        assert app._path_metrics["wan_ms"] == 0.0
        assert app._path_metrics["click_to_server_ms"] == pytest.approx(3.1)

        app._apply_result(
            {
                "type": "router_probe",
                "generation": app._path_generation,
                "rtt_ms": None,
                "site_rtt_ms": 25.0,
                "method": None,
                "port": None,
                "monotonic": 50.75,
                "perf_counter": 100.75,
            }
        )
        app._apply_result(
            {
                "type": "gateway_rtt",
                "value": {"avg": 5.0},
                "monotonic": 50.8,
            }
        )
        assert app._path_metrics["wan_ms"] == pytest.approx(20.0)
        assert app._path_metrics["click_to_server_ms"] == pytest.approx(13.1)

        app._apply_result(
            {
                "type": "latency",
                "generation": app._stats_generation,
                "value": 25.0,
            }
        )
        assert len(app._probe_path_history) == 1

        app._running.set()
        app._stop()
        assert len(app._probe_path_history) == 1
        assert "1. Click ▶ DNS ▶ Router ▶ Web server - 13.1 ms" in (
            app.path_probe_text.content
        )

        app._reset_stats()
        assert app._probe_path_history == []
        assert app._path_probe_title_var.get() == app_module.i18n.t(
            "path_probe_title"
        ).format(count=0)
        assert app.path_probe_text.content == app_module.i18n.t(
            "path_probe_empty"
        )
        assert app._path_probe_average_var.get() == "—"
        assert app._path_probe_average_unit_var.get() == ""
        assert app._path_metrics["dns_ip"] is None
        assert app._path_metrics["wan_ms"] is None
    finally:
        app_module.i18n.set_language(original_language)


def test_click_to_server_waits_for_dns_and_never_uses_failed_host_rtt():
    app = _make_app()
    app._path_metrics["run_started"] = True
    app._apply_result(
        {
            "type": "router_probe",
            "generation": app._path_generation,
            "rtt_ms": 2.0,
            "site_rtt_ms": 30.0,
            "method": "tcp",
            "port": 443,
        }
    )
    assert app._path_metrics["click_to_server_status"] == "pending"

    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 8.0,
            "ip": None,
            "family": None,
            "error": "offline mock",
        }
    )

    assert app._path_metrics["click_to_server_status"] == "unavailable"


def test_click_to_server_fills_after_dns_and_latency():
    app = _make_app()
    app._path_metrics["run_started"] = True
    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 0.4,
            "ip": "203.0.113.8",
            "family": "ipv4",
        }
    )
    assert app._path_metrics["click_to_server_status"] == "pending"

    app._apply_result(
        {
            "type": "latency",
            "generation": app._stats_generation,
            "value": 20.0,
        }
    )

    assert app._path_metrics["click_to_server_ms"] == pytest.approx(10.4)
    assert app._probe_path_history[-1]["value_ms"] == pytest.approx(10.4)
    assert app._probe_path_history[-1]["dns_ms"] == pytest.approx(0.4)
    assert app._path_probe_average_var.get() == "10.4"
    assert app._path_probe_average_unit_var.get() == "ms"


def test_click_to_server_language_toggle_preserves_number(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._path_metrics["run_started"] = True
    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 0.4,
            "ip": "203.0.113.8",
            "family": "ipv4",
        }
    )
    app._apply_result(
        {
            "type": "latency",
            "generation": app._stats_generation,
            "value": 20.0,
        }
    )
    english_value = app.path_probe_text.content
    metrics_before_toggle = dict(app._path_metrics)

    app.root = FakeRoot()
    _prepare_retranslation(app)
    app._toggle_language()

    assert "10.4毫秒" in app.path_probe_text.content
    assert app.path_probe_text.content != english_value
    assert app._path_metrics == metrics_before_toggle
    assert app._path_probe_average_var.get() == "10.4"
    assert app._path_probe_average_unit_var.get() == "毫秒"


def test_probe_history_snapshots_dns_and_excludes_failed_probes(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._path_metrics["run_started"] = True

    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 0.4,
            "ip": "203.0.113.8",
            "family": "ipv4",
        }
    )
    app._apply_result(
        {
            "type": "latency",
            "generation": app._stats_generation,
            "value": 20.0,
        }
    )
    app._apply_result(
        {
            "type": "latency",
            "generation": app._stats_generation,
            "value": None,
        }
    )

    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 2.0,
            "ip": "203.0.113.9",
            "family": "ipv4",
        }
    )
    app._apply_result(
        {
            "type": "latency",
            "generation": app._stats_generation,
            "value": 30.0,
        }
    )

    assert app._total == app._probe_path_count == 3
    assert [probe["index"] for probe in app._probe_path_history] == [1, 2, 3]
    assert [
        probe["value_ms"]
        for probe in app._probe_path_history
    ] == [10.4, None, 17.0]
    assert [probe["dns_ms"] for probe in app._probe_path_history] == [
        0.4,
        0.4,
        2.0,
    ]
    assert [probe["status"] for probe in app._probe_path_history] == [
        "ok",
        "unavailable",
        "ok",
    ]
    assert app._probe_path_history[1]["failed"] is True
    assert all(
        isinstance(probe["monotonic"], float)
        for probe in app._probe_path_history
    )
    assert app._probe_path_values == [10.4, 17.0]
    assert app._path_average_1way_ms == 13.7
    assert "1. Click ▶ DNS ▶ Router ▶ Web server - 10.4 ms" in (
        app.path_probe_text.content
    )
    assert "2. Click ▶ DNS ▶ Router ▶ Web server - failed" in (
        app.path_probe_text.content
    )
    assert "3. Click ▶ DNS ▶ Router ▶ Web server - 17.0 ms" in (
        app.path_probe_text.content
    )
    assert app.path_probe_text.seen == "end"
    assert len(app.path_probe_text.content.splitlines()) == 3
    assert "current no. of probes is 3" in app._path_probe_title_var.get()
    assert app._path_probe_average_var.get() == "13.7"
    assert app._path_probe_average_unit_var.get() == "ms"

    history_before_toggle = list(app._probe_path_history)
    app_module.i18n.set_language("zh_HK")
    app._refresh_path_panel(recompute=False, rebuild_history=True)
    assert "失敗" in app.path_probe_text.content
    assert "10.4毫秒" in app.path_probe_text.content
    assert app._path_probe_average_var.get() == "13.7"
    assert app._path_probe_average_unit_var.get() == "毫秒"
    assert len(app.path_probe_text.content.splitlines()) == 3
    assert app._probe_path_history == history_before_toggle

    app._running.set()
    app._stop()
    assert app.path_probe_text.content
    assert len(app.path_probe_text.content.splitlines()) == 3
    app._refresh_path_panel()
    assert app._probe_path_count == 3
    app._reset_stats()
    assert app._probe_path_history == []
    assert app._probe_path_values == []
    assert app._probe_path_count == 0
    assert app._path_average_1way_ms is None
    assert app.path_probe_text.content == app_module.i18n.t(
        "path_probe_empty"
    )
    assert app._path_probe_title_var.get() == app_module.i18n.t(
        "path_probe_title"
    ).format(count=0)
    assert app._path_probe_average_var.get() == "—"
    assert app._path_probe_average_unit_var.get() == ""


def test_probe_history_ignores_rejected_generation_and_caps_old_entries(
    monkeypatch,
):
    app = _make_app()
    app._path_metrics["run_started"] = True
    app._apply_result(
        {
            "type": "latency",
            "generation": app._stats_generation + 1,
            "value": 20.0,
        }
    )
    assert app._probe_path_history == []
    assert app._probe_path_count == 0

    monkeypatch.setattr(app_module, "MAX_PROBE_HISTORY", 3)
    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 1.0,
            "ip": "203.0.113.8",
            "family": "ipv4",
        }
    )
    for probe_number in range(1, 6):
        app._apply_result(
            {
                "type": "latency",
                "generation": app._stats_generation,
                "value": float(probe_number * 2),
            }
        )

    assert [probe["index"] for probe in app._probe_path_history] == [3, 4, 5]
    assert [probe["value_ms"] for probe in app._probe_path_history] == [
        4.0,
        5.0,
        6.0,
    ]
    assert app._probe_path_count == 5
    assert app._probe_path_values == [2.0, 3.0, 4.0, 5.0, 6.0]
    assert app._path_average_1way_ms == 4.0
    assert app._path_probe_title_var.get().endswith("5)")
    assert app.path_probe_text.content.startswith(
        "3. Click ▶ DNS ▶ Router ▶ Web server - 4.0 ms"
    )


def test_probe_history_does_not_append_on_refresh_or_rejected_result():
    app = _make_app()
    app._path_metrics["run_started"] = True
    app._apply_result(
        {
            "type": "dns_result",
            "generation": app._path_generation,
            "elapsed_ms": 0.5,
            "ip": "203.0.113.8",
            "family": "ipv4",
        }
    )
    result = {
        "type": "latency",
        "generation": app._stats_generation,
        "value": 10.0,
    }
    app._apply_result(result)
    app._refresh_path_panel()
    app._refresh_path_panel(recompute=False)
    assert app._probe_path_count == 1
    assert len(app._probe_path_history) == 1


def test_closing_cancels_the_queue_poll_callback():
    app = _make_app()
    jobs = (
        app.root.after(200, app._poll_queue),
        app.root.after(100, app._start_gateway_discovery),
    )
    app._poll_queue_job, app._gateway_discovery_job = jobs

    app._on_close()

    assert app._closing is True
    assert app._poll_queue_job is None
    assert app._gateway_discovery_job is None
    assert all(job in app.root.cancelled for job in jobs)
    assert app.root.jobs == {}
    assert app.root.destroyed is True


def test_closing_cancels_scheduled_clicker():
    app = _make_app()
    clicker = Mock()
    app._scheduled_clicker = clicker
    indicator = app._scheduled_cursor_indicator

    app._on_close()

    clicker.cancel.assert_called_once_with()
    assert indicator.destroyed


def test_main_section_labels_are_localized_in_both_languages(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    assert app_module.i18n.t("part_i_title") == (
        "Part I - Network Latency Test"
    )
    assert app_module.i18n.t("scheduled_click_title") == (
        "Part II - Schedule to click"
    )
    assert app_module.i18n.t("scheduled_click_arm") == "Schedule start"

    app_module.i18n.set_language("zh_HK")
    assert app_module.i18n.t("part_i_title") == (
        "第一部分 - 網絡延遲測試"
    )
    assert app_module.i18n.t("scheduled_click_title") == (
        "第二部分 - 排程點擊"
    )
    assert app_module.i18n.t("scheduled_click_arm") == "排程開始"


def test_scheduled_click_uses_hko_offset_and_updates_trigger_status(
    monkeypatch,
):
    app = _make_app()
    app._scheduled_area = app_module.RectangleArea(1, 2, 11, 12)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    app._scheduled_status_var = FakeVar("")
    app._scheduled_status_key = "scheduled_click_idle"
    app._scheduled_click_generation = 0
    app._hko_offset = 15.0
    reference = datetime(
        2026,
        12,
        7,
        12,
        0,
        tzinfo=timezone(timedelta(hours=8)),
    )
    monkeypatch.setattr(
        app_module.monitor,
        "hko_now",
        lambda offset: reference if offset == 15.0 else pytest.fail(),
    )
    created = []

    class FakeClicker:
        def __init__(self, offset, on_triggered, on_error):
            self.offset = offset
            self.on_triggered = on_triggered
            self.on_error = on_error
            created.append(self)

        def arm(self, target_dt, area):
            self.target_dt = target_dt
            self.area = area

        def cancel(self):
            pass

    monkeypatch.setattr(app_module, "ScheduledClicker", FakeClicker)

    app._arm_scheduled_click()

    clicker = created[0]
    assert app._scheduled_cursor_indicator.active
    assert clicker.offset == 15.0
    assert clicker.target_dt == reference.replace(
        second=1, microsecond=250000
    )
    assert clicker.area == app._scheduled_area
    assert app._scheduled_status_key == "scheduled_click_armed"

    clicker.on_error(PermissionError("pointer access denied"))
    app._apply_result(app._results.get_nowait())
    assert app._scheduled_status_key == "scheduled_click_error"
    assert not app._scheduled_cursor_indicator.active
    assert app._scheduled_status_var.get() == (
        "Click failed: pointer access denied"
    )
    assert app.scheduled_click_arm_button.options["text"] == "Stop"

    clicker.on_triggered()
    app._apply_result(app._results.get_nowait())

    assert app._scheduled_status_key == "scheduled_click_triggered"
    assert app._scheduled_clicker is None


def test_scheduled_cursor_indicator_stops_after_click_completes(monkeypatch):
    app = _make_app()
    app._scheduled_area = app_module.RectangleArea(1, 2, 11, 12)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    app._hko_offset = 15.0
    app._hko_tick_job = "already-ticking"
    reference = datetime(
        2026,
        12,
        7,
        12,
        0,
        tzinfo=timezone(timedelta(hours=8)),
    )
    monkeypatch.setattr(
        app_module.monitor,
        "hko_now",
        lambda _offset: reference,
    )

    class FakeClicker:
        def __init__(self, _offset, on_triggered, on_error):
            self.on_triggered = on_triggered
            self.on_error = on_error

        def arm(self, _target_dt, _area):
            pass

        def cancel(self):
            pass

    monkeypatch.setattr(app_module, "ScheduledClicker", FakeClicker)
    app._arm_scheduled_click()
    assert app._scheduled_cursor_indicator.active

    app._scheduled_clicker.on_triggered()
    app._apply_result(app._results.get_nowait())

    assert not app._scheduled_cursor_indicator.active


def test_schedule_start_stop_toggle_cancels_pending_sync_and_freezes_clock(
    monkeypatch,
):
    app = _make_app()
    app._hko_offset = None
    app._scheduled_area = app_module.RectangleArea(10, 20, 30, 40)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    app._time_value_var.set("2026-12-07 12:00:00.000")
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)

    app._toggle_scheduled_click()

    assert app._hko_clock_requested is True
    assert app._scheduled_cursor_indicator.active
    assert app._pending_scheduled_arm is not None
    assert app.scheduled_click_arm_button.options["text"] == "Stop"
    assert app.scheduled_click_time_entry.options["state"] == "disabled"
    assert app._scheduled_status_key == "scheduled_click_syncing"
    tick_job = app._hko_tick_job
    assert tick_job is not None
    displayed_time = app._time_value_var.get()

    app._toggle_scheduled_click()

    assert app._hko_clock_requested is False
    assert not app._scheduled_cursor_indicator.active
    assert app._pending_scheduled_arm is None
    assert app._scheduled_clicker is None
    assert app._hko_tick_job is None
    assert tick_job in app.root.cancelled
    assert app._time_value_var.get() == displayed_time
    app._apply_result(
        {
            "type": "hko_sync",
            "offset": 15.0,
            "tx": 1796616000.0,
            "error": None,
        }
    )
    assert app._time_value_var.get() == displayed_time
    assert app.scheduled_click_arm_button.options["text"] == (
        "Schedule start"
    )
    assert app.scheduled_click_time_entry.options["state"] == "normal"
    assert app._scheduled_status_key == "scheduled_click_idle"


def test_schedule_start_stop_keeps_part_i_clock_running(monkeypatch):
    app = _make_app()
    app._running.set()
    app._hko_clock_requested = True
    clicker = Mock()
    app._scheduled_clicker = clicker
    tick_job = app.root.after(100, app._tick_hko_clock)
    app._hko_tick_job = tick_job

    app._toggle_scheduled_click()

    clicker.cancel.assert_called_once_with()
    assert app._hko_clock_requested is False
    assert app._running.is_set()
    assert app._hko_tick_job == tick_job
    assert tick_job not in app.root.cancelled
    assert app.scheduled_click_arm_button.options["text"] == (
        "Schedule start"
    )


def test_schedule_start_toggle_retranslates_to_stop_and_back(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._scheduled_area = app_module.RectangleArea(1, 2, 9, 10)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    app._hko_offset = 15.0
    app._hko_clock_requested = False

    app._toggle_scheduled_click()

    assert app.scheduled_click_arm_button.options["text"] == "Stop"
    app_module.i18n.set_language("zh_HK")
    app._refresh_scheduled_arm_button()
    assert app.scheduled_click_arm_button.options["text"] == "停止"

    app._toggle_scheduled_click()
    assert app.scheduled_click_arm_button.options["text"] == "排程開始"


def test_schedule_start_clears_previous_part_i_utc_readout(monkeypatch):
    app = _make_app()
    app._running.set()
    app._hko_offset = None
    app._scheduled_area = app_module.RectangleArea(10, 20, 30, 40)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    app._path_average_1way_ms = 12.4
    app._refresh_path_clock_panel()
    assert app._path_clock_expression_var.get() != ""
    assert app._path_clock_result_var.get() != ""
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)

    app._toggle_scheduled_click()
    app._refresh_path_clock_panel()

    assert app._path_clock_readout_enabled is False
    assert app._path_clock_expression_var.get() == ""
    assert app._path_clock_result_var.get() == ""

    app._toggle_scheduled_click()
    app._refresh_path_clock_panel()
    assert app._path_clock_readout_enabled is True
    assert app._path_clock_expression_var.get() != ""
    assert app._path_clock_result_var.get() != ""


def test_scheduled_start_shows_hko_clock_in_millisecond_format():
    app = _make_app()
    app._hko_clock_requested = True
    app._hko_offset = 100.0
    app._time_value_var.set("2026-12-04 08:15:30.500")

    app._refresh_path_clock_panel()

    assert app._path_clock_result_var.get() == "08:15:30.500"
    assert app._path_clock_expression_var.get() == ""


def test_scheduled_time_validation_and_incomplete_feedback():
    app = _make_app()

    assert app._validate_scheduled_time_edit("12:30:01.250", "1")
    assert app._validate_scheduled_time_edit("12:3", "1")
    assert app._validate_scheduled_time_edit("12:30", "0")
    assert not app._validate_scheduled_time_edit("12:60", "1")
    assert not app._validate_scheduled_time_edit("12x", "1")

    app._scheduled_time_var.set("12:3")
    app._update_scheduled_time_feedback()
    assert (
        app._scheduled_time_feedback_key
        == "scheduled_click_time_incomplete"
    )
    assert app.scheduled_click_time_hint.options["text"] == (
        app_module.i18n.t("scheduled_click_time_incomplete")
    )

    app._scheduled_time_var.set("12:60")
    app._update_scheduled_time_feedback()
    assert app._scheduled_time_feedback_key == "scheduled_click_time_invalid"


def test_scheduled_click_cannot_arm_with_incomplete_preset_time():
    app = _make_app()
    app._scheduled_area = app_module.RectangleArea(10, 20, 30, 40)
    app._scheduled_time_var.set("12:30")

    app._toggle_scheduled_click()

    assert app._hko_clock_requested is False
    assert app._pending_scheduled_arm is None
    assert app._scheduled_clicker is None
    assert app._path_clock_readout_enabled is True
    assert app._scheduled_time_feedback_key == (
        "scheduled_click_time_incomplete"
    )


def test_scheduled_click_test_button_clicks_center_and_reports_errors(
    monkeypatch,
):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._scheduled_area = app_module.RectangleArea(10, 20, 30, 40)
    app._scheduled_clicker = None
    app._scheduled_status_var = FakeVar("")
    app._scheduled_status_key = "scheduled_click_idle"
    app.scheduled_click_test_button = FakeWidget()
    clicked = []
    monkeypatch.setattr(
        app_module,
        "move_and_click",
        lambda x, y: clicked.append((x, y)),
    )

    app._test_scheduled_click()

    assert clicked == [(20, 30)]
    assert app._scheduled_status_key == "scheduled_click_tested"
    assert app._scheduled_status_var.get() == "Test click sent"

    def fail_click(_x, _y):
        raise PermissionError("pointer access denied")

    monkeypatch.setattr(app_module, "move_and_click", fail_click)
    app._test_scheduled_click()

    assert app._scheduled_status_key == "scheduled_click_error"
    assert app._scheduled_status_var.get() == (
        "Click failed: pointer access denied"
    )


def test_area_picker_button_shows_cancel_and_clears_area_on_cancel(
    monkeypatch,
):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._scheduled_area = app_module.RectangleArea(1, 2, 9, 10)

    class FakePicker:
        def __init__(self, _master, _on_selected, on_cancel):
            self.on_cancel = on_cancel
            self.cancelled = False

        def winfo_exists(self):
            return True

        def cancel(self):
            self.cancelled = True
            self.on_cancel()

    monkeypatch.setattr(app_module, "AreaPicker", FakePicker)

    app._select_scheduled_area()

    picker = app._area_picker
    assert app._scheduled_area is None
    assert app.scheduled_click_area_button.options["text"] == (
        "Cancel"
    )
    assert app._scheduled_area_var.get() == "No area selected"

    app._select_scheduled_area()

    assert picker.cancelled is True
    assert app._scheduled_area is None
    assert app._area_picker is None
    assert app._scheduled_area_var.get() == "No area selected"
    assert app.scheduled_click_area_button.options["text"] == (
        app_module.i18n.TRANSLATIONS["en"]["scheduled_click_select_area"]
    )


def test_confirmed_area_returns_button_to_select_area(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()

    app._on_scheduled_area_selected((10, 20, 30, 40))

    assert app._scheduled_area_var.get() == "(10, 20) - (30, 40)"
    assert app.scheduled_click_area_button.options["text"] == "Select Area"


def test_schedule_start_syncs_hko_without_starting_latency_monitor(
    monkeypatch,
):
    fixed_time = datetime(
        2026,
        12,
        7,
        12,
        0,
        tzinfo=timezone(timedelta(hours=8)),
    )
    app = _make_app()
    app._hko_offset = None
    app._scheduled_area = app_module.RectangleArea(10, 20, 30, 40)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    app._scheduled_status_var = FakeVar("")
    monkeypatch.setattr(
        app_module.monitor,
        "hko_now",
        lambda offset: fixed_time if offset == 15.0 else pytest.fail(),
    )
    monkeypatch.setattr(
        app_module,
        "hko_now",
        lambda offset: fixed_time if offset == 15.0 else pytest.fail(),
    )
    monkeypatch.setattr(
        app_module.monitor,
        "sync_hko_offset_with_error",
        lambda: ((15.0, fixed_time.timestamp()), None),
    )
    threads = []

    class CapturedThread:
        def __init__(self, target, **_kwargs):
            self.target = target
            self.started = False
            self.finished = False
            threads.append(self)

        def start(self):
            self.started = True

        def is_alive(self):
            return self.started and not self.finished

        def run(self):
            self.target()
            self.finished = True

    class FakeClicker:
        def __init__(self, offset, on_triggered, on_error):
            self.offset = offset
            self.on_triggered = on_triggered
            self.on_error = on_error

        def arm(self, target_dt, area):
            self.target_dt = target_dt
            self.area = area

        def cancel(self):
            pass

    monkeypatch.setattr(app_module.threading, "Thread", CapturedThread)
    monkeypatch.setattr(app_module, "ScheduledClicker", FakeClicker)

    app._arm_scheduled_click()

    assert not app._running.is_set()
    assert app._hko_clock_requested is True
    assert app._scheduled_status_key == "scheduled_click_syncing"
    assert app.scheduled_click_arm_button.options["text"] == "Stop"
    assert threads[0].started is True

    threads[0].run()
    app._apply_result(app._results.get_nowait())

    assert app._hko_offset == 15.0
    assert app._time_value_var.get() == "2026-12-07 12:00:00.000"
    assert app._scheduled_clicker.offset == 15.0
    assert app._scheduled_clicker.target_dt == fixed_time.replace(
        second=1, microsecond=250000
    )
    assert app._scheduled_clicker.area == app._scheduled_area
    assert app._scheduled_status_key == "scheduled_click_armed"


def test_cancelling_pending_hko_sync_prevents_scheduled_click(monkeypatch):
    app = _make_app()
    app._hko_offset = None
    app._scheduled_area = app_module.RectangleArea(10, 20, 30, 40)
    app._scheduled_time_var = FakeVar("12:00:01.250")
    threads = []

    class CapturedThread:
        def __init__(self, target, **_kwargs):
            self.target = target
            self.started = False
            self.finished = False
            threads.append(self)

        def start(self):
            self.started = True

        def is_alive(self):
            return self.started and not self.finished

        def run(self):
            self.target()
            self.finished = True

    monkeypatch.setattr(app_module.threading, "Thread", CapturedThread)
    monkeypatch.setattr(
        app_module.monitor,
        "sync_hko_offset_with_error",
        lambda: (None, "network unavailable"),
    )
    app._arm_scheduled_click()
    app._cancel_scheduled_click()
    threads[0].run()
    app._apply_result(app._results.get_nowait())

    assert app._pending_scheduled_arm is None
    assert app._scheduled_clicker is None
    assert app._scheduled_status_key == "scheduled_click_idle"


def test_hko_tick_is_cancelled_on_stop_and_restarted_on_start(
    monkeypatch,
):
    fixed_time = datetime(2026, 11, 25, 7, 0, tzinfo=timezone.utc) + timedelta(
        hours=8
    )
    monkeypatch.setattr(app_module, "hko_now", lambda offset: fixed_time)
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    app = _make_app()

    app._start_monitoring()
    assert app._hko_tick_job is not None
    displayed_time = app._time_value_var.get()
    job_id = app._hko_tick_job

    app._stop_monitoring()
    assert app._hko_tick_job is None
    assert job_id in app.root.cancelled
    app.root.update()
    app.root.update()
    assert app._time_value_var.get() == displayed_time

    app._start_monitoring()
    assert app._hko_tick_job is not None


def test_auto_stop_delegates_to_stop_with_auto_flag():
    try:
        root = app_module.tk.Tk()
    except app_module.tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        root.withdraw()
        app = app_module.LatencyApp.__new__(app_module.LatencyApp)
        app.root = root
        app._auto_stop_job = "after#1"
        app._stop = Mock()

        app._auto_stop()

        assert app._auto_stop_job is None
        app._stop.assert_called_once_with(auto=True)
    finally:
        root.destroy()


def test_start_resolves_alias_without_changing_displayed_input(monkeypatch):
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    app = _make_app()
    app._host_var.set("SmartPlay")
    app._interval_var.set("5")

    app._start_monitoring()

    monitor_thread = next(
        thread
        for thread in reversed(FakeThread.instances)
        if thread.name == "latency-monitor"
    )
    assert monitor_thread.args[0] == "smartplay.lcsd.gov.hk"
    assert monitor_thread.args[1] == 5
    assert app._record_host == "smartplay.lcsd.gov.hk"
    assert app._host_var.get() == "SmartPlay"
    assert app._status_var.get() == "Monitoring SmartPlay:443"
    assert not app._recording_active
    assert app._auto_stop_job is None


def test_start_resolves_numeric_host_shortcut(monkeypatch):
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    app = _make_app()
    app._host_var.set("1")
    app._on_host_key_release()
    pending_job = app._shortcut_job

    app._start_monitoring()

    monitor_thread = next(
        thread
        for thread in reversed(FakeThread.instances)
        if thread.name == "latency-monitor"
    )
    assert monitor_thread.args[0] == "smartplay.lcsd.gov.hk"
    assert app._host_var.get() == "SmartPlay"
    assert app._empty_host_dialog is None
    assert pending_job in app.root.cancelled


def test_start_rejects_empty_host():
    app = _make_app()
    app._host_var.set("")
    app._show_empty_host_dialog = Mock()

    app._start_monitoring()

    assert app._worker_thread is None
    assert not app._running.is_set()
    assert app._status_var.get() == app_module.i18n.t("invalid_host")
    app._show_empty_host_dialog.assert_called_once_with()


def test_empty_host_dialog_is_modal_singleton_and_returns_focus():
    original_language = app_module.i18n.get_language()
    app_module.i18n.set_language("en")
    closed = False
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        app_module.i18n.set_language(original_language)
        pytest.skip(f"Tk display unavailable: {exc}")

    def descendants(widget):
        for child in widget.winfo_children():
            yield child
            yield from descendants(child)

    try:
        app.root.update()
        app.root.focus_force()
        app.root.update()
        app._host_var.set("")
        app._host_entry.focus_set()
        app.root.update()
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )

        app._start_monitoring()
        app.root.update()
        dialog = app._empty_host_dialog
        assert dialog is not None
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )
        assert dialog.title() == app_module.i18n.t("empty_host_title")
        assert dialog.grab_current() is dialog

        dialog_widgets = list(descendants(dialog))
        labels = [
            widget.cget("text")
            for widget in dialog_widgets
            if isinstance(widget, app_module.ttk.Label)
        ]
        buttons = [
            widget.cget("text")
            for widget in dialog_widgets
            if isinstance(widget, app_module.ttk.Button)
        ]
        assert app_module.i18n.t("empty_host_body") in labels
        assert buttons == [app_module.i18n.t("ok")]

        app._start_monitoring()
        app.root.update()
        assert app._empty_host_dialog is dialog
        assert sum(
            isinstance(widget, app_module.tk.Toplevel)
            for widget in app.root.winfo_children()
        ) == 1

        dialog.event_generate("<Return>")
        app.root.update()
        assert app._empty_host_dialog is None
        assert app.root.focus_get() is app._host_entry
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )

        app._start_monitoring()
        app.root.update()
        reopened_dialog = app._empty_host_dialog
        assert reopened_dialog is not None
        assert reopened_dialog is not dialog
        reopened_dialog.event_generate("<Escape>")
        app.root.update()
        assert app._empty_host_dialog is None
        assert app.root.focus_get() is app._host_entry

        app._start_monitoring()
        app.root.update()
        assert app._empty_host_dialog is not None
        app._on_close()
        closed = True
        assert app._empty_host_dialog is None
    finally:
        if not closed:
            app._on_close()
        app_module.i18n.set_language(original_language)


def test_report_meta_uses_unknown_when_resolved_host_is_empty():
    app = _make_app()
    app._record_host = ""

    meta = app._build_report_meta()

    assert meta["host"] == app_module.i18n.t("lan_unknown")


def test_report_meta_captures_request_path_and_timestamp_basis():
    app = _make_app()
    app._hko_offset = 100.0
    app._time_value_var.set("2026-11-30 19:15:00.000")
    app._path_metrics.update(
        click_to_router_ms=12.5,
        click_to_server_ms=10.4,
        click_to_server_dns_ms=0.4,
        click_to_server_path_ms=10.0,
        latest_site_rtt_ms=20.0,
        dns_ms=0.5,
        dns_ip="203.0.113.8",
        dns_family="ipv4",
        dns_received=True,
        wan_ms=8.0,
        wan_clamped=False,
        wan_estimated=False,
        wan_source="tcp",
        router_probe_method="tcp",
        router_probe_port=443,
    )
    app._probe_path_count = 4
    app._path_average_1way_ms = 8.75

    meta = app._build_report_meta()
    path = meta["request_path"]

    assert path["click_to_router_ms"] == 12.5
    assert path["click_to_server_ms"] == 10.4
    assert path["click_to_server_dns_ms"] == 0.4
    assert path["click_to_server_path_ms"] == 10.0
    assert path["site_rtt_ms"] == 20.0
    assert path["dns_ms"] == 0.5
    assert path["dns_ip"] == "203.0.113.8"
    assert path["dns_family"] == "ipv4"
    assert path["dns_cache_hit"] is True
    assert path["wan_ms"] == 8.0
    assert path["router_probe_port"] == 443
    assert path["timestamp_source"] == "hko"
    assert path["timestamp"] == "2026-11-30 19:15:00.000"
    assert path["probe_count"] == 4
    assert path["average_1way_ms"] == 8.75
    assert "history" not in path

    app._hko_offset = None
    app._time_value_var.set(app_module.i18n.t("hko_sync_pending"))
    local_meta = app._build_report_meta()
    assert local_meta["request_path"]["timestamp_source"] == "local"
    assert (
        local_meta["request_path"]["timestamp"]
        == local_meta["generated_at"]
    )


@pytest.mark.parametrize("host", ("example.com", "10.0.0.1"))
def test_start_accepts_a_custom_host(monkeypatch, host):
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    app = _make_app()
    app._host_var.set(host)

    app._start_monitoring()

    monitor_thread = next(
        thread
        for thread in reversed(FakeThread.instances)
        if thread.name == "latency-monitor"
    )
    assert monitor_thread.args[0] == host


def test_maybe_expand_shortcut_only_rewrites_exact_one():
    app = _make_app()
    app._host_var.set(" 1 ")

    app._maybe_expand_shortcut()

    assert app._host_var.get() == "SmartPlay"
    assert app._host_entry.cursor == "end"

    for value in ("10", "10.0.0.1", "1.1.1.1", "11", "", "example.com"):
        app._host_var.set(value)
        app._maybe_expand_shortcut()
        assert app._host_var.get() == value


def test_host_shortcut_debounce_and_immediate_focus_out():
    app = _make_app()
    app._host_var.set("1")

    app._on_host_key_release()

    first_job = app._shortcut_job
    assert app.root.after_calls[-1][0] == 400

    app._host_var.set("10.0.0.1")
    app._on_host_key_release()

    assert first_job in app.root.cancelled
    app.root.update()
    assert app._host_var.get() == "10.0.0.1"

    app._host_var.set("1")
    app._on_host_key_release()
    app.root.update()
    assert app._host_var.get() == "SmartPlay"
    assert app._host_entry.cursor == "end"

    app._host_var.set("1")
    app._on_host_key_release()
    pending_job = app._shortcut_job
    app._on_host_focus_out()

    assert pending_job in app.root.cancelled
    assert app._host_var.get() == "SmartPlay"
    assert app._host_entry.cursor == "end"


def test_host_enter_expands_shortcut_immediately():
    app = _make_app()
    app._host_var.set("1")
    app._on_host_key_release()
    pending_job = app._shortcut_job

    app._on_host_enter()

    assert pending_job in app.root.cancelled
    assert app._host_var.get() == "SmartPlay"


def test_stopped_controls_keep_host_editable_and_focusable():
    app = _make_app()

    app._set_stopped_controls()

    assert app._host_entry.options["state"] == "normal"
    assert app._host_entry.options["takefocus"] is True


def test_host_entry_single_click_sets_focus_and_accepts_typing():
    original_language = app_module.i18n.get_language()
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        app.root.update()
        app.root.focus_force()
        app.root.update()
        assert app._host_var.get() == ""
        app._host_entry.event_generate("<Button-1>", x=8, y=8)
        app.root.update()

        assert app.root.focus_get() is app._host_entry
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )
        assert app._host_var.get() == ""

        app._host_entry.event_generate("<KeyPress>", keysym="x")
        app._host_entry.event_generate("<KeyRelease>", keysym="x")
        app.root.update()
        assert app._host_var.get() == "x"

        app._host_var.set("1")
        app._maybe_expand_shortcut()
        assert app._host_var.get() == "SmartPlay"
        assert app._host_entry.index("insert") == len("SmartPlay")
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )

        app._host_entry.delete(0, "end")
        for character in "10.0.0.1":
            keysym = "period" if character == "." else character
            app._host_entry.event_generate("<KeyPress>", keysym=keysym)
            app._host_entry.event_generate("<KeyRelease>", keysym=keysym)
            app.root.update()

        assert app._host_var.get() == "10.0.0.1"
        assert app._shortcut_job is not None
        app._cancel_shortcut_job()
        app._maybe_expand_shortcut()
        assert app._host_var.get() == "10.0.0.1"

        displayed_time = app._time_value_var.get()
        app.lang_button.focus_set()
        app.root.update()
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )
        app._toggle_language()
        assert app.time_prefix_label.cget("text") == (
            "原子鐘（香港天文台）："
        )
        assert app._host_var.get() == "10.0.0.1"
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )
        assert app._time_value_var.get() == displayed_time

        app._on_host_key_release()
        pending_job = app._shortcut_job
        app._on_close()
        assert pending_job is not None
        assert app._shortcut_job is None
    finally:
        try:
            app.root.destroy()
        except app_module.tk.TclError:
            pass
        app_module.i18n.set_language(original_language)


def test_host_active_indicator_is_safe_when_disabled_and_idempotent():
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        assert app._host_entry.winfo_class() == "TCombobox"
        assert app._host_entry.cget("style") == "HostIdle.TCombobox"
        host_style = app_module.ttk.Style(app.root)
        assert (
            host_style.lookup("HostActive.TCombobox", "fieldbackground")
            == app_module.HOST_ACTIVE_COLOR
        )
        assert (
            host_style.lookup("HostIdle.TCombobox", "fieldbackground")
            == app_module.HOST_IDLE_COLOR
        )
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_IDLE_COLOR
        )

        app._host_var.set("1")
        app._host_entry.configure(state="disabled")
        app._set_host_active(True)
        app._set_host_active(True)
        assert app._host_entry.cget("style") == "HostActive.TCombobox"
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_ACTIVE_COLOR
        )
        assert app._host_entry.instate(["disabled"])

        app._set_host_active(False)
        app._set_host_active(False)
        assert app._host_entry.cget("style") == "HostIdle.TCombobox"
        assert (
            app._host_highlight_frame.cget("background")
            == app_module.HOST_IDLE_COLOR
        )
        assert app._host_entry.instate(["disabled"])
        assert app._host_var.get() == "1"
    finally:
        app.root.destroy()


def test_path_clock_panel_uses_utc_and_localizes_average(monkeypatch):
    fixed_time = datetime(
        2026,
        12,
        4,
        8,
        15,
        30,
        500000,
        tzinfo=timezone(timedelta(hours=8)),
    )
    monkeypatch.setattr(app_module, "hko_now", lambda _offset: fixed_time)
    original_language = app_module.i18n.get_language()
    app_module.i18n.set_language("en")
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        app_module.i18n.set_language(original_language)
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        app._hko_offset = 100.0
        app._path_average_1way_ms = 12.4
        style = app_module.ttk.Style(app.root)
        expected_now = fixed_time.astimezone(timezone.utc)
        for language in ("en", "zh_HK"):
            app_module.i18n.set_language(language)
            app.retranslate_ui()
            app._refresh_hko_clock_display()
            app._refresh_path_clock_panel()
            app.root.update()
            assert app.root.title() == app_module.i18n.t("app_title")
            assert app.title_label.cget("text") == app_module.i18n.t(
                "app_title"
            )
            average = app_module.i18n.t("path_probe_ms_value").format(
                value="12.4"
            )
            assert app._path_clock_expression_var.get() == (
                f"{app_module.monitor.format_clock_ms(expected_now)}"
                f" - {average}"
            )
            assert app._path_clock_result_var.get() == (
                app_module.monitor.format_clock_ms(
                    app_module.monitor.subtract_milliseconds(
                        expected_now, 12.4
                    )
                )
            )
            assert app._time_value_var.get() == (
                app_module.format_timestamp_ms(fixed_time)
            )
            for label in (
                app.path_clock_expression,
                app.path_clock_result,
            ):
                assert label.winfo_ismapped()
                assert label.cget("style") == "KpiValue.TLabel"
                font = app_module.tkfont.Font(
                    root=app.root,
                    font=style.lookup(label.cget("style"), "font"),
                )
                average_font = app_module.tkfont.Font(
                    root=app.root,
                    font=style.lookup("KpiValue.TLabel", "font"),
                )
                assert font.actual("weight") == "bold"
                assert font.actual("size") == 24
                assert style.lookup(
                    label.cget("style"), "foreground"
                ) == app_module.KPI_VALUE_COLOR
                assert (
                    font.actual("weight"),
                    font.actual("size"),
                ) == (
                    average_font.actual("weight"),
                    average_font.actual("size"),
                )

        app._path_average_1way_ms = None
        app._refresh_path_clock_panel()
        assert app._path_clock_expression_var.get() == "—"
        assert app._path_clock_result_var.get() == "—"
    finally:
        app._on_close()
        app_module.i18n.set_language(original_language)


def test_tick_hko_clock_refreshes_part_i_and_request_readout(monkeypatch):
    fixed_time = datetime(
        2026,
        12,
        4,
        8,
        15,
        30,
        500000,
        tzinfo=timezone(timedelta(hours=8)),
    )
    monkeypatch.setattr(app_module, "hko_now", lambda _offset: fixed_time)
    app = _make_app()
    app._hko_offset = 100.0
    app._path_average_1way_ms = 12.4
    app._running.set()

    app._tick_hko_clock()

    now_utc = fixed_time.astimezone(timezone.utc)
    assert app._time_value_var.get() == (
        app_module.format_timestamp_ms(fixed_time)
    )
    formatted_average = pathmetrics.format_ms(12.4, digits=1)
    assert formatted_average is not None
    assert app._path_clock_expression_var.get() == (
        f"{app_module.monitor.format_clock_ms(now_utc)} - "
        f"{formatted_average}"
    )
    assert app._path_clock_result_var.get() == (
        app_module.monitor.format_clock_ms(
            app_module.monitor.subtract_milliseconds(now_utc, 12.4)
        )
    )
    assert app._time_value_var.get() == "2026-12-04 08:15:30.500"
    assert app.root.after_calls[-1][0] == 100
    assert app.root.after_calls[-1][1] == app._tick_hko_clock
    scheduled_count = len(app.root.after_calls)
    app._running.clear()
    app._tick_hko_clock()
    assert len(app.root.after_calls) == scheduled_count


def test_part_i_uses_two_rows_below_host_for_metrics_controls_and_clock():
    original_language = app_module.i18n.get_language()
    app_module.i18n.set_language("en")
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        app_module.i18n.set_language(original_language)
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        app.root.update()
        metric_keys = {"latest", "minimum", "maximum", "loss", "probes"}
        assert set(app._metric_vars) == metric_keys
        assert set(app.metric_labels) == metric_keys
        assert set(app.metric_value_labels) == metric_keys
        assert len({id(label) for label in app.metric_labels.values()}) == 5
        assert len({id(label) for label in app.metric_value_labels.values()}) == 5
        assert app.metrics_frame.master is app._body_frame
        assert app.metrics_frame.winfo_children() == [
            app.metrics_header_frame,
            app.metrics_values_frame,
        ]
        assert app.metrics_header_frame.pack_slaves() == [
            app._pips_canvas,
            app.time_prefix_label.master,
        ]
        assert app._pips_canvas.master is app.metrics_header_frame
        assert app.metrics_header_frame.master is app.metrics_frame
        assert app.metrics_values_frame.master is app.metrics_frame
        assert len(app.metrics_values_frame.winfo_children()) == 6
        assert len(app.metrics_values_frame.grid_slaves(row=0)) == 3
        assert len(app.metrics_values_frame.grid_slaves(row=1)) == 3
        assert app.metric_labels["maximum"].master.grid_info()["row"] == 0
        assert app.metric_labels["loss"].master.grid_info()["row"] == 1
        assert app.metric_labels["probes"].master.grid_info()["row"] == 1
        assert app.time_prefix_label.master.master is (
            app.metrics_header_frame
        )
        assert app.time_prefix_label.master.pack_info()["side"] == "left"
        assert app.reset_button.master.master is app.metrics_values_frame
        assert app.reset_button.master.grid_info()["row"] == 1
        assert all(
            cell.grid_info()["pady"] == 0
            for cell in app.metrics_values_frame.winfo_children()
        )
        body_children = app._body_frame.pack_slaves()
        controls_index = body_children.index(app.host_label.master)
        metrics_index = body_children.index(app.metrics_frame)
        divider_index = body_children.index(app.scheduled_click_separator)
        assert controls_index < metrics_index < divider_index
        assert not hasattr(app, "metrics_heading_label")
        original_values = tuple(
            variable.get() for variable in app._metric_vars.values()
        )
        style = app_module.ttk.Style(app.root)

        def assert_header_fits():
            app.root.update_idletasks()
            usable_width, usable_height = app._screen_usable_size()
            assert 0 < app.root.winfo_width() <= usable_width
            assert 0 < app.root.winfo_height() <= usable_height
            header = app.lang_button.master
            button_font = app_module.tkfont.Font(
                root=app.root,
                font=style.lookup("Compact.TButton", "font"),
            )
            assert button_font.measure(
                app.lang_button.cget("text")
            ) <= app.lang_button.winfo_width()
            assert (
                app.lang_button.winfo_x() + app.lang_button.winfo_width()
                <= header.winfo_width()
            )
            for label in (app.title_label, app.subtitle_label):
                font = app_module.tkfont.Font(
                    root=app.root, font=label.cget("font")
                )
                assert font.measure(label.cget("text")) <= label.winfo_width()

        def assert_metrics_help_title_fits():
            assert app_module.i18n.t("metrics_title") in (
                app_module.i18n.t("help_title")
            )

        def assert_path_panel_fits():
            app.root.update_idletasks()
            assert app.path_frame.winfo_ismapped()
            assert app.path_frame.cget("text") == app_module.i18n.t(
                "path_panel_title"
            )
            assert app.path_frame.cget("style") == (
                "SectionTitle.TLabelframe"
            )
            assert app.lan_frame.cget("style") == (
                "SectionTitle.TLabelframe"
            )
            assert len(app.lan_frame.winfo_children()) == 2
            assert len(app.path_frame.winfo_children()) == 2
            assert app.path_frame.winfo_children() == [
                app.path_probe_title,
                app.path_body,
            ]
            assert app.path_body.master is app.path_frame
            assert app.path_body.grid_info()["row"] == 1
            assert app.path_left.master is app.path_body
            assert app.path_average_card.master is app.path_body
            assert app.path_clock_card.master is app.path_body
            assert app.path_body.winfo_children() == [
                app.path_left,
                app.path_average_card,
                app.path_clock_card,
            ]
            assert app.path_clock_card.winfo_children() == [
                app.path_clock_expression,
                app.path_clock_result,
            ]
            assert app.path_body.grid_columnconfigure(0)["weight"] == 0
            assert app.path_body.grid_columnconfigure(1)["weight"] == 1
            assert int(app.path_probe_title.grid_info()["row"]) == 0
            assert app.path_probe_text.master.master is app.path_left
            assert int(app.path_probe_text.master.grid_info()["row"]) == 0
            assert app.path_left.grid_info()["row"] == 0
            assert app.path_average_card.grid_info()["row"] == 0
            if app._path_panel_layout_mode == 0:
                assert app.path_left.grid_info()["row"] == 0
                assert app.path_left.grid_info()["column"] == 0
                assert app.path_left.grid_info()["columnspan"] == 1
                assert app.path_average_card.grid_info()["row"] == 0
                assert app.path_average_card.grid_info()["column"] == 1
                assert app.path_average_card.grid_info()["columnspan"] == 1
                assert app.path_clock_card.grid_info()["row"] == 1
                assert app.path_clock_card.grid_info()["columnspan"] == 2
            elif app._path_panel_layout_mode == 1:
                assert app.path_left.grid_info()["row"] == 0
                assert app.path_left.grid_info()["column"] == 0
                assert app.path_average_card.grid_info()["row"] == 0
                assert app.path_average_card.grid_info()["column"] == 1
                assert 760 <= app._body_canvas.winfo_width() < 900
                assert app.path_clock_card.grid_info()["row"] == 1
                assert app.path_clock_card.grid_info()["columnspan"] == 2
            else:
                assert app._body_canvas.winfo_width() >= 900
                assert app.path_average_card.grid_info()["row"] == 0
                assert app.path_average_card.grid_info()["column"] == 1
                assert app.path_clock_card.grid_info()["row"] == 0
                assert app.path_clock_card.grid_info()["column"] == 2
            assert not hasattr(app, "path_clock_header")
            assert app.path_clock_expression.master is app.path_clock_card
            assert app.path_clock_result.master is app.path_clock_card
            assert app.path_clock_expression.winfo_ismapped()
            assert app.path_clock_result.winfo_ismapped()
            if app._path_panel_layout_mode == 2:
                assert app.path_clock_card.winfo_rootx() >= (
                    app.path_average_card.winfo_rootx()
                    + app.path_average_card.winfo_width()
                )
            assert app.path_probe_average.master is app.path_average_card
            assert app.path_average_caption.master is app.path_average_card
            assert app.path_average_flow.master is app.path_average_card
            assert app.path_average_unit.master is app.path_average_card
            assert app.path_probe_average.winfo_ismapped()
            assert app.path_average_unit.winfo_ismapped()
            assert app.path_clock_expression.winfo_ismapped()
            assert app.path_clock_result.winfo_ismapped()
            assert app.path_clock_expression.cget("style") == (
                "KpiValue.TLabel"
            )
            assert app.path_clock_result.cget("style") == (
                "KpiValue.TLabel"
            )
            app._hko_offset = 100.0
            app._hko_clock_requested = True
            app._time_value_var.set("2026-12-04 08:15:30.500")
            app._refresh_path_clock_panel()
            app.root.update()
            assert app._path_clock_result_var.get() == "08:15:30.500"
            assert app.path_clock_result.cget("style") == (
                "KpiValue.TLabel"
            )
            assert app.path_clock_result.cget("style") == (
                app.path_probe_average.cget("style")
            )
            clock_font = app_module.tkfont.Font(
                root=app.root,
                font=style.lookup(
                    app.path_clock_result.cget("style"),
                    "font",
                ),
            )
            average_font = app_module.tkfont.Font(
                root=app.root,
                font=style.lookup(
                    app.path_probe_average.cget("style"),
                    "font",
                ),
            )
            assert clock_font.actual("weight") == "bold"
            assert clock_font.actual("size") == average_font.actual("size")
            assert clock_font.actual("weight") == average_font.actual(
                "weight"
            )
            app._hko_clock_requested = False
            app._refresh_path_clock_panel()
            app.root.update()
            assert app.path_clock_result.cget("style") == (
                "KpiValue.TLabel"
            )
            section_font = app_module.tkfont.Font(
                root=app.root,
                font=style.lookup(
                    "SectionTitle.TLabelframe.Label", "font"
                ),
            )
            assert section_font.actual("weight") == "bold"
            assert section_font.actual("size") == 10
            assert style.lookup(
                "SectionTitle.TLabelframe.Label", "foreground"
            ) == "#202020"
            assert style.lookup("KpiValue.TLabel", "foreground") == (
                "#00E5FF"
            )
            total_font = app_module.tkfont.Font(
                root=app.root,
                font=style.lookup("KpiValue.TLabel", "font"),
            )
            assert total_font.actual("weight") == "bold"
            assert total_font.actual("size") == 24
            expected_unit = (
                "ms" if app_module.i18n.get_language() == "en" else "毫秒"
            )
            formatted_average = pathmetrics.format_ms(
                app._path_average_1way_ms,
                digits=1,
            )
            assert formatted_average is not None
            assert app._path_probe_average_var.get() == (
                formatted_average.removesuffix(" ms")
            )
            assert app._path_probe_average_unit_var.get() == expected_unit
            assert app.path_average_caption.cget("text") == (
                app_module.i18n.t("path_average_caption")
            )
            assert app.path_average_flow.cget("text") == (
                app_module.i18n.t("path_average_flow")
            )
            for label, style_name in (
                (app.path_probe_title, None),
                (app.path_average_caption, "KpiCaption.TLabel"),
                (app.path_average_flow, "KpiFlow.TLabel"),
            ):
                assert label.winfo_ismapped()
                font = app_module.tkfont.Font(
                    root=app.root,
                    font=(
                        style.lookup(style_name, "font")
                        if style_name is not None
                        else label.cget("font")
                    ),
                )
                available_width = min(
                    label.winfo_width(),
                    int(label.cget("wraplength")),
                )
                label_text = (
                    app._path_probe_title_var.get()
                    if label is app.path_probe_title
                    else label.cget("text")
                )
                minimum_lines = max(
                    1,
                    (
                        font.measure(label_text)
                        + available_width
                        - 1
                    )
                    // available_width,
                )
                assert label.winfo_height() >= (
                    font.metrics("linespace") * minimum_lines - 2
                )
            assert app.path_average_card.winfo_width() <= (
                app.path_body.winfo_width()
            )
            assert total_font.measure(
                app._path_probe_average_var.get()
            ) <= app.path_probe_average.winfo_width()
            for label, variable in (
                (
                    app.path_clock_expression,
                    app._path_clock_expression_var,
                ),
                (
                    app.path_clock_result,
                    app._path_clock_result_var,
                ),
            ):
                assert label.winfo_height() >= label.winfo_reqheight() - 1
                assert total_font.measure(variable.get()) <= (
                    int(label.cget("wraplength"))
                    * max(
                        1,
                        label.winfo_height()
                        // total_font.metrics("linespace"),
                    )
                )
            assert app.path_probe_average.winfo_rootx() + (
                app.path_probe_average.winfo_width()
            ) <= (
                app.path_average_card.winfo_rootx()
                + app.path_average_card.winfo_width()
            )
            assert app.path_probe_text.winfo_ismapped()
            assert app.path_probe_scrollbar.winfo_ismapped()
            assert int(app.path_probe_text.cget("height")) == 5
            assert app.path_probe_text.cget("wrap") == "word"
            assert app.path_probe_text.cget("state") == "disabled"
            assert app.path_probe_text.yview()[0] > 0
            list_font = app_module.tkfont.Font(
                root=app.root, font=app.path_probe_text.cget("font")
            )
            assert list_font.measure("▶") > 0
            rendered_lines = app.path_probe_text.get(
                "1.0", "end-1c"
            ).splitlines()
            assert rendered_lines
            assert max(list_font.measure(line) for line in rendered_lines) <= 430
            assert app.chart_canvas.winfo_height() >= 120

        assert len(app._pips_canvas.find_all()) == 6
        assert app._pips_canvas.winfo_width() == 150
        assert app.lang_button.cget("text") == "繁體中文 (Trad. Chi)"
        assert app._gateway_line_var.get().startswith(
            "Gateway (Router):"
        )
        app._gateway_rtt = {
            "min": 7.65,
            "avg": 12.17,
            "max": 19.29,
            "loss_pct": 0.0,
            "count": 22,
        }
        app._refresh_local_network_panel()
        app._path_metrics.update(
            run_started=True,
            click_to_router_ms=111.2,
            dns_received=True,
            dns_ms=1.2,
            dns_ip="ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff",
            latest_site_rtt_ms=3000.0,
            wan_available=True,
            wan_ms=16.5,
        )
        app._probe_path_history = [
            {
                "index": number + 1,
                "value_ms": float(number),
                "dns_ms": 1.2,
                "status": "unavailable" if number == 3 else "ok",
                "monotonic": float(number),
                "failed": number == 3,
            }
            for number in range(10)
        ]
        app._probe_path_values = [
            float(number) for number in range(10) if number != 3
        ]
        app._probe_path_count = 10
        app._path_average_1way_ms = pathmetrics.average_latency(
            app._probe_path_values
        )
        app._refresh_path_panel(rebuild_history=True)
        app._append_path_probe_history(False)

        def assert_gateway_rtt_fits():
            app.root.update_idletasks()
            label = app.gateway_rtt_line_label
            font = app_module.tkfont.Font(
                root=app.root,
                font=label.cget("font"),
            )
            available_width = (
                app.lan_frame.winfo_width() - label.winfo_x() - 4
            )
            assert font.measure(app._gateway_rtt_line_var.get()) <= (
                available_width
            )

        assert_gateway_rtt_fits()
        assert_header_fits()
        assert_metrics_help_title_fits()
        assert_path_panel_fits()
        english_path_history = app.path_probe_text.get("1.0", "end-1c")
        assert "11. Click ▶ DNS ▶ Router ▶ Web server - 1501.2 ms" in (
            english_path_history
        )

        app._open_help()
        app.root.update()
        assert app._help_win.title() == app_module.i18n.t("help_title")

        path_metrics_before_language_change = dict(app._path_metrics)
        app._toggle_language()
        app.root.update()
        assert not hasattr(app, "metrics_heading_label")
        assert app.lang_button.cget("text") == "English (英文)"
        assert app._gateway_line_var.get().startswith("閘道（路由器）: ")
        assert_gateway_rtt_fits()
        assert app._help_win.title() == app_module.i18n.t("help_title")
        assert_header_fits()
        assert_metrics_help_title_fits()
        assert_path_panel_fits()
        chinese_path_history = app.path_probe_text.get(
            "1.0", "end-1c"
        )
        assert "11. 按下開始 ▶ DNS ▶ 路由器 ▶ 網頁伺服器 - 1501.2毫秒" in (
            chinese_path_history
        )
        assert chinese_path_history != english_path_history
        assert app._path_metrics == path_metrics_before_language_change

        app._toggle_language()
        app.root.update()
        assert app.lang_button.cget("text") == "繁體中文 (Trad. Chi)"
        assert app.path_probe_text.get("1.0", "end-1c") == (
            english_path_history
        )
        assert_header_fits()
        assert_path_panel_fits()
        assert tuple(
            variable.get() for variable in app._metric_vars.values()
        ) == original_values
        for width, expected_mode in (
            (500, 0),
            (850, 1),
            (1100, 2),
            (500, 0),
        ):
            app.root.geometry(f"{width}x640")
            app.root.update()
            assert app._path_panel_layout_mode == expected_mode
            assert app.path_left.grid_info()["row"] == 0
            assert app.path_average_card.grid_info()["row"] == 0
            assert app.path_left.grid_info()["column"] == 0
            assert app.path_average_card.grid_info()["column"] == 1
            assert app.path_average_card.winfo_rootx() >= (
                app.path_left.winfo_rootx() + app.path_left.winfo_width()
            )
    finally:
        app._close_help()
        app._on_close()
        try:
            app.root.destroy()
        except app_module.tk.TclError:
            pass
        app_module.i18n.set_language(original_language)


def test_default_record_mode_is_selected_on_launch_and_after_reset():
    original_language = app_module.i18n.get_language()
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        app.root.update()
        assert app.mode_var.get() == "1min"
        assert app._mode_buttons["1min"].instate(["selected"])

        app.mode_var.set("2min")
        app.root.update()
        assert app._mode_buttons["2min"].instate(["selected"])

        app._reset()
        app.root.update()
        assert app.mode_var.get() == "1min"
        assert app._mode_buttons["1min"].instate(["selected"])
        assert not app._mode_buttons["2min"].instate(["selected"])
    finally:
        app._on_close()
        try:
            app.root.destroy()
        except app_module.tk.TclError:
            pass
        app_module.i18n.set_language(original_language)
        app_module.i18n.set_language(original_language)


@pytest.mark.parametrize(
    ("mode", "duration"),
    (("1min", 60.0), ("2min", 120.0)),
)
def test_timed_mode_schedules_main_thread_auto_stop(
    monkeypatch, mode, duration
):
    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    app = _make_app()
    app.mode_var.set(mode)
    app._set_host_active(True)

    app._start_monitoring()

    assert app._recording_active
    assert app._host_entry.options["style"] == "HostActive.TCombobox"
    assert app._host_entry.options["state"] == "disabled"
    assert app._traceroute_result == {
        "target": "example.com",
        "status": "not_run",
        "hops": [],
    }
    traceroute_thread = next(
        thread
        for thread in reversed(FakeThread.instances)
        if thread.name == "recording-traceroute"
    )
    assert traceroute_thread.daemon
    assert traceroute_thread.args == (
        "example.com",
        app._traceroute_generation,
    )
    assert app._record_requested_duration == duration
    assert app._auto_stop_job in app.root.jobs
    assert app.root.jobs[app._auto_stop_job].__self__ is app
    assert any(
        delay == int(duration * 1000) and callback.__self__ is app
        for delay, callback in app.root.after_calls
    )
    assert all(
        button.options["state"] == "disabled"
        for button in app._mode_buttons.values()
    )
    app._auto_stop()
    assert all(
        button.options["state"] == "normal"
        for button in app._mode_buttons.values()
    )
    assert app._host_entry.options["style"] == "HostIdle.TCombobox"
    assert (
        app._host_highlight_frame.options["background"]
        == app_module.HOST_IDLE_COLOR
    )


def test_manual_stop_does_not_open_a_report():
    app = _make_app()
    app._open_report = Mock()
    app._set_host_active(True)

    app._stop()

    app._open_report.assert_not_called()
    assert app._host_entry.options["style"] == "HostIdle.TCombobox"
    assert (
        app._host_highlight_frame.options["background"]
        == app_module.HOST_IDLE_COLOR
    )


def test_gateway_queue_results_refresh_and_retranslate_panel(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._gateway_discovery_pending = True

    app._apply_result({"type": "gateway_info", "gateway": "192.168.1.1"})
    assert not app._gateway_discovery_pending
    assert app._gateway_ip == "192.168.1.1"
    assert app._gateway_line_var.get() == (
        "Gateway (Router): 192.168.1.1 · Unknown model"
    )

    app._apply_result(
        {
            "type": "router_info",
            "gateway": "192.168.1.1",
            "value": {
                "manufacturer": "Acme",
                "model": "Router X",
                "friendly_name": None,
            },
        }
    )
    app._apply_result(
        {
            "type": "gateway_rtt",
            "value": {
                "min": 0.62,
                "avg": 0.85,
                "max": 1.4,
                "loss_pct": 0.0,
                "count": 4,
            },
        }
    )
    assert app._gateway_line_var.get() == (
        "Gateway (Router): 192.168.1.1 · Acme Router X"
    )
    assert app._gateway_rtt_line_var.get().startswith(
        "Gateway (Router) RTT: 0.85 ms"
    )

    app.root = FakeRoot()
    _prepare_retranslation(app)
    app._toggle_language()

    assert "192.168.1.1" in app._gateway_line_var.get()
    assert "Acme Router X" in app._gateway_line_var.get()
    assert "閘道（路由器）: " in app._gateway_line_var.get()
    assert "0.85 ms" in app._gateway_rtt_line_var.get()


def test_report_window_retranslates_when_tk_is_available(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    try:
        root = app_module.tk.Tk()
    except app_module.tk.TclError as exc:
        pytest.skip(f"Tk display unavailable: {exc}")

    window = None
    try:
        root.withdraw()
        app = app_module.LatencyApp.__new__(app_module.LatencyApp)
        app.root = root
        app._report_meta = {
            "version": "1.10.0",
            "mode": "1min",
            "generated_at": "2026-11-25 07:00:00.000",
            "host": "example.com",
            "interval": 2,
            "requested_duration": 60.0,
            "actual_duration": 5.0,
            "latest": None,
            "average": None,
            "minimum": None,
            "maximum": None,
            "loss_rate": 0.0,
            "probes_total": 0,
            "probes_ok": 0,
            "ntp_successes": 0,
            "ntp_failures": 0,
            "last_hko_time": None,
            "hko_source_status": "pending",
        }
        app._report_samples = []
        app._report_lan = {
            "gateway_ip": "192.168.1.1",
            "router": {
                "manufacturer": "Acme",
                "model": "Router X",
                "friendly_name": None,
                "source": "ssdp",
            },
            "gateway_rtt": {
                "min": 0.62,
                "avg": 0.85,
                "max": 1.4,
                "loss_pct": 0.0,
                "count": 4,
            },
            "traceroute": {
                "target": "example.com",
                "status": "ok",
                "hops": [
                    {"hop": 1, "ip": "192.168.1.1", "rtts_ms": [0.8]}
                ],
            },
        }
        app._report_win = None
        window = app_module.ReportWindow(app)
        app._report_win = window

        assert window.title() == "Report"
        assert window.copy_button.cget("text") == "Copy"
        assert window.close_button.cget("text") == "Close"
        assert window.body.cget("state") == "disabled"
        assert "Not enough data to assess" in window.body.get(
            "1.0", "end-1c"
        )

        monkeypatch.setattr(app_module.i18n, "_current", "zh_HK")
        window.retranslate()

        assert window.title() == "報告"
        assert window.copy_button.cget("text") == "複製"
        assert window.close_button.cget("text") == "關閉"
        rendered_report = window.body.get("1.0", "end-1c")
        assert "數據不足，未能評估" in rendered_report
        assert "網絡評估" in rendered_report
        assert "沒有記錄到樣本。" in rendered_report
        localized_report = window.body.get("1.0", "end-1c")
        assert "本機網絡" in localized_report
        assert "（透過 SSDP）" in localized_report
        assert "  1  192.168.1.1" in localized_report
    finally:
        if window is not None:
            window.close()
        root.destroy()


def test_early_timed_stop_builds_report_with_actual_duration():
    app = _make_app()
    app._record_mode = "1min"
    app._record_host = "typed.example.com"
    app._record_interval = 3
    app._record_requested_duration = 60.0
    app._record_started = time.monotonic() - 5
    app._record_samples = [{"latest": 8.0}]
    app._gateway_rtt_samples = [
        {
            "min": 0.6,
            "avg": 0.8,
            "max": 1.0,
            "loss_pct": 0.0,
            "count": 4,
        }
    ]
    app._traceroute_result = {
        "target": "smartplay.lcsd.gov.hk",
        "status": "not_run",
        "hops": [],
    }
    app._total = app._success_count = 1
    app._latest = app._minimum = app._maximum = 8.0
    app._latency_sum = 8.0
    opened = []
    app._open_report = (
        lambda meta, samples, lan: opened.append((meta, samples, lan))
    )

    app._stop()

    assert len(opened) == 1
    meta, samples, lan = opened[0]
    assert meta["mode"] == "1min"
    assert meta["host"] == "typed.example.com"
    assert meta["requested_duration"] == 60.0
    assert 5 <= meta["actual_duration"] < 60
    assert samples == [{"latest": 8.0}]
    assert lan["gateway_rtt"]["avg"] == 0.8
    assert lan["traceroute"]["status"] == "not_run"
    assert lan["traceroute"]["target"] == "smartplay.lcsd.gov.hk"


def test_stop_does_not_wait_for_traceroute_and_reports_not_run(monkeypatch):
    started = threading.Event()
    release = threading.Event()

    def slow_traceroute(target, max_hops):
        started.set()
        release.wait(timeout=2)
        return {"target": target, "status": "ok", "hops": []}

    monkeypatch.setattr(
        app_module.lan_diag, "run_traceroute", slow_traceroute
    )
    app = _make_app()
    app._record_mode = "1min"
    app._record_host = "SmartPlay"
    app._record_started = time.monotonic() - 3
    app._record_samples = [{"latest": 8.0}]
    generation = app._start_recording_traceroute(
        "smartplay.lcsd.gov.hk"
    )
    trace_thread = threading.Thread(
        target=app._traceroute_worker,
        args=("smartplay.lcsd.gov.hk", generation),
        daemon=True,
    )
    trace_thread.start()
    assert started.wait(timeout=1)

    opened = []
    app._open_report = (
        lambda meta, samples, lan: opened.append((meta, samples, lan))
    )
    stop_started = time.monotonic()
    try:
        app._stop()
        assert time.monotonic() - stop_started < 1
        assert opened[0][2]["traceroute"] == {
            "target": "smartplay.lcsd.gov.hk",
            "status": "not_run",
            "hops": [],
        }
    finally:
        release.set()
        trace_thread.join(timeout=1)
    assert app._traceroute_result["status"] == "ok"


def test_gateway_rtt_samples_are_recorded_only_for_timed_runs():
    app = _make_app()
    app._recording_active = True
    app._record_mode = "1min"
    sample = {
        "min": 0.6,
        "avg": 0.8,
        "max": 1.0,
        "loss_pct": 0.0,
        "count": 4,
    }

    app._record_gateway_rtt_sample(sample)
    sample["avg"] = 9.0
    app._record_gateway_rtt_sample({"avg": 1.2, "count": 2})

    assert app._gateway_rtt_samples == [
        {
            "min": 0.6,
            "avg": 0.8,
            "max": 1.0,
            "loss_pct": 0.0,
            "count": 4,
        },
        {"avg": 1.2, "count": 2},
    ]

    app._record_mode = MODE_MANUAL
    app._record_gateway_rtt_sample({"avg": 2.0, "count": 4})
    assert len(app._gateway_rtt_samples) == 2


def test_reset_cancels_timed_report_and_clears_recording():
    app = _make_app()
    app._set_host_active(True)
    app._metric_vars = {
        key: FakeVar("")
        for key in ("latest", "minimum", "maximum", "loss", "probes")
    }
    app._record_mode = "1min"
    app._recording_active = True
    app._record_samples = [{"latest": 8.0}]
    app._record_started = time.monotonic()
    app._record_requested_duration = 60.0
    app._auto_stop_job = app.root.after(60000, app._auto_stop)
    opened = []
    app._open_report = lambda meta, samples: opened.append((meta, samples))

    timer = app._auto_stop_job
    app._reset()
    app._stop()

    assert app._host_entry.options["style"] == "HostIdle.TCombobox"
    assert (
        app._host_highlight_frame.options["background"]
        == app_module.HOST_IDLE_COLOR
    )
    assert timer in app.root.cancelled
    assert app._record_samples == []
    assert not app._recording_active
    assert opened == []


def test_latency_samples_are_captured_with_a_stable_schema():
    app = _make_app()
    app._metric_vars = {
        key: FakeVar("")
        for key in ("latest", "minimum", "maximum", "loss", "probes")
    }
    app._recording_active = True
    app._hko_offset = 100.0
    app._time_value_var.set("2026-11-25 07:00:00.000")
    expected_keys = {
        "ts_hko",
        "ts_local",
        "latest",
        "average",
        "min",
        "max",
        "loss_rate",
        "probes_total",
        "probes_ok",
    }

    app._apply_result({"type": "latency", "value": 12.5, "generation": 0})
    app._apply_result({"type": "latency", "value": None, "generation": 0})

    assert len(app._record_samples) == 2
    assert all(set(sample) == expected_keys for sample in app._record_samples)
    assert app._record_samples[0]["latest"] == 12.5
    assert app._record_samples[0]["average"] == 12.5
    assert app._record_samples[0]["ts_hko"] == "2026-11-25 07:00:00.000"
    assert app._record_samples[1]["latest"] is None
    assert app._record_samples[1]["average"] == 12.5
    assert app._record_samples[1]["loss_rate"] == 50.0


def test_matched_probe_results_update_run_diagnostics(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()

    app._apply_result(
        {
            "type": "dns_resolve",
            "generation": -1,
            "elapsed": 0.001,
            "ip": "198.51.100.1",
        }
    )
    assert app._run_dns_ip is None

    app._apply_result(
        {
            "type": "latency",
            "value": 24.0,
            "generation": 0,
            "router_rtt": 1.5,
            "router_first_reply_s": 0.72,
            "dns_elapsed_s": 0.034,
            "dns_ip": "203.0.113.8",
        }
    )
    app._apply_result(
        {
            "type": "latency",
            "value": 20.0,
            "generation": 0,
            "router_rtt": 4.0,
            "router_first_reply_s": 0.72,
            "dns_elapsed_s": 0.034,
            "dns_ip": "203.0.113.8",
        }
    )

    assert app._run_click_router_s == 0.72
    assert app._run_dns_resolve_s == 0.034
    assert app._run_dns_ip == "203.0.113.8"
    assert app._run_router_site_wan_ms == 19.25

def test_monitor_worker_queues_dns_and_matched_router_probe(monkeypatch):
    app = _make_app()
    app._gateway_ip = "192.168.1.1"
    app._run_started_monotonic = time.monotonic() - 0.25
    app._running.set()
    app._stop_event.clear()
    caller_thread = threading.current_thread()
    probe_threads = []
    calls = []
    resolved = {
        "ip": "203.0.113.8",
        "family": "ipv4",
        "elapsed_ms": 12.0,
        "error": None,
        "measured_at": time.monotonic(),
    }

    def fake_resolve(host, *, force=False, tcp_succeeded=None):
        probe_threads.append(threading.current_thread())
        calls.append("dns" if force else "cache")
        assert host == "example.com"
        assert not app._stop_event.is_set()
        return dict(resolved)

    def fake_site_probe(host, port, stop_event):
        probe_threads.append(threading.current_thread())
        calls.append("site")
        assert host == "203.0.113.8"
        assert port == app_module.DEFAULT_PORT
        assert not stop_event.is_set()
        return 14.0

    def fake_router_tcp(gateway):
        probe_threads.append(threading.current_thread())
        calls.append("router_tcp")
        assert gateway == "192.168.1.1"
        return {
            "rtt_ms": 2.5,
            "port": 80,
            "method": "tcp",
            "error": None,
        }

    def fake_router_icmp(host, stop_event):
        probe_threads.append(threading.current_thread())
        calls.append("router_icmp")
        assert host == "192.168.1.1"
        assert not stop_event.is_set()
        stop_event.set()
        return 2.5

    monkeypatch.setattr(
        app_module.monitor, "resolve_site", fake_resolve
    )
    monkeypatch.setattr(
        app_module, "measure_tcp_latency", fake_site_probe
    )
    monkeypatch.setattr(
        app_module.monitor, "probe_router_tcp", fake_router_tcp
    )
    monkeypatch.setattr(
        app_module.lan_diag, "ping_once", fake_router_icmp
    )

    worker = threading.Thread(
        target=app._monitor_worker,
        args=("example.com", 2),
    )
    worker.start()
    worker.join(timeout=1)

    assert not worker.is_alive()
    assert probe_threads and all(
        thread is worker and thread is not caller_thread
        for thread in probe_threads
    )
    results = []
    while not app._results.empty():
        results.append(app._results.get_nowait())
    dns_result = next(item for item in results if item["type"] == "dns_result")
    router_result = next(
        item for item in results if item["type"] == "router_probe"
    )
    latency_result = next(item for item in results if item["type"] == "latency")
    assert calls == ["dns", "site", "cache", "router_tcp", "router_icmp"]
    assert [item["type"] for item in results[:2]] == [
        "dns_result",
        "dns_resolve",
    ]
    assert dns_result["ip"] == "203.0.113.8"
    assert dns_result["family"] == "ipv4"
    assert dns_result["elapsed_ms"] == 12.0
    assert isinstance(dns_result["monotonic"], float)
    assert dns_result["generation"] == app._path_generation
    assert router_result["rtt_ms"] == 2.5
    assert router_result["port"] == 80
    assert router_result["method"] == "tcp"
    assert isinstance(router_result["monotonic"], float)
    assert router_result["site_rtt_ms"] == 14.0
    assert latency_result["value"] == 14.0
    assert latency_result["router_rtt"] == 2.5
    assert latency_result["dns_ip"] == "203.0.113.8"
    assert latency_result["router_first_reply_s"] >= 0.25


def test_monitor_worker_probes_hostname_after_dns_failure(monkeypatch):
    app = _make_app()
    app._running.set()
    app._stop_event.clear()
    dns_result = {
        "ip": None,
        "family": None,
        "elapsed_ms": 8.0,
        "error": "offline mock",
        "measured_at": time.monotonic(),
    }
    site_hosts = []

    def fake_resolve(host, *, force=False, tcp_succeeded=None):
        assert host == "example.com"
        return dict(dns_result)

    def fake_site_probe(host, port, stop_event):
        site_hosts.append(host)
        assert port == app_module.DEFAULT_PORT
        assert not stop_event.is_set()
        return None

    def stop_after_latency(*_args, **_kwargs):
        app._stop_event.set()
        return None, "offline mock"

    monkeypatch.setattr(
        app_module.monitor, "resolve_site", fake_resolve
    )
    monkeypatch.setattr(
        app_module, "measure_tcp_latency", fake_site_probe
    )
    monkeypatch.setattr(
        app_module.monitor,
        "sync_hko_offset_with_error",
        stop_after_latency,
    )

    worker = threading.Thread(
        target=app._monitor_worker,
        args=("example.com", 2),
    )
    worker.start()
    worker.join(timeout=1)

    assert not worker.is_alive()
    assert site_hosts == ["example.com"]
    results = []
    while not app._results.empty():
        results.append(app._results.get_nowait())
    assert results[0]["type"] == "dns_result"
    latency_result = next(
        item for item in results if item["type"] == "latency"
    )
    assert latency_result["value"] is None


def test_path_queue_results_update_measurement_state_only():
    app = _make_app()
    app._click_monotonic = 100.0
    app._reset_path_metrics()

    app._apply_result(
        {
            "type": "dns_result",
            "ip": "203.0.113.8",
            "family": "ipv4",
            "elapsed_ms": 2.4,
            "error": None,
            "monotonic": 200.1,
            "perf_counter": 100.01,
            "generation": app._path_generation,
        }
    )
    app._apply_result(
        {
            "type": "router_probe",
            "rtt_ms": 2.5,
            "port": 80,
            "method": "tcp",
            "monotonic": 200.2,
            "perf_counter": 100.02,
            "site_rtt_ms": 14.0,
            "site_monotonic": 200.15,
            "site_perf_counter": 100.015,
            "error": None,
            "generation": app._path_generation,
        }
    )

    assert app._path_metrics["dns_ms"] == 2.4
    assert app._path_metrics["dns_ip"] == "203.0.113.8"
    assert app._path_metrics["dns_family"] == "ipv4"
    assert app._path_metrics["click_to_router_ms"] == pytest.approx(20.0)
    assert app._path_metrics["router_probe_rtt_ms"] == 2.5
    assert app._path_metrics["router_probe_method"] == "tcp"
    assert app._path_metrics["wan_ms"] == 11.5
    assert app._path_metrics["wan_clamped"] is False
    assert app._path_metrics["wan_available"] is True
    assert app._path_metrics["router_probe_monotonic"] == 200.2
    assert app._path_metrics["site_probe_monotonic"] == 200.15

    app._apply_result(
        {
            "type": "router_probe",
            "rtt_ms": 100.0,
            "port": 443,
            "method": "tcp",
            "monotonic": 201.0,
            "perf_counter": 101.0,
            "site_rtt_ms": 120.0,
            "generation": app._path_generation + 1,
        }
    )
    assert app._path_metrics["router_probe_rtt_ms"] == 2.5
    assert app._path_metrics["wan_ms"] == 11.5


def test_invalid_interval_does_not_start_monitoring():
    app = _make_app()
    app._interval_var.set("1")

    app._start_monitoring()

    assert not app._running.is_set()
    assert app._worker_thread is None
    assert app._status_var.get() == "Interval must be a whole number from 2 to 10."


def test_start_records_click_counter_before_validation(monkeypatch):
    app = _make_app()
    app._interval_var.set("1")
    order = []

    def fake_perf_counter():
        order.append("click")
        return 12.5

    def check_click_was_recorded():
        assert app._click_monotonic == 12.5
        order.append("shortcut")

    monkeypatch.setattr(app_module.time, "perf_counter", fake_perf_counter)
    app._cancel_shortcut_job = check_click_was_recorded

    app._start_monitoring()

    assert order[:2] == ["click", "shortcut"]


def test_reset_restores_host_when_stopped_and_keeps_it_when_running():
    app = _make_app()
    app._host_var.set("example.com")
    app.mode_var.set("2min")
    app._set_host_active(True)
    app._on_host_key_release()
    pending_shortcut_job = app._shortcut_job
    app._metric_vars = {
        key: FakeVar("changed")
        for key in (
            "latest",
            "minimum",
            "maximum",
            "loss",
            "probes",
        )
    }
    app.chart_buffer.append((5.0, 5.0, time.monotonic()))
    app._total = 4
    app._success_count = 3

    app._reset()

    assert app._host_var.get() == ""
    assert app.mode_var.get() == "1min"
    assert app._shortcut_job is None
    assert pending_shortcut_job in app.root.cancelled
    assert app._host_entry.options["style"] == "HostIdle.TCombobox"
    assert (
        app._host_highlight_frame.options["background"]
        == app_module.HOST_IDLE_COLOR
    )
    assert len(app.chart_buffer) == 0
    assert app._total == app._success_count == 0
    assert app._latest is None
    assert app._latency_sum == 0.0
    assert app._minimum is None
    assert app._maximum is None
    assert all(
        variable.get() != "changed"
        for variable in app._metric_vars.values()
    )
    assert {
        key: variable.get()
        for key, variable in app._metric_vars.items()
    } == {
        "latest": app_module.i18n.t("latency_placeholder"),
        "minimum": app_module.i18n.t("latency_placeholder"),
        "maximum": app_module.i18n.t("latency_placeholder"),
        "loss": app_module.i18n.t("loss_placeholder"),
        "probes": app_module.i18n.t("probes_format").format(
            total=0, success=0
        ),
    }

    app._host_var.set("example.com")
    app.mode_var.set("2min")
    app._set_host_active(True)
    app._running.set()
    app._reset()

    assert app._host_var.get() == "example.com"
    assert app.mode_var.get() == "2min"
    assert app._host_entry.options["style"] == "HostActive.TCombobox"
    assert (
        app._host_highlight_frame.options["background"]
        == app_module.HOST_ACTIVE_COLOR
    )
    assert app._status_var.get() == app_module.i18n.t("reset_host_locked")


def test_language_toggle_preserves_host_and_retranslates_reset_note(
    monkeypatch,
):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._status_key = "reset_host_locked"
    app.root = FakeRoot()
    _prepare_retranslation(app)

    app._toggle_language()

    assert app._host_var.get() == "example.com"
    assert app._status_var.get() == "已保留主機 — 請先停止監察以更改。"


def test_live_assessment_updates_and_retranslates(monkeypatch):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app._gateway_ip = "192.168.1.1"
    app._gateway_rtt = {"avg": 1.25}
    captured = {}

    def fake_analyse(stats, lan):
        captured["stats"] = stats
        captured["lan"] = lan
        return {
            "rating": app_module.advice.RATING_POOR,
            "weaknesses": [{}, {}],
        }

    monkeypatch.setattr(app_module.advice, "analyse", fake_analyse)

    app._update_latency(25.0)

    assert captured["stats"]["avg"] == 25.0
    assert captured["stats"]["gateway_avg"] == 1.25
    assert captured["stats"]["probes_total"] == 1
    assert captured["lan"]["gateway_ip"] == "192.168.1.1"
    assert app._verdict_var.get() == (
        "Network has significant issues · 2 areas to improve"
    )
    assert app.verdict_label.options["foreground"] == "#c62828"

    app.root = FakeRoot()
    _prepare_retranslation(app)
    app._toggle_language()

    assert app._verdict_var.get() == "網絡存在明顯問題 · 2 項待改善"
    assert app.verdict_label.options["foreground"] == "#c62828"


@pytest.mark.parametrize(
    ("failures", "has_success", "expected_key"),
    (
        (0, False, "ntp_sync_pending"),
        (3, False, "ntp_unavailable"),
        (1, True, "ntp_retrying"),
        (3, True, "ntp_stale"),
        (0, True, "last_ntp_sync"),
    ),
)
def test_language_toggle_retranslates_ntp_status(
    monkeypatch, failures, has_success, expected_key
):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    app = _make_app()
    app.root = FakeRoot()
    app._running.set()
    app._status_key = "ntp_status"
    app._ntp_consecutive_failures = failures
    if has_success:
        app._last_ntp_success_display = "2026-11-25 07:00:00.000"
        app._last_ntp_success_monotonic = time.monotonic() - 12
    _prepare_retranslation(app)

    app._toggle_language()

    assert app._host_var.get() == "example.com"
    expected_text = app_module.i18n.t(expected_key)
    if expected_key == "ntp_retrying" or expected_key == "ntp_stale":
        assert f"· {expected_text}" in app._status_var.get()
    elif expected_key == "last_ntp_sync":
        assert app._status_var.get().startswith(f"{expected_text}:")
    else:
        assert app._status_var.get() == expected_text


def test_ntp_failures_keep_clock_offset_and_log_once_per_episode(
    monkeypatch, capsys
):
    monkeypatch.setattr(app_module.i18n, "_current", "en")
    fixed_time = datetime(2026, 11, 25, 7, 0, tzinfo=timezone.utc) + timedelta(
        hours=8
    )
    monkeypatch.setattr(app_module, "hko_now", lambda offset: fixed_time)
    app = _make_app()
    app._running.set()
    app._last_ntp_success_monotonic = time.monotonic() - 12
    app._last_ntp_success_display = "2026-11-25 07:00:00.000"
    previous_offset = app._hko_offset

    app._apply_result(
        {
            "type": "hko_sync",
            "offset": None,
            "tx": None,
            "error": "timed out",
        }
    )
    assert app._ntp_consecutive_failures == 1
    assert app._ntp_last_error == "timed out"
    assert app._hko_offset == previous_offset
    assert app_module.i18n.t("ntp_retrying") in app._status_var.get()
    assert "timed out" not in app._status_var.get()

    app._tick_hko_clock()
    assert app._time_value_var.get() == "2026-11-25 15:00:00.000"

    app._apply_result(
        {
            "type": "hko_sync",
            "offset": None,
            "tx": None,
            "error": "still timed out",
        }
    )
    assert app._ntp_consecutive_failures == 2
    assert capsys.readouterr().err == "[ntp] timed out\n"

    app._apply_result(
        {
            "type": "hko_sync",
            "offset": 42.0,
            "tx": 1_795_585_200.0,
            "error": None,
        }
    )
    assert app._ntp_consecutive_failures == 0
    assert app._ntp_last_error is None
    assert app._hko_offset == 42.0
    assert app._last_ntp_success_display is not None
    assert app._last_ntp_success_monotonic is not None

    app._apply_result(
        {
            "type": "hko_sync",
            "offset": None,
            "tx": None,
            "error": "new outage",
        }
    )
    assert capsys.readouterr().err == "[ntp] new outage\n"
