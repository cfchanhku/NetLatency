from datetime import datetime, timedelta, timezone
import threading
import time
from unittest.mock import Mock

import pytest

pytest.importorskip("_tkinter")
import app as app_module
from chart import RingBuffer
from report import MODE_MANUAL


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
    app._running = threading.Event()
    app._stop_event = threading.Event()
    app._stop_event.set()
    app._worker_thread = None
    app._stopping = False
    app._gateway_ip = None
    app._router_info = None
    app._gateway_rtt = None
    app._gateway_rtt_samples = []
    app._gateway_rtt_samples_lock = threading.Lock()
    app._gateway_discovery_thread = None
    app._gateway_discovery_pending = False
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
    app._ntp_consecutive_failures = 0
    app._last_ntp_success_monotonic = None
    app._last_ntp_success_display = None
    app._ntp_last_error = None
    app._time_value_var = FakeVar("pending")
    app._gateway_line_var = FakeVar("")
    app._gateway_rtt_line_var = FakeVar("")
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
        for key in ("latest", "average", "minimum", "maximum", "loss", "probes")
    }
    app.metric_value_labels = {"average": FakeWidget()}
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
    app.title_label = FakeWidget()
    app.subtitle_label = FakeWidget()
    app.host_label = FakeWidget()
    app.interval_label = FakeWidget()
    app.reset_button = FakeWidget()
    app.help_button = FakeWidget()
    app.lang_button = FakeWidget()
    app.metrics_frame = FakeWidget()
    app.metrics_heading_label = FakeWidget()
    app.time_prefix_label = FakeWidget()
    app.lan_frame = FakeWidget()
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
        assert app.time_prefix_label.cget("text") == "香港天文台時間："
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


def test_metrics_heading_retranslates_and_fits_default_window():
    original_language = app_module.i18n.get_language()
    app_module.i18n.set_language("en")
    try:
        app = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        app_module.i18n.set_language(original_language)
        pytest.skip(f"Tk display unavailable: {exc}")

    try:
        app.root.update()
        original_values = tuple(
            variable.get() for variable in app._metric_vars.values()
        )
        style = app_module.ttk.Style(app.root)

        def assert_header_fits():
            app.root.update_idletasks()
            assert app.root.winfo_width() == 480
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

        def assert_metrics_heading_fits():
            font = app_module.tkfont.Font(
                root=app.root,
                font=style.lookup("TLabelframe.Label", "font"),
            )
            text = app.metrics_heading_label.cget("text")
            assert font.measure(text) <= (
                app.metrics_heading_label.winfo_width()
            )
            assert font.measure(app_module.i18n.t("help_title")) < 560

        assert app.metrics_heading_label.cget("text") == (
            "Metrics (Latency in millisecond ms)"
        )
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
        assert_metrics_heading_fits()

        app._open_help()
        app.root.update()
        assert app._help_win.title() == app_module.i18n.t("help_title")

        app._toggle_language()
        app.root.update()
        assert app.metrics_heading_label.cget("text") == "指標（延遲，毫秒 ms）"
        assert app.lang_button.cget("text") == "English (英文)"
        assert app._gateway_line_var.get().startswith("閘道（路由器）: ")
        assert_gateway_rtt_fits()
        assert app._help_win.title() == app_module.i18n.t("help_title")
        assert_header_fits()
        assert_metrics_heading_fits()

        app._toggle_language()
        app.root.update()
        assert app.lang_button.cget("text") == "繁體中文 (Trad. Chi)"
        assert_header_fits()
        assert tuple(
            variable.get() for variable in app._metric_vars.values()
        ) == original_values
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
        for key in ("latest", "average", "minimum", "maximum", "loss", "probes")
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
        for key in ("latest", "average", "minimum", "maximum", "loss", "probes")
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
    assert app._record_samples[0]["ts_hko"] == "2026-11-25 07:00:00.000"
    assert app._record_samples[1]["latest"] is None
    assert app._record_samples[1]["loss_rate"] == 50.0


def test_invalid_interval_does_not_start_monitoring():
    app = _make_app()
    app._interval_var.set("1")

    app._start_monitoring()

    assert not app._running.is_set()
    assert app._worker_thread is None
    assert app._status_var.get() == "Interval must be a whole number from 2 to 10."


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
            "average",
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
        "average": app_module.i18n.t("latency_placeholder"),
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
