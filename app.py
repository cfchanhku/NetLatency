"""Tkinter desktop interface for the SmartPlay latency monitor."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
import math
import queue
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

import chart
from chart import RingBuffer, map_y, y_bounds
import advice
from area_picker import AreaPicker, enable_windows_per_monitor_dpi_awareness
from autoclick import (
    RectangleArea,
    ScheduledClicker,
    is_valid_preset_time_format,
    is_valid_preset_time_prefix,
    move_and_click,
    parse_preset_time,
)
import i18n
import lan_diag
import monitor
import pathmetrics
import pulse
import report
from monitor import (
    DEFAULT_PORT,
    HOST_SHORTCUTS,
    format_timestamp_ms,
    hko_now,
    measure_tcp_latency,
    resolve_host,
    validate_interval,
)
from version import __version__

PULSE_ON_COLOR = "#c62828"
PULSE_OFF_COLOR = "#444444"
PIP_DEFAULT_COLOR = "#999999"
PIP_ACTIVE_COLOR = "#00a000"
HOST_ACTIVE_COLOR = "#FFF3B0"
HOST_IDLE_COLOR = "#FFFFFF"
PATH_PROBE_BACKGROUND = "#000000"
PATH_PROBE_FOREGROUND = "#00FF00"
KPI_CARD_BACKGROUND = "#0B1220"
KPI_ACCENT_COLOR = "#00E5FF"
KPI_VALUE_COLOR = "#00E5FF"
KPI_CAPTION_COLOR = "#CBD5E1"
KPI_UNIT_COLOR = "#94A3B8"
KPI_FLOW_COLOR = "#7C8AA0"
MAX_PROBE_HISTORY = 500


class ScheduledCursorIndicator:
    """Show a small flashing cross beside the pointer while scheduling."""

    SIZE = 22
    OFFSET = 24
    POSITION_INTERVAL_MS = 40
    FLASH_INTERVAL_MS = 500
    BACKGROUND = "#FFD400"
    FOREGROUND = "#202020"

    def __init__(self, root: tk.Tk) -> None:
        self._root = root
        self._window = tk.Toplevel(root)
        self._window.wm_overrideredirect(True)
        self._window.attributes("-topmost", True)
        self._canvas = tk.Canvas(
            self._window,
            width=self.SIZE,
            height=self.SIZE,
            background=self.BACKGROUND,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=self.FOREGROUND,
            takefocus=False,
        )
        self._canvas.pack()
        center = self.SIZE // 2
        self._canvas.create_line(
            center, 2, center, self.SIZE - 3,
            fill=self.FOREGROUND,
            width=2,
        )
        self._canvas.create_line(
            2, center, self.SIZE - 3, center,
            fill=self.FOREGROUND,
            width=2,
        )
        self._window.withdraw()
        self._active = False
        self._visible = True
        self._position_job: str | None = None
        self._flash_job: str | None = None

    def start(self) -> None:
        if self._active:
            return
        self._active = True
        self._visible = True
        self._window.deiconify()
        self._update_position()
        self._flash_job = self._root.after(
            self.FLASH_INTERVAL_MS,
            self._toggle_visibility,
        )

    def _update_position(self) -> None:
        if not self._active:
            return
        pointer_x, pointer_y = self._root.winfo_pointerxy()
        self._window.geometry(
            f"{self.SIZE}x{self.SIZE}+"
            f"{pointer_x + self.OFFSET}+{pointer_y + self.OFFSET}"
        )
        self._position_job = self._root.after(
            self.POSITION_INTERVAL_MS,
            self._update_position,
        )

    def _toggle_visibility(self) -> None:
        if not self._active:
            return
        self._visible = not self._visible
        if self._visible:
            self._window.deiconify()
        else:
            self._window.withdraw()
        self._flash_job = self._root.after(
            self.FLASH_INTERVAL_MS,
            self._toggle_visibility,
        )

    def stop(self) -> None:
        self._active = False
        for job in (self._position_job, self._flash_job):
            if job is not None:
                self._root.after_cancel(job)
        self._position_job = None
        self._flash_job = None
        self._window.withdraw()

    def destroy(self) -> None:
        self.stop()
        self._window.destroy()


def format_gateway_line(
    gateway: str | None,
    router_info: dict[str, str | None] | None,
    translate: Callable[[str], str],
) -> str:
    """Format the Local Network gateway row from cached, localized values."""
    label = translate("lan_gateway")
    if not gateway:
        return f"{label}: {translate('lan_unknown')}"

    identity = []
    if router_info is not None:
        for key in ("manufacturer", "model"):
            value = router_info.get(key)
            if isinstance(value, str) and value.strip():
                identity.append(value.strip())
        if not identity:
            friendly_name = router_info.get("friendly_name")
            if isinstance(friendly_name, str) and friendly_name.strip():
                identity.append(friendly_name.strip())
    model_text = " ".join(identity) or translate("lan_router_unknown")
    return f"{label}: {gateway} · {model_text}"


def format_gateway_rtt_line(
    rtt: dict[str, object] | None,
    translate: Callable[[str], str],
) -> str:
    """Format the gateway RTT row, showing localized no-data state if needed."""
    label = translate("lan_gateway_rtt")
    if rtt is None:
        return f"{label}: {translate('lan_no_data')}"
    count = rtt.get("count")
    minimum = rtt.get("min")
    average = rtt.get("avg")
    maximum = rtt.get("max")
    loss_pct = rtt.get("loss_pct")
    if (
        not isinstance(count, (int, float))
        or count <= 0
        or not all(
            isinstance(value, (int, float))
            for value in (minimum, average, maximum, loss_pct)
        )
    ):
        return f"{label}: {translate('lan_no_data')}"

    minimum_value = float(minimum)
    average_value = float(average)
    maximum_value = float(maximum)
    loss_value = float(loss_pct)
    return (
        f"{label}: {average_value:.2f} ms "
        f"({translate('metric_minimum').lower()} {minimum_value:.2f} / "
        f"{translate('metric_maximum').lower()} {maximum_value:.2f}, "
        f"{translate('metric_loss_rate').lower()} {loss_value:.1f}%)"
    )


class LatencyApp:
    """Display TCP latency and Hong Kong Observatory time."""

    def __init__(self) -> None:
        enable_windows_per_monitor_dpi_awareness()
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("")
        self.root.resizable(True, True)
        self.root.configure(background="#f0f0f0")
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TFrame", background="#f0f0f0")
        style.configure(
            "TLabel", background="#f0f0f0", foreground="#202020"
        )
        style.configure(
            "TLabelframe", background="#f0f0f0", foreground="#202020"
        )
        style.configure(
            "TLabelframe.Label",
            background="#f0f0f0",
            foreground="#202020",
        )
        section_title_font = self._ui_font(10, "bold")
        style.configure(
            "SectionTitle.TLabelframe",
            background="#f0f0f0",
            foreground="#202020",
        )
        style.configure(
            "SectionTitle.TLabelframe.Label",
            background="#f0f0f0",
            foreground="#202020",
            font=section_title_font,
        )
        style.configure(
            "SectionHeading.TLabel",
            background="#f0f0f0",
            foreground="#202020",
            font=section_title_font,
        )
        style.configure(
            "PathTotal.TLabel",
            font=self._ui_font(9, "bold"),
        )
        style.configure("KpiCard.TFrame", background=KPI_CARD_BACKGROUND)
        style.configure(
            "KpiValue.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_VALUE_COLOR,
            font=self._ui_font(24, "bold"),
        )
        style.configure(
            "KpiUnit.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_UNIT_COLOR,
            font=self._ui_font(10),
        )
        style.configure(
            "KpiCaption.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_CAPTION_COLOR,
            font=self._ui_font(9),
        )
        style.configure(
            "KpiFlow.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_FLOW_COLOR,
            font=self._ui_font(8),
        )
        clock_font = self._ui_font(10, "bold")
        style.configure(
            "ClockLabel.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_CAPTION_COLOR,
            font=clock_font,
        )
        style.configure(
            "ClockValue.TLabel",
            background=KPI_CARD_BACKGROUND,
            font=clock_font,
            foreground=KPI_VALUE_COLOR,
        )
        style.configure(
            "ClockPanel.TFrame",
            background=KPI_CARD_BACKGROUND,
        )
        for widget_class in ("TEntry", "TCombobox"):
            style.configure(
                f"HostActive.{widget_class}",
                fieldbackground=HOST_ACTIVE_COLOR,
            )
            style.configure(
                f"HostIdle.{widget_class}",
                fieldbackground=HOST_IDLE_COLOR,
            )

        self._results: queue.Queue[dict[str, object]] = queue.Queue()
        self._running = threading.Event()
        self._stop_event = threading.Event()
        self._stop_event.set()
        self._worker_thread: threading.Thread | None = None
        self._stopping = False
        self._gateway_ip: str | None = None
        self._router_info: dict[str, str | None] | None = None
        self._gateway_rtt: dict[str, object] | None = None
        self._gateway_rtt_samples: list[dict] = []
        self._gateway_rtt_samples_lock = threading.Lock()
        self._gateway_discovery_thread: threading.Thread | None = None
        self._gateway_discovery_pending = False
        self._gateway_discovery_job: str | None = None
        self._closing = False
        self._poll_queue_job: str | None = None
        self._flash_job: str | None = None
        self._pips_job: str | None = None
        self._flash_on = True
        self._pip_step = 0
        self._assessment_rating: str | None = None
        self._assessment_weakness_count = 0
        self._traceroute_result: dict[str, object] = {
            "target": "",
            "status": "not_run",
            "hops": [],
        }
        self._traceroute_generation = 0
        self._traceroute_lock = threading.Lock()
        self._traceroute_thread: threading.Thread | None = None

        self.mode_var = tk.StringVar(value=report.MODE_1MIN)
        self._mode_buttons: dict[str, ttk.Radiobutton] = {}
        self._mode_label_keys = {
            report.MODE_1MIN: "mode_1min",
            report.MODE_2MIN: "mode_2min",
            report.MODE_MANUAL: "mode_manual",
        }
        self._record_samples: list[dict[str, object]] = []
        self._record_started: float | None = None
        self._recording_active = False
        self._record_mode = report.MODE_MANUAL
        self._record_host = ""
        self._record_interval = 2
        self._run_started_monotonic: float | None = None
        self._click_monotonic: float | None = None
        self._path_generation = 0
        self._path_metrics: dict[str, object] = {}
        self._reset_path_metrics()
        self._run_click_router_s: float | None = None
        self._run_dns_resolve_s: float | None = None
        self._run_dns_ip: str | None = None
        self._run_wan_delta_sum = 0.0
        self._run_wan_delta_count = 0
        self._run_router_site_wan_ms: float | None = None
        self._record_requested_duration: float | None = None
        self._auto_stop_job: str | None = None
        self._run_ntp_successes = 0
        self._run_ntp_failures = 0
        self._report_meta: dict[str, object] | None = None
        self._report_samples: list[dict[str, object]] = []
        self._report_lan: dict | None = None
        self._layout_job: str | None = None
        self._scrollbar_visible = False
        self._body_window: int | None = None
        self._main_scroll_tag = "LatencyMainWindowScroll"
        self._layout_initialized = False
        self._path_clock_stacked = False
        self._path_panel_layout_mode = 2
        self._part_i_pips_below_clock = False
        self._report_win: ReportWindow | None = None

        self._total = 0
        self._success_count = 0
        self._stats_generation = 0
        self._latest: float | None = None
        self._latency_sum = 0.0
        self._minimum: float | None = None
        self._maximum: float | None = None
        self.chart_buffer: RingBuffer[
            tuple[float | None, float | None, float]
        ] = RingBuffer(capacity=120)
        self._chart_resize_job: str | None = None

        self._host_var = tk.StringVar(value="")
        self._shortcut_job: str | None = None
        self._interval_var = tk.StringVar(value="2")
        self._time_value_var = tk.StringVar(
            value=i18n.t("hko_sync_pending")
        )
        self._gateway_line_var = tk.StringVar(value="")
        self._gateway_rtt_line_var = tk.StringVar(value="")
        self._path_probe_title_var = tk.StringVar(value="")
        self._path_probe_average_var = tk.StringVar(value="")
        self._path_probe_average_unit_var = tk.StringVar(value="")
        self._path_clock_expression_var = tk.StringVar(value="")
        self._path_clock_result_var = tk.StringVar(value="")
        self._path_clock_readout_enabled = True
        self._verdict_var = tk.StringVar(value=i18n.t("verdict_pending"))
        self._hko_offset: float | None = None
        self._hko_sync_thread: threading.Thread | None = None
        self._hko_clock_requested = False
        self._scheduled_time_var = tk.StringVar(value="")
        self._scheduled_time_feedback_key = "scheduled_click_time_hint"
        self._scheduled_area_var = tk.StringVar(
            value=i18n.t("scheduled_click_no_area")
        )
        self._scheduled_status_var = tk.StringVar(
            value=i18n.t("scheduled_click_idle")
        )
        self._scheduled_status_key = "scheduled_click_idle"
        self._scheduled_status_error: str | None = None
        self._scheduled_area: RectangleArea | None = None
        self._scheduled_clicker: ScheduledClicker | None = None
        self._scheduled_cursor_indicator: (
            ScheduledCursorIndicator | None
        ) = None
        self._scheduled_click_generation = 0
        self._pending_scheduled_arm: (
            tuple[int, str, RectangleArea] | None
        ) = None
        self._area_picker: AreaPicker | None = None
        self._ntp_consecutive_failures = 0
        self._last_ntp_success_monotonic: float | None = None
        self._last_ntp_success_display: str | None = None
        self._ntp_last_error: str | None = None
        self._hko_tick_job: str | None = None
        self._status_var = tk.StringVar(value="")
        self._status_key = "status_ready"
        self._status_args: dict[str, object] = {}
        self._metric_vars: dict[str, tk.StringVar] = {}
        self.metric_labels: dict[str, ttk.Label] = {}
        self._metric_label_keys: dict[str, str] = {}
        self.metric_value_labels: dict[str, ttk.Label] = {}
        self._help_win: tk.Toplevel | None = None
        self._help_text: tk.Text | None = None
        self._help_close_button: ttk.Button | None = None
        self._empty_host_dialog: tk.Toplevel | None = None
        self._host_highlight_frame: tk.Frame | None = None

        self._build_widgets()
        self._bind_main_window_scrolling()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._poll_queue_job = self.root.after(200, self._poll_queue)
        self._gateway_discovery_job = self.root.after(
            100, self._start_gateway_discovery_after
        )
        self.retranslate_ui()
        self._fit_window_to_content(initial=True)
        self._layout_initialized = True
        self.root.deiconify()
        self.root.update_idletasks()
        self._sync_body_layout()
        self.root.update()
        self._sync_body_layout()
        self._fit_window_to_content(initial=True)

    def _build_widgets(self) -> None:
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=1)
        self._outer_frame = ttk.Frame(self.root, padding=2)
        self._outer_frame.grid(row=0, column=0, sticky="nsew")
        self._outer_frame.grid_rowconfigure(0, weight=1)
        self._outer_frame.grid_columnconfigure(0, weight=1)

        body = ttk.Frame(self._outer_frame)
        body.grid(row=0, column=0, sticky="nsew")
        body.grid_rowconfigure(0, weight=1)
        body.grid_columnconfigure(0, weight=1)
        self._body_canvas = tk.Canvas(
            body,
            borderwidth=0,
            highlightthickness=0,
            background="#f0f0f0",
        )
        self._body_canvas.grid(row=0, column=0, sticky="nsew")
        self._body_scrollbar = ttk.Scrollbar(
            body,
            orient="vertical",
            command=self._body_canvas.yview,
        )
        self._body_canvas.configure(yscrollcommand=self._body_scrollbar.set)
        self._body_canvas.bind("<Configure>", self._on_body_canvas_configure)
        self._body_frame = ttk.Frame(self._body_canvas, padding=2)
        self._body_window = self._body_canvas.create_window(
            0, 0, anchor="nw", window=self._body_frame
        )
        self._body_frame.bind(
            "<Configure>", self._schedule_body_layout_sync
        )
        content = self._body_frame

        header = ttk.Frame(content)
        header.pack(fill="x", pady=(0, 2))
        self.lang_button = ttk.Button(
            header,
            text="",
            style="Compact.TButton",
            command=self._toggle_language,
        )
        self.lang_button.pack(side="right")
        title_area = ttk.Frame(header)
        title_area.pack(side="left", fill="x", expand=True)
        self.title_label = ttk.Label(title_area, text="")
        self.title_label.pack(anchor="w")
        self.subtitle_label = ttk.Label(
            title_area,
            text=f"v{__version__} · {i18n.t('developer_name')}",
            foreground="#666666",
        )
        self.subtitle_label.pack(anchor="w")

        self.mode_row = ttk.Frame(content)
        self.mode_row.pack(fill="x", pady=(0, 2))
        self.part_i_label = ttk.Label(
            self.mode_row,
            text="",
            style="SectionHeading.TLabel",
        )
        self.part_i_label.pack(side="left")
        self.mode_buttons_frame = ttk.Frame(self.mode_row)
        self.mode_buttons_frame.pack(side="right")
        for mode in self._mode_label_keys:
            button = ttk.Radiobutton(
                self.mode_buttons_frame,
                text="",
                variable=self.mode_var,
                value=mode,
            )
            button.pack(side="left", padx=(10, 0))
            self._mode_buttons[mode] = button

        controls = ttk.Frame(content)
        controls.pack(fill="x", pady=(0, 2))
        controls.columnconfigure(1, weight=1)
        self.host_label = ttk.Label(controls, text="")
        self.host_label.grid(row=0, column=0, sticky="w")
        self._host_highlight_frame = tk.Frame(
            controls,
            padx=2,
            pady=2,
            background=HOST_IDLE_COLOR,
        )
        self._host_highlight_frame.grid(
            row=0, column=1, sticky="ew", padx=(4, 8)
        )
        self._host_entry = ttk.Combobox(
            self._host_highlight_frame,
            textvariable=self._host_var,
            values=tuple(HOST_SHORTCUTS),
            state="normal",
            takefocus=True,
            style="HostIdle.TCombobox",
        )
        self._host_entry.pack(fill="x")
        self._host_entry.bind(
            "<FocusIn>",
            lambda _event: self._set_host_active(True),
        )
        self._host_entry.bind("<FocusOut>", self._on_host_focus_out)
        self._host_entry.bind("<Button-1>", self._focus_host_entry)
        self._host_entry.bind("<KeyRelease>", self._on_host_key_release)
        self._host_entry.bind("<Return>", self._on_host_enter)
        self._host_entry.bind("<KP_Enter>", self._on_host_enter)
        self.interval_label = ttk.Label(controls, text="")
        self.interval_label.grid(row=0, column=2, sticky="w")
        self._interval_spinbox = ttk.Spinbox(
            controls,
            from_=2,
            to=10,
            increment=1,
            width=3,
            textvariable=self._interval_var,
        )
        self._interval_spinbox.grid(
            row=0, column=3, sticky="ew", padx=(4, 8)
        )

        self.metrics_frame = ttk.Frame(content)
        self.metrics_frame.pack(fill="x", pady=(0, 2))
        self.metrics_header_frame = ttk.Frame(self.metrics_frame)
        self.metrics_header_frame.pack(fill="x")
        pip_canvas_width = 150
        pip_canvas_height = 24
        pip_diameter = 5
        pip_gap = 8
        pip_group_width = pulse.PIP_COUNT * pip_diameter + (
            pulse.PIP_COUNT - 1
        ) * pip_gap
        pip_first_x = (pip_canvas_width - pip_group_width) / 2
        pip_y = (pip_canvas_height - pip_diameter) / 2
        self._pips_canvas = tk.Canvas(
            self.metrics_header_frame,
            width=pip_canvas_width,
            height=pip_canvas_height,
            background="#f0f0f0",
            borderwidth=0,
            highlightthickness=0,
        )
        self._pips_canvas.pack(side="right")
        for index in range(pulse.PIP_COUNT):
            pip_x = pip_first_x + index * (pip_diameter + pip_gap)
            self._pips_canvas.create_oval(
                pip_x,
                pip_y,
                pip_x + pip_diameter,
                pip_y + pip_diameter,
                fill=PIP_DEFAULT_COLOR,
                outline=PIP_DEFAULT_COLOR,
                tags=(f"pip{index}",),
            )
        time_panel = ttk.Frame(
            self.metrics_header_frame,
            style="ClockPanel.TFrame",
        )
        time_panel.pack(side="left")
        self.time_prefix_label = ttk.Label(
            time_panel, text="", style="ClockLabel.TLabel"
        )
        self.time_prefix_label.pack(side="left")
        self.time_value_label = ttk.Label(
            time_panel,
            textvariable=self._time_value_var,
            style="ClockValue.TLabel",
        )
        self.time_value_label.pack(side="left", padx=(4, 0))

        self.metrics_values_frame = ttk.Frame(self.metrics_frame)
        self.metrics_values_frame.pack(fill="x")
        metric_names = (
            ("metric_latest", "latest"),
            ("metric_minimum", "minimum"),
            ("metric_maximum", "maximum"),
            ("metric_loss_rate", "loss"),
            ("metric_probes", "probes"),
        )
        for index, (label_key, key) in enumerate(metric_names):
            row, column = divmod(index, 3)
            cell = ttk.Frame(self.metrics_values_frame)
            cell.grid(row=row, column=column, sticky="w", padx=4, pady=0)
            label_widget = ttk.Label(cell, text="")
            label_widget.pack(side="left")
            self.metric_labels[key] = label_widget
            self._metric_label_keys[key] = label_key
            value = tk.StringVar(value=self._initial_metric_value(key))
            self._metric_vars[key] = value
            value_widget = ttk.Label(
                cell,
                textvariable=value,
                width=13,
            )
            value_widget.pack(side="left", padx=(4, 0))
            self.metric_value_labels[key] = value_widget
        for column in range(3):
            self.metrics_values_frame.columnconfigure(column, weight=1)

        button_row = ttk.Frame(self.metrics_values_frame)
        button_row.grid(row=1, column=2, sticky="ew", padx=4)
        button_row.columnconfigure(1, weight=1)
        self.reset_button = ttk.Button(
            button_row, text="", command=self._reset
        )
        self.reset_button.grid(row=0, column=0, padx=(0, 8), sticky="ew")
        self.start_button = ttk.Button(
            button_row,
            text="",
            command=self._toggle_monitoring,
        )
        self.start_button.grid(row=0, column=1, sticky="ew")

        self.scheduled_click_separator = ttk.Separator(
            content, orient="horizontal"
        )
        self.scheduled_click_separator.pack(
            fill="x", pady=(6, 4)
        )
        self.scheduled_click_frame = ttk.LabelFrame(
            content,
            text="",
            style="SectionTitle.TLabelframe",
            padding=6,
        )
        self.scheduled_click_frame.pack(fill="x")
        self.scheduled_click_frame.columnconfigure(2, weight=1)
        self.scheduled_click_time_label = ttk.Label(
            self.scheduled_click_frame, text=""
        )
        self.scheduled_click_time_label.grid(
            row=0, column=0, sticky="w", padx=(0, 6)
        )
        validate_time_command = (
            self.root.register(self._validate_scheduled_time_edit),
            "%P",
            "%d",
        )
        reject_time_command = (
            self.root.register(self._reject_scheduled_time_edit),
        )
        self.scheduled_click_time_entry = ttk.Entry(
            self.scheduled_click_frame,
            textvariable=self._scheduled_time_var,
            width=14,
            validate="key",
            validatecommand=validate_time_command,
            invalidcommand=reject_time_command,
        )
        self.scheduled_click_time_entry.grid(
            row=0, column=1, sticky="w"
        )
        self.scheduled_click_time_entry.bind(
            "<KeyRelease>", self._on_scheduled_time_key_release
        )
        self.scheduled_click_time_hint = ttk.Label(
            self.scheduled_click_frame,
            text="",
            foreground="#666666",
            anchor="w",
        )
        self.scheduled_click_time_hint.grid(
            row=0, column=2, sticky="ew", padx=(6, 0)
        )
        self.scheduled_click_area_button = ttk.Button(
            self.scheduled_click_frame,
            text="",
            command=self._select_scheduled_area,
        )
        self.scheduled_click_area_button.grid(
            row=1, column=0, sticky="w", pady=(4, 0)
        )
        self.scheduled_click_area_label = ttk.Label(
            self.scheduled_click_frame,
            textvariable=self._scheduled_area_var,
            anchor="w",
        )
        self.scheduled_click_area_label.grid(
            row=1, column=1, columnspan=2, sticky="ew", pady=(4, 0)
        )
        self.scheduled_click_actions = ttk.Frame(
            self.scheduled_click_frame
        )
        self.scheduled_click_actions.grid(
            row=2, column=0, columnspan=3, sticky="ew", pady=(4, 0)
        )
        self.scheduled_click_arm_button = ttk.Button(
            self.scheduled_click_actions,
            text="",
            command=self._toggle_scheduled_click,
        )
        self.scheduled_click_arm_button.pack(side="left", padx=(0, 6))
        self.scheduled_click_test_button = ttk.Button(
            self.scheduled_click_actions,
            text="",
            command=self._test_scheduled_click,
            state="disabled",
        )
        self.scheduled_click_test_button.pack(side="left")
        self.scheduled_click_status_label = ttk.Label(
            self.scheduled_click_actions,
            textvariable=self._scheduled_status_var,
            anchor="w",
        )
        self.scheduled_click_status_label.pack(
            side="left", fill="x", expand=True, padx=(6, 0)
        )

        self.path_frame = ttk.LabelFrame(
            content,
            text="",
            style="SectionTitle.TLabelframe",
            padding=(4, 0),
        )
        self.path_frame.pack(fill="x", pady=(10, 0))
        self.path_frame.columnconfigure(0, weight=1)
        self.path_probe_title = ttk.Label(
            self.path_frame,
            textvariable=self._path_probe_title_var,
            anchor="w",
            font=self._ui_font(9, "bold"),
            wraplength=430,
        )
        self.path_probe_title.grid(row=0, column=0, sticky="ew", pady=(2, 0))
        self.path_body = ttk.Frame(self.path_frame)
        self.path_body.grid(row=1, column=0, sticky="ew")
        self.path_body.columnconfigure(0, minsize=304, weight=0)
        self.path_body.columnconfigure(1, minsize=240, weight=1)
        self.path_body.columnconfigure(2, minsize=320, weight=0)
        self.path_body.rowconfigure(0, weight=1)
        self.path_left = ttk.Frame(self.path_body)
        self.path_left.grid(row=0, column=0, sticky="nsew")
        self.path_left.columnconfigure(0, weight=1)
        self.path_left.rowconfigure(0, weight=1)
        path_probe_frame = ttk.Frame(self.path_left)
        path_probe_frame.grid(row=0, column=0, sticky="ew")
        path_probe_frame.columnconfigure(0, weight=1)
        self.path_probe_text = tk.Text(
            path_probe_frame,
            height=5,
            width=1,
            wrap="word",
            font=self._ui_font(9),
            background=PATH_PROBE_BACKGROUND,
            foreground=PATH_PROBE_FOREGROUND,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            padx=0,
            pady=0,
            takefocus=True,
            state="disabled",
        )
        self.path_probe_text.grid(row=0, column=0, sticky="ew")
        self.path_probe_scrollbar = ttk.Scrollbar(
            path_probe_frame,
            orient="vertical",
            command=self.path_probe_text.yview,
        )
        self.path_probe_scrollbar.grid(row=0, column=1, sticky="ns")
        self.path_probe_text.configure(
            yscrollcommand=self.path_probe_scrollbar.set
        )
        self.path_average_card = ttk.Frame(
            self.path_body,
            style="KpiCard.TFrame",
        )
        self.path_average_card.grid(
            row=0,
            column=1,
            sticky="ew",
            padx=(8, 0),
        )
        self.path_average_card.columnconfigure(1, weight=1)
        self._path_average_accent = tk.Frame(
            self.path_average_card,
            width=3,
            background=KPI_ACCENT_COLOR,
            borderwidth=0,
            highlightthickness=0,
        )
        self._path_average_accent.grid(
            row=0,
            column=0,
            rowspan=3,
            sticky="ns",
        )
        self.path_average_caption = ttk.Label(
            self.path_average_card,
            text="",
            anchor="w",
            style="KpiCaption.TLabel",
            wraplength=420,
        )
        self.path_average_caption.grid(
            row=0,
            column=1,
            columnspan=2,
            sticky="ew",
            padx=(8, 8),
            pady=(4, 0),
        )
        self.path_probe_average = ttk.Label(
            self.path_average_card,
            textvariable=self._path_probe_average_var,
            anchor="w",
            style="KpiValue.TLabel",
        )
        self.path_probe_average.grid(
            row=1,
            column=1,
            sticky="w",
            padx=(8, 0),
        )
        self.path_average_unit = ttk.Label(
            self.path_average_card,
            textvariable=self._path_probe_average_unit_var,
            anchor="sw",
            style="KpiUnit.TLabel",
        )
        self.path_average_unit.grid(
            row=1,
            column=2,
            sticky="sw",
            padx=(4, 8),
            pady=(0, 4),
        )
        self.path_average_flow = ttk.Label(
            self.path_average_card,
            text="",
            anchor="w",
            style="KpiFlow.TLabel",
            wraplength=420,
        )
        self.path_average_flow.grid(
            row=2,
            column=1,
            columnspan=2,
            sticky="ew",
            padx=(8, 8),
            pady=(0, 4),
        )
        self.path_clock_card = ttk.Frame(
            self.path_body,
            style="KpiCard.TFrame",
            padding=(10, 6),
        )
        self.path_clock_card.grid(
            row=0,
            column=2,
            sticky="nsew",
            padx=(8, 0),
        )
        self.path_clock_card.columnconfigure(0, weight=1)
        self.path_clock_expression = ttk.Label(
            self.path_clock_card,
            textvariable=self._path_clock_expression_var,
            anchor="w",
            style="KpiValue.TLabel",
            wraplength=440,
        )
        self.path_clock_expression.grid(
            row=1, column=0, sticky="ew"
        )
        self.path_clock_result = ttk.Label(
            self.path_clock_card,
            textvariable=self._path_clock_result_var,
            anchor="w",
            style="KpiValue.TLabel",
            wraplength=440,
        )
        self.path_clock_result.grid(row=2, column=0, sticky="ew")

        self.lan_frame = ttk.LabelFrame(
            content,
            text="",
            style="SectionTitle.TLabelframe",
            padding=(6, 1),
        )
        self.lan_frame.pack(fill="x", pady=(6, 2))
        self.lan_frame.columnconfigure(0, weight=1)
        self.gateway_line_label = ttk.Label(
            self.lan_frame,
            textvariable=self._gateway_line_var,
            anchor="w",
            font=self._ui_font(9),
        )
        self.gateway_line_label.grid(row=0, column=0, sticky="w")
        self.gateway_rtt_line_label = ttk.Label(
            self.lan_frame,
            textvariable=self._gateway_rtt_line_var,
            anchor="w",
            style="PulseOn.TLabel",
            font=self._ui_font(9, "bold"),
        )
        self.gateway_rtt_line_label.grid(row=1, column=0, sticky="w")
        self.verdict_label = ttk.Label(
            content,
            textvariable=self._verdict_var,
            anchor="w",
            font=self._ui_font(9),
            foreground="#666666",
        )
        self.verdict_label.pack(anchor="w", pady=(0, 1))

        self.chart_canvas = tk.Canvas(
            content,
            background="white",
            highlightthickness=1,
            highlightbackground="#cccccc",
            height=120,
        )
        self.chart_canvas.pack(fill="both", expand=True, pady=(0, 1))
        self.chart_canvas.bind("<Configure>", self._schedule_chart_redraw)

        footer = ttk.Frame(content)
        footer.pack(fill="x", pady=(0, 1))
        self.help_button = ttk.Button(
            footer,
            text="",
            width=6,
            style="Small.TButton",
            command=self._open_help,
        )
        self.help_button.pack(side="right")
        self.status_label = ttk.Label(
            self._outer_frame,
            textvariable=self._status_var,
            relief="sunken",
            anchor="w",
            padding=(4, 2),
        )
        self.status_label.grid(row=1, column=0, sticky="ew")

    def _bind_main_window_scrolling(self) -> None:
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.root.bind_class(
                self._main_scroll_tag,
                sequence,
                self._on_main_mousewheel,
            )
        pending = [self._body_frame]
        while pending:
            widget = pending.pop()
            bindtags = widget.bindtags()
            if self._main_scroll_tag not in bindtags:
                widget.bindtags((self._main_scroll_tag,) + bindtags)
            pending.extend(widget.winfo_children())

    def _on_main_mousewheel(self, event: tk.Event) -> str | None:
        if event.widget.winfo_toplevel() is not self.root:
            return None
        if event.num == 4:
            units = -1
        elif event.num == 5:
            units = 1
        elif sys.platform == "darwin":
            units = -1 if event.delta > 0 else 1
        else:
            units = -int(event.delta / 120)
        if units:
            if event.widget is self.path_probe_text:
                self.path_probe_text.yview_scroll(units, "units")
            else:
                self._body_canvas.yview_scroll(units, "units")
        return "break"

    def _on_body_canvas_configure(self, event: tk.Event) -> None:
        if self._body_window is not None:
            self._body_canvas.itemconfigure(
                self._body_window, width=max(1, event.width)
            )
        self._schedule_body_layout_sync()

    def _schedule_body_layout_sync(self, _event: object = None) -> None:
        if self._closing or self._layout_job is not None:
            return
        self._layout_job = self.root.after_idle(self._sync_body_layout)

    def _update_wraplengths(self, viewport_width: int) -> bool:
        if viewport_width < 100:
            return False
        part_i_pips_below_clock = viewport_width < 560
        if part_i_pips_below_clock != self._part_i_pips_below_clock:
            self._part_i_pips_below_clock = part_i_pips_below_clock
            self.time_prefix_label.master.pack_configure(
                side="top" if part_i_pips_below_clock else "left",
                anchor="w",
            )
            self._pips_canvas.pack_configure(
                side="bottom" if part_i_pips_below_clock else "right",
                anchor="w" if part_i_pips_below_clock else "e",
            )
        layout_mode = (
            2 if viewport_width >= 900 else 1 if viewport_width >= 760 else 0
        )
        if (
            self._layout_initialized
            and self.root.winfo_ismapped()
            and layout_mode != self._path_panel_layout_mode
        ):
            self._path_panel_layout_mode = layout_mode
            self._path_clock_stacked = layout_mode != 2
            if layout_mode == 2:
                self.path_body.columnconfigure(0, minsize=304, weight=0)
                self.path_body.columnconfigure(1, minsize=240, weight=1)
                self.path_body.columnconfigure(2, minsize=320, weight=0)
                self.path_left.grid_configure(
                    row=0, column=0, columnspan=1, sticky="nsew"
                )
                self.path_average_card.grid_configure(
                    row=0,
                    column=1,
                    columnspan=1,
                    sticky="nsew",
                    padx=(8, 0),
                    pady=0,
                )
                self.path_clock_card.grid_configure(
                    row=0,
                    column=2,
                    columnspan=1,
                    sticky="nsew",
                    padx=(8, 0),
                    pady=0,
                )
            elif layout_mode == 1:
                self.path_body.columnconfigure(0, minsize=304, weight=0)
                self.path_body.columnconfigure(1, minsize=240, weight=1)
                self.path_body.columnconfigure(2, minsize=0, weight=0)
                self.path_left.grid_configure(
                    row=0, column=0, columnspan=1, sticky="nsew"
                )
                self.path_average_card.grid_configure(
                    row=0,
                    column=1,
                    columnspan=1,
                    sticky="nsew",
                    padx=(8, 0),
                    pady=0,
                )
                self.path_clock_card.grid_configure(
                    row=1,
                    column=0,
                    columnspan=2,
                    sticky="ew",
                    padx=0,
                    pady=(6, 0),
                )
            else:
                self.path_body.columnconfigure(0, minsize=304, weight=0)
                self.path_body.columnconfigure(1, minsize=0, weight=1)
                self.path_body.columnconfigure(2, minsize=0, weight=0)
                self.path_left.grid_configure(
                    row=0,
                    column=0,
                    columnspan=1,
                    sticky="nsew",
                )
                self.path_average_card.grid_configure(
                    row=0,
                    column=1,
                    columnspan=1,
                    sticky="nsew",
                    padx=(8, 0),
                    pady=0,
                )
                self.path_clock_card.grid_configure(
                    row=1,
                    column=0,
                    columnspan=2,
                    sticky="ew",
                    padx=0,
                    pady=(6, 0),
                )
            return True
        width = max(1, viewport_width - 12)
        title_width = max(
            1,
            width - self.lang_button.winfo_reqwidth() - 8,
        )
        wrapped_widgets = [
            self.title_label,
            self.subtitle_label,
            self.status_label,
            self.gateway_line_label,
            self.gateway_rtt_line_label,
            self.time_prefix_label,
            self.time_value_label,
            self.scheduled_click_time_hint,
            self.scheduled_click_area_label,
            self.scheduled_click_status_label,
            self.verdict_label,
        ]
        for widget in wrapped_widgets:
            wraplength = (
                title_width
                if widget in (self.title_label, self.subtitle_label)
                else width
            )
            if int(widget.cget("wraplength") or 0) != wraplength:
                widget.configure(wraplength=wraplength)
        if viewport_width < 760:
            clock_width = width - (
                0
                if self._part_i_pips_below_clock
                else self._pips_canvas.winfo_reqwidth()
            )
            clock_prefix_wrap = max(
                1,
                clock_width - self.time_value_label.winfo_reqwidth() - 4,
            )
            if int(self.time_prefix_label.cget("wraplength") or 0) != (
                clock_prefix_wrap
            ):
                self.time_prefix_label.configure(
                    wraplength=clock_prefix_wrap
                )
        path_width = self.path_frame.winfo_width()
        if path_width >= 100:
            path_wrap = max(1, path_width - 12)
            if int(self.path_probe_title.cget("wraplength") or 0) != (
                path_wrap
            ):
                self.path_probe_title.configure(wraplength=path_wrap)

        average_width = self.path_average_card.winfo_width()
        if average_width >= 100:
            card_wrap = max(1, average_width - 24)
            for label in (
                self.path_average_caption,
                self.path_average_flow,
            ):
                if int(label.cget("wraplength") or 0) != card_wrap:
                    label.configure(wraplength=card_wrap)
        if self._path_clock_stacked:
            clock_wrap = max(1, self.path_body.winfo_width() - 20)
        else:
            clock_wrap = min(
                440,
                max(1, self.path_clock_card.winfo_width() - 20),
            )
        for label in (
            self.path_clock_expression,
            self.path_clock_result,
        ):
            if int(label.cget("wraplength") or 0) != clock_wrap:
                label.configure(wraplength=clock_wrap)
        return False

    def _sync_body_layout(self) -> None:
        self._layout_job = None
        if self._closing or not self.root.winfo_exists():
            return
        canvas = self._body_canvas
        viewport_width = max(1, canvas.winfo_width())
        viewport_height = max(1, canvas.winfo_height())
        if self._update_wraplengths(viewport_width):
            self._schedule_body_layout_sync()
            return
        self._body_frame.update_idletasks()
        self._body_frame.update_idletasks()
        requested_height = self._body_frame.winfo_reqheight()
        needs_scrollbar = requested_height > viewport_height + 1
        if needs_scrollbar != self._scrollbar_visible:
            self._scrollbar_visible = needs_scrollbar
            if needs_scrollbar:
                self._body_scrollbar.grid(
                    row=0, column=1, sticky="ns"
                )
            else:
                self._body_scrollbar.grid_remove()
        window_width = max(1, canvas.winfo_width())
        window_height = max(viewport_height, requested_height)
        if self._body_window is not None:
            canvas.itemconfigure(
                self._body_window,
                width=window_width,
                height=window_height,
            )
        canvas.configure(
            scrollregion=(0, 0, window_width, window_height)
        )
        self._update_minimum_size()

    def _screen_usable_size(self) -> tuple[int, int]:
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        maximum_width, maximum_height = self.root.wm_maxsize()
        return (
            max(1, min(maximum_width, screen_width - 20)),
            max(1, min(maximum_height, screen_height - 80)),
        )

    def _required_content_size(self) -> tuple[int, int]:
        self.root.update_idletasks()
        content_width = max(
            self._body_frame.winfo_reqwidth(),
            self.status_label.winfo_reqwidth(),
        )
        width = (
            content_width
            + self._body_scrollbar.winfo_reqwidth()
            + 4
        )
        height = (
            self._body_frame.winfo_reqheight()
            + self.status_label.winfo_reqheight()
            + 4
        )
        return width, height

    def _update_minimum_size(self) -> None:
        usable_width, usable_height = self._screen_usable_size()
        minimum_width = min(320, usable_width)
        minimum_height = min(
            self.status_label.winfo_reqheight() + 124,
            usable_height,
        )
        self.root.minsize(minimum_width, minimum_height)

    def _fit_window_to_content(self, initial: bool = False) -> None:
        if self._closing:
            return
        self.root.update_idletasks()
        usable_width, usable_height = self._screen_usable_size()
        required_width, required_height = self._required_content_size()
        current_width = self.root.winfo_width()
        current_height = self.root.winfo_height()
        target_width = min(
            usable_width,
            required_width if initial else max(current_width, required_width),
        )
        target_height = min(
            usable_height,
            required_height
            if initial
            else max(current_height, required_height),
        )
        self._update_minimum_size()
        x = max(0, (self.root.winfo_screenwidth() - target_width) // 2)
        y = max(
            0,
            (self.root.winfo_screenheight() - 80 - target_height) // 2,
        )
        self.root.geometry(
            f"{target_width}x{target_height}+{x}+{y}"
        )
        self.root.update_idletasks()

    def _ui_font_family(self, prefer_cjk: bool = False) -> str:
        if prefer_cjk or i18n.get_language() == "zh_HK":
            try:
                available = set(tkfont.families(self.root))
            except tk.TclError:
                available = set()
            for candidate in (
                "PingFang HK",
                "Heiti TC",
                "Microsoft JhengHei",
            ):
                if candidate in available:
                    return candidate
        return "TkDefaultFont"

    def _ui_font(
        self, size: int = 10, weight: str = "normal"
    ) -> tuple[str, int, str]:
        return self._ui_font_family(), size, weight

    def _apply_ui_fonts(self) -> None:
        style = ttk.Style(self.root)
        font = self._ui_font()
        for style_name in (
            "TLabel",
            "TButton",
            "TLabelframe.Label",
            "TEntry",
            "TSpinbox",
        ):
            style.configure(style_name, font=font)
        section_title_font = self._ui_font(10, "bold")
        style.configure(
            "SectionTitle.TLabelframe",
            background="#f0f0f0",
            foreground="#202020",
        )
        style.configure(
            "SectionTitle.TLabelframe.Label",
            background="#f0f0f0",
            foreground="#202020",
            font=section_title_font,
        )
        style.configure(
            "SectionHeading.TLabel",
            background="#f0f0f0",
            foreground="#202020",
            font=section_title_font,
        )
        style.configure("KpiCard.TFrame", background=KPI_CARD_BACKGROUND)
        style.configure(
            "KpiValue.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_VALUE_COLOR,
            font=self._ui_font(24, "bold"),
        )
        style.configure(
            "KpiUnit.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_UNIT_COLOR,
            font=self._ui_font(10),
        )
        style.configure(
            "KpiCaption.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_CAPTION_COLOR,
            font=self._ui_font(9),
        )
        style.configure(
            "KpiFlow.TLabel",
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_FLOW_COLOR,
            font=self._ui_font(8),
        )
        clock_font = self._ui_font(10, "bold")
        style.configure("ClockLabel.TLabel", font=clock_font)
        style.configure(
            "ClockValue.TLabel",
            font=clock_font,
            background=KPI_CARD_BACKGROUND,
            foreground=KPI_VALUE_COLOR,
        )
        style.configure(
            "Small.TButton", font=self._ui_font(9), padding=(6, 2)
        )
        style.configure(
            "Compact.TButton", font=self._ui_font(9), padding=(4, 1)
        )
        style.configure("PulseOn.TLabel", foreground=PULSE_ON_COLOR)
        style.configure("PulseOff.TLabel", foreground=PULSE_OFF_COLOR)
        self.title_label.configure(font=self._ui_font(14, "bold"))
        self.subtitle_label.configure(
            font=(self._ui_font_family(prefer_cjk=True), 9),
            foreground="#666666",
        )
        self.verdict_label.configure(font=self._ui_font(9))
        self.gateway_rtt_line_label.configure(
            font=self._ui_font(9, "bold")
        )
        if hasattr(self, "path_probe_title"):
            self.path_probe_title.configure(font=self._ui_font(9, "bold"))
            self.path_probe_text.configure(font=self._ui_font(9))

    def _apply_flash_style(self) -> None:
        style = "PulseOn.TLabel" if self._flash_on else "PulseOff.TLabel"
        self.gateway_rtt_line_label.configure(style=style)

    def _start_animations(self) -> None:
        if not self._running.is_set():
            return
        if self._flash_job is None:
            self._flash_on = True
            self._apply_flash_style()
            self._flash_job = self.root.after(
                pulse.FLASH_MS, self._flash_tick
            )
        if self._pips_job is None:
            self._pip_step = 0
            self._pip_tick()

    def _flash_tick(self) -> None:
        self._flash_job = None
        if not self._running.is_set():
            self._flash_on = True
            self._apply_flash_style()
            return
        self._flash_on = pulse.next_flash_state(self._flash_on)
        self._apply_flash_style()
        if self._running.is_set():
            self._flash_job = self.root.after(
                pulse.FLASH_MS, self._flash_tick
            )

    def _pip_tick(self) -> None:
        self._pips_job = None
        if not self._running.is_set():
            self._pip_step = 0
            self._reset_pips()
            return
        states = pulse.pip_states(self._pip_step)
        for index, active in enumerate(states):
            self._pips_canvas.itemconfig(
                f"pip{index}",
                fill=PIP_ACTIVE_COLOR if active else PIP_DEFAULT_COLOR,
            )
        self._pip_step += 1
        if self._running.is_set():
            self._pips_job = self.root.after(
                pulse.PIP_STEP_MS, self._pip_tick
            )

    def _reset_pips(self) -> None:
        for index in range(pulse.PIP_COUNT):
            self._pips_canvas.itemconfig(
                f"pip{index}", fill=PIP_DEFAULT_COLOR
            )

    def _cancel_animations(self) -> None:
        if self._flash_job is not None:
            # A surviving callback could fire into a destroyed label.
            self.root.after_cancel(self._flash_job)
            self._flash_job = None
        if self._pips_job is not None:
            # A surviving callback could fire into a destroyed canvas.
            self.root.after_cancel(self._pips_job)
            self._pips_job = None
        self._flash_on = True
        self._apply_flash_style()
        self._pip_step = 0
        self._reset_pips()

    def retranslate_ui(self) -> None:
        """Refresh translated widget text without replacing metric values."""
        self.root.title(i18n.t("app_title"))
        self.title_label.configure(text=i18n.t("app_title"))
        self.subtitle_label.configure(
            text=f"v{__version__} · {i18n.t('developer_name')}"
        )
        self.host_label.configure(text=i18n.t("host_label"))
        self.interval_label.configure(text=i18n.t("interval_label"))
        if hasattr(self, "part_i_label"):
            self.part_i_label.configure(text=i18n.t("part_i_title"))
        for mode, button in self._mode_buttons.items():
            button.configure(text=i18n.t(self._mode_label_keys[mode]))
        self.lan_frame.configure(text=i18n.t("lan_panel_title"))
        self._refresh_local_network_panel()
        self._refresh_path_panel(recompute=False, rebuild_history=True)
        self.path_average_caption.configure(
            text=i18n.t("path_average_caption")
        )
        self.path_average_flow.configure(text=i18n.t("path_average_flow"))
        self._render_assessment()
        self.reset_button.configure(text=i18n.t("reset_button"))
        self.help_button.configure(text=i18n.t("help"))
        self.lang_button.configure(
            text=i18n.t(
                "lang_btn_to_zh"
                if i18n.get_language() == "en"
                else "lang_btn_to_en"
            )
        )
        if hasattr(self, "scheduled_click_frame"):
            self.scheduled_click_frame.configure(
                text=i18n.t("scheduled_click_title")
            )
            self.scheduled_click_time_label.configure(
                text=i18n.t("scheduled_click_preset_time")
            )
            self._update_scheduled_time_feedback()
            self._refresh_scheduled_area_button()
            self._refresh_scheduled_arm_button()
            self.scheduled_click_test_button.configure(
                text=i18n.t("scheduled_click_test")
            )
            self._refresh_scheduled_area_label()
            self._render_scheduled_click_status()
        for key, label in self.metric_labels.items():
            label.configure(text=i18n.t(self._metric_label_keys[key]))
        self.time_prefix_label.configure(text=i18n.t("hko_time_prefix"))
        self._refresh_hko_clock_display(update_timestamp=False)
        if self._status_key == "ntp_status":
            self._render_ntp_status()
        else:
            self._render_status()

        if self._stopping:
            button_key = "stopping_button"
        elif self._running.is_set():
            button_key = "stop_button"
        else:
            button_key = "start_button"
        self.start_button.configure(text=i18n.t(button_key))
        self._refresh_open_help()
        if self._report_win is not None:
            self._report_win.retranslate()
        self._apply_ui_fonts()
        self._redraw_chart()
        if hasattr(self, "_body_frame"):
            self._schedule_body_layout_sync()
        if getattr(self, "_layout_initialized", False):
            self._fit_window_to_content()

    def _toggle_language(self) -> None:
        new_language = "zh_HK" if i18n.get_language() == "en" else "en"
        i18n.set_language(new_language)
        self.retranslate_ui()

    def _select_scheduled_area(self) -> None:
        picker = self._area_picker
        if picker is not None:
            try:
                if picker.winfo_exists():
                    picker.cancel()
                    return
            except tk.TclError:
                pass
            self._area_picker = None

        self._cancel_scheduled_click(update_status=False)
        self._scheduled_area = None
        self._refresh_scheduled_area_label()
        self._set_scheduled_click_status("scheduled_click_idle")
        self._area_picker = AreaPicker(
            self.root,
            self._on_scheduled_area_selected,
            self._on_scheduled_area_cancelled,
        )
        self._refresh_scheduled_area_button()

    def _on_scheduled_area_selected(
        self, coordinates: tuple[int, int, int, int]
    ) -> None:
        self._area_picker = None
        if self._closing:
            return
        self._scheduled_area = RectangleArea(*coordinates)
        self._refresh_scheduled_area_label()
        self._refresh_scheduled_area_button()
        self._set_scheduled_click_status("scheduled_click_idle")

    def _on_scheduled_area_cancelled(self) -> None:
        self._area_picker = None
        self._scheduled_area = None
        self._refresh_scheduled_area_label()
        self._refresh_scheduled_area_button()
        if not self._closing:
            self._set_scheduled_click_status("scheduled_click_idle")

    def _refresh_scheduled_area_label(self) -> None:
        area = self._scheduled_area
        if area is None:
            text = i18n.t("scheduled_click_no_area")
        else:
            text = f"({area.x1}, {area.y1}) - ({area.x2}, {area.y2})"
        self._scheduled_area_var.set(text)

    def _refresh_scheduled_area_button(self) -> None:
        key = (
            "scheduled_click_cancel"
            if self._area_picker is not None
            else "scheduled_click_select_area"
        )
        self.scheduled_click_area_button.configure(text=i18n.t(key))
        self._refresh_scheduled_test_button()

    def _refresh_scheduled_test_button(self) -> None:
        button = getattr(self, "scheduled_click_test_button", None)
        if button is None:
            return
        enabled = (
            self._scheduled_area is not None
            and self._scheduled_status_key
            not in ("scheduled_click_armed", "scheduled_click_syncing")
            and self._area_picker is None
        )
        button.configure(state="normal" if enabled else "disabled")

    def _scheduled_click_active(self) -> bool:
        return bool(
            self._hko_clock_requested
            or self._pending_scheduled_arm is not None
            or self._scheduled_clicker is not None
        )

    def _refresh_scheduled_arm_button(self) -> None:
        button = getattr(self, "scheduled_click_arm_button", None)
        if button is None:
            return
        active = self._scheduled_click_active()
        key = "stop_button" if active else "scheduled_click_arm"
        button.configure(text=i18n.t(key))
        time_entry = getattr(self, "scheduled_click_time_entry", None)
        if time_entry is not None:
            time_entry.configure(
                state="disabled" if active else "normal"
            )
        self._refresh_scheduled_test_button()

    def _validate_scheduled_time_edit(
        self, proposed_value: str, action: str
    ) -> bool:
        if action == "0":
            return True
        return is_valid_preset_time_prefix(proposed_value)

    def _reject_scheduled_time_edit(self) -> None:
        self._set_scheduled_time_feedback("scheduled_click_time_invalid")

    def _on_scheduled_time_key_release(
        self, _event: tk.Event | None = None
    ) -> None:
        self._update_scheduled_time_feedback()

    def _update_scheduled_time_feedback(self) -> None:
        value = self._scheduled_time_var.get()
        if not value:
            key = "scheduled_click_time_hint"
        elif is_valid_preset_time_format(value):
            key = "scheduled_click_time_valid"
        elif is_valid_preset_time_prefix(value):
            key = "scheduled_click_time_incomplete"
        else:
            key = "scheduled_click_time_invalid"
        self._set_scheduled_time_feedback(key)

    def _set_scheduled_time_feedback(self, key: str) -> None:
        self._scheduled_time_feedback_key = key
        label = getattr(self, "scheduled_click_time_hint", None)
        if label is None:
            return
        colors = {
            "scheduled_click_time_hint": "#666666",
            "scheduled_click_time_incomplete": "#9A6700",
            "scheduled_click_time_invalid": "#B00020",
            "scheduled_click_time_valid": "#008000",
        }
        label.configure(
            text=i18n.t(key),
            foreground=colors[key],
        )

    def _toggle_scheduled_click(self) -> None:
        if self._scheduled_click_active():
            self._cancel_scheduled_click(update_status=False)
            self._hko_clock_requested = False
            if not self._running.is_set() and self._hko_tick_job is not None:
                self.root.after_cancel(self._hko_tick_job)
                self._hko_tick_job = None
            self._set_scheduled_click_status("scheduled_click_idle")
            self._path_clock_readout_enabled = self._running.is_set()
            self._refresh_path_clock_panel()
            return

        if not is_valid_preset_time_format(
            self._scheduled_time_var.get()
        ):
            self._arm_scheduled_click()
            return
        self._arm_scheduled_click()

    def _test_scheduled_click(self) -> None:
        area = self._scheduled_area
        if area is None:
            self._set_scheduled_click_status("scheduled_click_no_area")
            return
        if self._scheduled_clicker is not None:
            return
        try:
            move_and_click(*area.center())
        except Exception as error:
            self._set_scheduled_click_status(
                "scheduled_click_error", str(error)
            )
        else:
            self._set_scheduled_click_status("scheduled_click_tested")

    def _set_scheduled_click_status(
        self, key: str, error: str | None = None
    ) -> None:
        self._scheduled_status_key = key
        self._scheduled_status_error = error
        self._render_scheduled_click_status()
        self._refresh_scheduled_arm_button()
        self._refresh_scheduled_test_button()

    def _render_scheduled_click_status(self) -> None:
        text = i18n.t(self._scheduled_status_key)
        error = getattr(self, "_scheduled_status_error", None)
        if error is not None:
            text = text.format(error=error)
        self._scheduled_status_var.set(text)

    def _start_hko_sync(self) -> None:
        thread = self._hko_sync_thread
        if thread is not None and thread.is_alive():
            return

        def sync_clock() -> None:
            try:
                result, error = monitor.sync_hko_offset_with_error()
            except Exception as exception:
                result, error = None, str(exception) or type(exception).__name__
            offset, tx = (None, None) if result is None else result
            self._results.put(
                {
                    "type": "hko_sync",
                    "offset": offset,
                    "tx": tx,
                    "error": error,
                }
            )

        self._hko_sync_thread = threading.Thread(
            target=sync_clock,
            name="hko-clock-sync",
            daemon=True,
        )
        self._hko_sync_thread.start()

    def _arm_scheduled_click(self) -> None:
        preset = self._scheduled_time_var.get()
        if not is_valid_preset_time_format(preset):
            if not preset or is_valid_preset_time_prefix(preset):
                self._set_scheduled_time_feedback(
                    "scheduled_click_time_incomplete"
                )
            else:
                self._set_scheduled_time_feedback(
                    "scheduled_click_time_invalid"
                )
            return

        self._cancel_scheduled_click(update_status=False)
        area = self._scheduled_area
        if area is None:
            self._set_scheduled_click_status("scheduled_click_no_area")
            return

        try:
            self._start_scheduled_cursor_indicator()
        except tk.TclError as error:
            self._stop_scheduled_cursor_indicator()
            self._set_scheduled_click_status(
                "scheduled_click_error", str(error)
            )
            return

        self._path_clock_readout_enabled = False
        self._hko_clock_requested = True
        self._refresh_path_clock_panel()
        self._refresh_scheduled_arm_button()
        if self._hko_tick_job is None:
            self._tick_hko_clock()

        generation = self._scheduled_click_generation
        if self._hko_offset is None:
            self._pending_scheduled_arm = (generation, preset, area)
            self._set_scheduled_click_status("scheduled_click_syncing")
            self._start_hko_sync()
            return

        self._complete_scheduled_click_arm(generation, preset, area)

    def _complete_scheduled_click_arm(
        self,
        generation: int,
        preset: str,
        area: RectangleArea,
    ) -> None:
        if generation != self._scheduled_click_generation or self._closing:
            return
        offset = self._hko_offset
        if offset is None:
            self._set_scheduled_click_status(
                "scheduled_click_hko_not_synced"
            )
            return
        if not is_valid_preset_time_format(preset):
            self._pending_scheduled_arm = None
            self._hko_clock_requested = False
            self._stop_scheduled_cursor_indicator()
            if not self._running.is_set() and self._hko_tick_job is not None:
                self.root.after_cancel(self._hko_tick_job)
                self._hko_tick_job = None
            self._update_scheduled_time_feedback()
            self._set_scheduled_click_status(
                "scheduled_click_invalid_time"
            )
            return
        try:
            target_dt = parse_preset_time(
                preset,
                monitor.hko_now(offset),
            )
        except ValueError:
            self._stop_scheduled_cursor_indicator()
            self._set_scheduled_click_status(
                "scheduled_click_invalid_time"
            )
            return

        clicker = ScheduledClicker(
            offset,
            on_triggered=lambda: self._results.put(
                {
                    "type": "scheduled_click_triggered",
                    "generation": generation,
                }
            ),
            on_error=lambda error: self._results.put(
                {
                    "type": "scheduled_click_error",
                    "generation": generation,
                    "error": str(error),
                }
            ),
        )
        self._scheduled_clicker = clicker
        try:
            clicker.arm(target_dt, area)
        except Exception as error:
            self._scheduled_clicker = None
            self._stop_scheduled_cursor_indicator()
            self._set_scheduled_click_status(
                "scheduled_click_error", str(error)
            )
            return
        self._set_scheduled_click_status("scheduled_click_armed")

    def _cancel_scheduled_click(self, update_status: bool = True) -> None:
        self._stop_scheduled_cursor_indicator()
        clicker = getattr(self, "_scheduled_clicker", None)
        self._scheduled_clicker = None
        self._pending_scheduled_arm = None
        self._scheduled_click_generation = (
            getattr(self, "_scheduled_click_generation", 0) + 1
        )
        if clicker is not None:
            clicker.cancel()
        self._refresh_scheduled_arm_button()
        if update_status:
            self._set_scheduled_click_status("scheduled_click_idle")

    def _start_scheduled_cursor_indicator(self) -> None:
        indicator = getattr(self, "_scheduled_cursor_indicator", None)
        if indicator is None:
            indicator = ScheduledCursorIndicator(self.root)
            self._scheduled_cursor_indicator = indicator
        indicator.start()

    def _stop_scheduled_cursor_indicator(self) -> None:
        indicator = getattr(self, "_scheduled_cursor_indicator", None)
        if indicator is not None:
            indicator.stop()

    def _destroy_scheduled_cursor_indicator(self) -> None:
        indicator = getattr(self, "_scheduled_cursor_indicator", None)
        if indicator is not None:
            indicator.destroy()
            self._scheduled_cursor_indicator = None

    def _focus_host_entry(self, _event: object = None) -> None:
        self._host_entry.focus_set()

    def _set_host_active(self, active: bool) -> None:
        color = HOST_ACTIVE_COLOR if active else HOST_IDLE_COLOR
        widget_class = self._host_entry.winfo_class()
        if widget_class in ("TEntry", "TCombobox"):
            style_state = "Active" if active else "Idle"
            self._host_entry.configure(
                style=f"Host{style_state}.{widget_class}"
            )
            if self._host_highlight_frame is not None:
                self._host_highlight_frame.configure(background=color)
        elif widget_class == "Entry":
            self._host_entry.configure(
                background=color,
                highlightthickness=2,
                highlightbackground=color,
                highlightcolor=color,
            )
        else:
            raise TypeError(
                f"Unsupported Host widget class: {widget_class}"
            )

    def _on_host_focus_out(self, _event: object = None) -> None:
        # Keep the active color: disabling the Host on Start triggers FocusOut.
        self._cancel_shortcut_job()
        self._maybe_expand_shortcut()

    def _on_host_key_release(self, _event: object = None) -> None:
        self._cancel_shortcut_job()
        self._shortcut_job = self.root.after(
            400, self._maybe_expand_shortcut
        )

    def _on_host_enter(self, _event: object = None) -> None:
        self._cancel_shortcut_job()
        self._maybe_expand_shortcut()

    def _cancel_shortcut_job(self) -> None:
        job_id = self._shortcut_job
        self._shortcut_job = None
        if job_id is not None:
            self.root.after_cancel(job_id)

    def _maybe_expand_shortcut(self) -> None:
        self._shortcut_job = None
        if self._host_var.get().strip() == "1":
            self._host_var.set("SmartPlay")
            self._host_entry.icursor("end")

    def _refresh_local_network_panel(self) -> None:
        self._gateway_line_var.set(
            format_gateway_line(
                self._gateway_ip,
                self._router_info,
                i18n.t,
            )
        )
        self._gateway_rtt_line_var.set(
            format_gateway_rtt_line(self._gateway_rtt, i18n.t)
        )

    def _format_path_ms(self, value: object) -> str | None:
        formatted = pathmetrics.format_ms(value, digits=1)
        if formatted is None:
            return None
        number = formatted[:-3] if formatted.endswith(" ms") else formatted
        return i18n.t("path_ms_format").format(
            value=number,
            unit=i18n.t("report_ms_unit"),
        )

    def _format_path_component(self, value: object) -> str | None:
        formatted = self._format_path_ms(value)
        if formatted is None:
            return None
        unit = i18n.t("report_ms_unit")
        return (
            formatted[: -len(unit)].rstrip()
            if formatted.endswith(unit)
            else formatted
        )

    def _update_click_to_server_estimate(self) -> None:
        metrics = self._path_metrics
        metrics.update(
            click_to_server_ms=None,
            click_to_server_dns_ms=None,
            click_to_server_path_ms=None,
            click_to_server_status="pending",
        )
        if not metrics.get("run_started") or not metrics.get("dns_received"):
            return

        dns_ms = metrics.get("dns_ms")
        if (
            self._format_path_ms(dns_ms) is None
            or pathmetrics.format_ip(metrics.get("dns_ip")) is None
        ):
            metrics["click_to_server_status"] = "unavailable"
            return

        site_rtt_ms = metrics.get("latest_site_rtt_ms")
        if site_rtt_ms is None:
            return
        path_ms = pathmetrics.one_way_estimate(site_rtt_ms)
        total_ms = pathmetrics.click_to_server_one_way_ms(
            dns_ms,
            site_rtt_ms,
        )
        if path_ms is None or total_ms is None:
            metrics["click_to_server_status"] = "unavailable"
            return

        dns_value = float(dns_ms)
        metrics.update(
            click_to_server_ms=total_ms,
            click_to_server_dns_ms=dns_value,
            click_to_server_path_ms=path_ms,
            click_to_server_status="available",
        )

    def _set_path_wan(
        self,
        site_rtt_ms: object,
        router_rtt_ms: object,
        source: str | None,
        monotonic_value: object,
    ) -> None:
        result = pathmetrics.compute_wan_rtt(
            site_rtt_ms
            if isinstance(site_rtt_ms, (int, float))
            else None,
            router_rtt_ms
            if isinstance(router_rtt_ms, (int, float))
            else None,
        )
        self._path_metrics.update(
            wan_ms=result["wan_ms"],
            wan_clamped=result["clamped"],
            wan_available=result["available"],
            wan_source=source if result["available"] else None,
            wan_estimated=(
                bool(result["clamped"]) or source == "icmp"
                if result["available"]
                else False
            ),
            wan_monotonic=(
                float(monotonic_value)
                if isinstance(monotonic_value, (int, float))
                and math.isfinite(float(monotonic_value))
                else None
            ),
        )

    def _use_path_icmp_fallback(self) -> None:
        if (
            self._gateway_rtt is None
            or not self._path_metrics.get("icmp_rtt_received")
            or self._path_metrics.get("router_probe_rtt_ms") is not None
        ):
            return
        self._set_path_wan(
            self._path_metrics.get("latest_site_rtt_ms"),
            self._gateway_rtt.get("avg"),
            "icmp",
            self._path_metrics.get("icmp_rtt_monotonic"),
        )

    def _refresh_path_panel(
        self,
        *,
        recompute: bool = True,
        rebuild_history: bool = False,
    ) -> None:
        if not hasattr(self, "path_frame"):
            return
        if recompute:
            self._update_click_to_server_estimate()
        self.path_frame.configure(text=i18n.t("path_panel_title"))
        self._refresh_probe_path_summary()
        if rebuild_history:
            self._rebuild_probe_path_text()

    def _refresh_probe_path_summary(self) -> None:
        self._path_probe_title_var.set(
            i18n.t("path_probe_title").format(count=self._probe_path_count)
        )
        formatted_average = pathmetrics.format_ms(
            self._path_average_1way_ms,
            digits=1,
        )
        if formatted_average is None:
            self._path_probe_average_var.set(i18n.t("path_pending"))
            self._path_probe_average_unit_var.set("")
            self.path_average_unit.grid_remove()
            self._refresh_path_clock_panel()
            return

        self._path_probe_average_var.set(
            formatted_average.removesuffix(" ms")
        )
        self._path_probe_average_unit_var.set(
            i18n.t("path_average_unit")
        )
        self.path_average_unit.grid()
        self._refresh_path_clock_panel()

    def _current_utc_datetime(self) -> datetime:
        if self._hko_offset is not None:
            return hko_now(self._hko_offset).astimezone(timezone.utc)
        return datetime.now(timezone.utc)

    def _refresh_path_clock_panel(self) -> None:
        if self._hko_clock_requested:
            current_value = self._time_value_var.get()
            _, separator, hko_time = current_value.partition(" ")
            clock_value = (
                hko_time
                if self._hko_offset is not None
                and separator
                and len(hko_time) == 12
                else ""
            )
            expression = getattr(self, "path_clock_expression", None)
            result = getattr(self, "path_clock_result", None)
            if expression is not None:
                expression.grid_remove()
            if result is not None:
                result.configure(style="KpiValue.TLabel")
                result.grid()
            self._path_clock_expression_var.set("")
            self._path_clock_result_var.set(clock_value)
            return

        expression = getattr(self, "path_clock_expression", None)
        result = getattr(self, "path_clock_result", None)
        if expression is not None:
            expression.grid()
        if result is not None:
            result.configure(style="KpiValue.TLabel")
            result.grid()

        if not self._path_clock_readout_enabled:
            self._path_clock_expression_var.set("")
            self._path_clock_result_var.set("")
            return
        average = self._path_average_1way_ms
        formatted_average = pathmetrics.format_ms(average, digits=1)
        if average is None or formatted_average is None:
            pending = i18n.t("path_pending")
            self._path_clock_expression_var.set(pending)
            self._path_clock_result_var.set(pending)
            return

        now = self._current_utc_datetime()
        localized_average = i18n.t("path_probe_ms_value").format(
            value=formatted_average[:-3]
        )
        self._path_clock_expression_var.set(
            f"{monitor.format_clock_ms(now)} - {localized_average}"
        )
        self._path_clock_result_var.set(
            monitor.format_clock_ms(
                monitor.subtract_milliseconds(now, average)
            )
        )

    def _refresh_hko_clock_display(
        self, *, update_timestamp: bool = True
    ) -> None:
        if self._hko_offset is None:
            pending = i18n.t("hko_sync_pending")
            if update_timestamp:
                self._time_value_var.set(pending)
            return

        now = hko_now(self._hko_offset)
        if update_timestamp:
            self._time_value_var.set(format_timestamp_ms(now))

    def _format_probe_path_entry(self, probe: dict[str, object]) -> str:
        if probe.get("failed"):
            value = i18n.t("path_probe_failed_marker")
        elif probe.get("status") != "ok":
            value = i18n.t("path_unavailable")
        else:
            formatted = pathmetrics.format_ms(
                probe.get("value_ms"),
                digits=1,
            )
            value = (
                i18n.t("path_probe_ms_value").format(
                    value=formatted[:-3]
                )
                if formatted is not None
                else i18n.t("path_unavailable")
            )
        return i18n.t("path_probe_line").format(
            number=probe["index"],
            value=value,
        )

    def _rebuild_probe_path_text(self) -> None:
        if not hasattr(self, "path_probe_title"):
            return
        lines = [
            self._format_probe_path_entry(probe)
            for probe in self._probe_path_history
        ]
        if not lines:
            lines.append(i18n.t("path_probe_empty"))
        self.path_probe_text.configure(state="normal")
        self.path_probe_text.delete("1.0", "end")
        self.path_probe_text.insert("end", "\n".join(lines))
        self.path_probe_text.configure(state="disabled")
        self.path_probe_text.see("end")

    def _append_probe_path_text(
        self,
        probe: dict[str, object],
        *,
        replace_placeholder: bool,
    ) -> None:
        if not hasattr(self, "path_probe_text"):
            return
        self.path_probe_text.configure(state="normal")
        if replace_placeholder:
            self.path_probe_text.delete("1.0", "end")
        else:
            self.path_probe_text.insert("end-1c", "\n")
        self.path_probe_text.insert(
            "end-1c",
            self._format_probe_path_entry(probe),
        )
        self.path_probe_text.configure(state="disabled")
        self.path_probe_text.see("end")

    def _render_assessment(self) -> None:
        if self._assessment_rating is None:
            self._verdict_var.set(i18n.t("verdict_pending"))
            color = "#666666"
        else:
            self._verdict_var.set(
                i18n.t(advice.verdict_key(self._assessment_rating))
                + (
                    " "
                    + i18n.t("verdict_weakness_count").format(
                        n=self._assessment_weakness_count
                    )
                    if self._assessment_weakness_count > 0
                    else ""
                )
            )
            color = {
                advice.RATING_GOOD: "#1a7f37",
                advice.RATING_FAIR: "#9a6700",
                advice.RATING_POOR: "#c62828",
                advice.RATING_INSUFFICIENT: "#666666",
            }.get(self._assessment_rating, "#666666")
        self.verdict_label.configure(foreground=color)

    def _update_live_assessment(self) -> None:
        if self._total <= 0:
            self._assessment_rating = None
            self._assessment_weakness_count = 0
            self._render_assessment()
            return

        average = (
            self._latency_sum / self._success_count
            if self._success_count
            else None
        )
        gateway_avg = (
            self._gateway_rtt.get("avg")
            if isinstance(self._gateway_rtt, dict)
            else None
        )
        stats = {
            "avg": average,
            "min": self._minimum,
            "max": self._maximum,
            "loss_pct": (
                (self._total - self._success_count) / self._total * 100
            ),
            "probes_total": self._total,
            "probes_ok": self._success_count,
            "ntp_failures": self._ntp_consecutive_failures,
            "duration_s": None,
            "gateway_avg": gateway_avg,
        }
        with self._traceroute_lock:
            traceroute = self._traceroute_result
        assessment = advice.analyse(
            stats,
            {
                "gateway_ip": self._gateway_ip,
                "traceroute": traceroute,
            },
        )
        self._assessment_rating = assessment["rating"]
        self._assessment_weakness_count = len(assessment["weaknesses"])
        self._render_assessment()

    def _tick_hko_clock(self) -> None:
        self._hko_tick_job = None
        if not self._running.is_set() and not self._hko_clock_requested:
            return
        try:
            self._refresh_hko_clock_display()
            self._refresh_path_clock_panel()
            if self._status_key == "ntp_status":
                self._render_ntp_status()
        except Exception as exc:
            error = str(exc) or type(exc).__name__
            self._set_status("status_worker_error", error=error)
        finally:
            if self._running.is_set() or self._hko_clock_requested:
                self._hko_tick_job = self.root.after(
                    100, self._tick_hko_clock
                )

    def _render_ntp_status(self) -> None:
        age_seconds = (
            max(
                0.0,
                time.monotonic() - self._last_ntp_success_monotonic,
            )
            if self._last_ntp_success_monotonic is not None
            else None
        )
        status = monitor.ntp_status(
            self._ntp_consecutive_failures,
            self._last_ntp_success_display is not None,
            age_seconds,
        )
        if status == "pending":
            text = i18n.t("ntp_sync_pending")
        elif status == "unavailable":
            text = i18n.t("ntp_unavailable")
        else:
            display = self._last_ntp_success_display or ""
            age = age_seconds if age_seconds is not None else 0.0
            text = (
                f"{i18n.t('last_ntp_sync')}: {display} "
                f"({age:.0f} s)"
            )
            if status == "retrying":
                text += f" · {i18n.t('ntp_retrying')}"
            elif status == "stale":
                text += f" · {i18n.t('ntp_stale')}"
        self._status_key = "ntp_status"
        self._status_args = {}
        self._status_var.set(text)

    def _set_status(self, key: str, **values: object) -> None:
        self._status_key = key
        self._status_args = values
        self._render_status()

    def _render_status(self) -> None:
        values = self._status_args.copy()
        suffix_key = values.pop("suffix_key", None)
        if isinstance(suffix_key, str):
            values["suffix"] = i18n.t(suffix_key)
        self._status_var.set(
            i18n.t(self._status_key).format(**values)
        )

    def _schedule_chart_redraw(
        self, _event: tk.Event | None = None
    ) -> None:
        if self._chart_resize_job is not None:
            self.root.after_cancel(self._chart_resize_job)
        self._chart_resize_job = self.root.after(
            50, self._redraw_chart_after_resize
        )

    def _redraw_chart_after_resize(self) -> None:
        self._chart_resize_job = None
        self._redraw_chart()

    def _redraw_chart(self) -> None:
        canvas = self.chart_canvas
        canvas.delete("all")
        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        buffered_samples = list(self.chart_buffer.items())
        t_max = time.monotonic()
        t_min, t_max = chart.time_window(t_max, chart.WINDOW_S)
        in_window_samples = [
            sample
            for sample in buffered_samples
            if t_min <= sample[2] <= t_max
        ]
        current_average = (
            self._latency_sum / self._success_count
            if self._success_count
            else None
        )
        bounds = y_bounds(current_average)
        if not in_window_samples or current_average is None or bounds is None:
            canvas.create_text(
                width / 2,
                height / 2,
                text=i18n.t("chart_no_data"),
                fill="#777777",
                font=self._ui_font(9),
            )
            return

        samples = chart.select_window_samples(
            buffered_samples, t_min, t_max
        )
        assert current_average is not None
        y_min, y_max = bounds
        left = 34.0
        right = max(left + 1, width - 8.0)
        top = 24.0
        bottom = max(top + 1, height - 20.0)
        x_positions = []
        for _, _, timestamp in samples:
            x = chart.map_x_time(timestamp, t_min, t_max, left, right)
            if x is None:
                x = left if timestamp < t_min else right
            clipped_x = chart.clip_x(x, left, right)
            if clipped_x is not None:
                x_positions.append(clipped_x)

        average_y = map_y(current_average, y_min, y_max, top, bottom)
        canvas.create_line(
            left,
            average_y,
            right,
            average_y,
            fill="#e6e6e6",
            width=1,
        )
        label_font = self._ui_font(8)

        latest_values = [latest for latest, _, _ in samples]
        average_values = [average for _, average, _ in samples]
        self._draw_chart_series(
            latest_values,
            x_positions,
            y_min,
            y_max,
            top,
            bottom,
            "#2ca02c",
        )
        self._draw_latest_chart_labels(
            in_window_samples,
            t_min,
            t_max,
            y_min,
            y_max,
            left,
            right,
            top,
            bottom,
        )
        self._draw_chart_series(
            average_values,
            x_positions,
            y_min,
            y_max,
            top,
            bottom,
            "#d62728",
        )
        self._draw_chart_legend(width, label_font)
        self._draw_average_chart_label(
            in_window_samples,
            t_min,
            t_max,
            y_min,
            y_max,
            left,
            right,
            top,
            bottom,
        )
        ticks = chart.time_axis_ticks(t_min, t_max, 15.0)
        axis_label_bounds = self._draw_chart_x_axis(
            ticks, t_min, t_max, left, right, bottom, width, height
        )

        canvas.create_text(
            left - 4,
            top,
            text=f"{y_max:.1f}",
            anchor="e",
            fill="#777777",
            font=label_font,
        )
        min_label = canvas.create_text(
            left - 4,
            bottom,
            text=f"{y_min:.1f}",
            anchor="e",
            fill="#777777",
            font=label_font,
        )
        min_bounds = canvas.bbox(min_label)
        if min_bounds is not None and any(
            not (
                min_bounds[2] < tick_bounds[0]
                or tick_bounds[2] < min_bounds[0]
                or min_bounds[3] < tick_bounds[1]
                or tick_bounds[3] < min_bounds[1]
            )
            for tick_bounds in axis_label_bounds
        ):
            canvas.delete(min_label)

    def _draw_chart_x_axis(
        self,
        ticks: list[float],
        t_min: float,
        t_max: float,
        left: float,
        right: float,
        bottom: float,
        canvas_width: int,
        canvas_height: int,
    ) -> list[tuple[int, int, int, int]]:
        canvas = self.chart_canvas
        canvas.create_line(
            left, bottom, right, bottom, fill="#888888", width=1
        )
        label_items: list[tuple[int, tuple[int, int, int, int]]] = []
        font = (self._ui_font_family(), 7)
        for index, timestamp in enumerate(ticks):
            x = chart.map_x_time(timestamp, t_min, t_max, left, right)
            if x is None:
                continue
            canvas.create_line(
                x, bottom, x, bottom + 3, fill="#888888", width=1
            )
            label = chart.format_tick_offset(timestamp, t_max)
            text_id = canvas.create_text(
                x,
                bottom + 4,
                text=label,
                anchor="n",
                fill="#777777",
                font=font,
            )
            bounds = canvas.bbox(text_id)
            if (
                bounds is None
                or bounds[0] < 0
                or bounds[2] > canvas_width
                or bounds[1] < 0
                or bounds[3] > canvas_height
            ):
                canvas.delete(text_id)
                continue
            collisions = [
                (item_id, item_bounds)
                for item_id, item_bounds in label_items
                if not (
                    bounds[2] < item_bounds[0]
                    or item_bounds[2] < bounds[0]
                    or bounds[3] < item_bounds[1]
                    or item_bounds[3] < bounds[1]
                )
            ]
            if collisions and index != len(ticks) - 1:
                canvas.delete(text_id)
                continue
            for item_id, item_bounds in collisions:
                canvas.delete(item_id)
                label_items.remove((item_id, item_bounds))
            label_items.append((text_id, bounds))
        return [bounds for _, bounds in label_items]

    def _draw_average_chart_label(
        self,
        samples: list[tuple[float | None, float | None, float]],
        t_min: float,
        t_max: float,
        y_min: float,
        y_max: float,
        left: float,
        right: float,
        top: float,
        bottom: float,
    ) -> None:
        if not samples:
            return

        midpoint = t_max - chart.WINDOW_S / 2
        anchor_index = min(
            range(len(samples)),
            key=lambda index: abs(samples[index][2] - midpoint),
        )
        values = [average for _, average, _ in samples]
        found: tuple[int, float] | None = None
        for distance in range(len(samples)):
            candidates = (
                (anchor_index,)
                if distance == 0
                else (anchor_index - distance, anchor_index + distance)
            )
            for candidate in candidates:
                if not 0 <= candidate < len(samples):
                    continue
                value = values[candidate]
                if value is not None and y_min <= value <= y_max:
                    found = candidate, value
                    break
            if found is not None:
                break
        if found is None:
            return

        found_index, found_value = found
        x = chart.map_x_time(
            samples[found_index][2], t_min, t_max, left, right
        )
        if x is None:
            return
        if x - left < 24 or right - x < 24:
            return
        y = map_y(found_value, y_min, y_max, top, bottom)
        self._draw_chart_text_within_plot(
            f'{i18n.t("chart_avg")}: {found_value:.2f}',
            x,
            y - 6,
            anchor="s",
            fill="#d62728",
            font=(self._ui_font_family(), 8, "bold"),
            left=left,
            right=right,
            top=top,
            bottom=bottom,
        )

    def _draw_latest_chart_labels(
        self,
        samples: list[tuple[float | None, float | None, float]],
        t_min: float,
        t_max: float,
        y_min: float,
        y_max: float,
        left: float,
        right: float,
        top: float,
        bottom: float,
    ) -> None:
        total = len(samples)
        # Index-based stride approximates spacing when intervals vary mid-run.
        stride = chart.label_stride(total, right - left, 26.0)
        font = (self._ui_font_family(), 7)
        for index in range(0, total, stride):
            value, _, timestamp = samples[index]
            if value is None:
                continue
            x = chart.map_x_time(timestamp, t_min, t_max, left, right)
            if x is None:
                continue
            if x < left + 12 or x > right - 12:
                continue
            y = map_y(value, y_min, y_max, top, bottom)
            even = index % 2 == 0
            self._draw_chart_text_within_plot(
                f"{value:.1f}",
                x,
                y - 4 if even else y + 4,
                anchor="s" if even else "n",
                fill="#006400",
                font=font,
                left=left,
                right=right,
                top=top,
                bottom=bottom,
            )

    def _draw_chart_text_within_plot(
        self,
        text: str,
        x: float,
        y: float,
        *,
        anchor: str,
        fill: str,
        font: tuple[str, int] | tuple[str, int, str],
        left: float,
        right: float,
        top: float,
        bottom: float,
    ) -> None:
        canvas = self.chart_canvas
        item = canvas.create_text(
            x, y, text=text, anchor=anchor, fill=fill, font=font
        )
        bounds = canvas.bbox(item)
        if bounds is None or bounds[0] < left or bounds[2] > right:
            canvas.delete(item)
            return

        min_y = top + 2
        max_y = bottom - 2
        shift_y = 0.0
        if bounds[1] < min_y:
            shift_y = min_y - bounds[1]
        elif bounds[3] > max_y:
            shift_y = max_y - bounds[3]
        if (
            bounds[1] + shift_y < min_y
            or bounds[3] + shift_y > max_y
        ):
            canvas.delete(item)
            return
        if shift_y:
            canvas.move(item, 0, shift_y)

    def _draw_chart_series(
        self,
        values: list[float | None],
        x_positions: list[float],
        y_min: float,
        y_max: float,
        top: float,
        bottom: float,
        color: str,
    ) -> None:
        points: list[tuple[float, float]] = []

        def draw_segment() -> None:
            if len(points) == 1:
                x, y = points[0]
                self.chart_canvas.create_oval(
                    x - 2, y - 2, x + 2, y + 2, fill=color, outline=color
                )
            elif len(points) > 1:
                coordinates = [
                    coordinate
                    for point in points
                    for coordinate in point
                ]
                self.chart_canvas.create_line(
                    *coordinates, fill=color, width=2
                )
            points.clear()

        for x, value in zip(x_positions, values):
            if value is None:
                draw_segment()
                continue
            points.append(
                (
                    x,
                    map_y(value, y_min, y_max, top, bottom),
                )
            )
        draw_segment()

    def _draw_chart_legend(
        self, width: int, font: tuple[str, int, str]
    ) -> None:
        for row, key, color in (
            (9, "chart_avg", "#d62728"),
            (21, "chart_latest", "#2ca02c"),
        ):
            text_id = self.chart_canvas.create_text(
                width - 8,
                row,
                text=i18n.t(key),
                anchor="e",
                fill="#555555",
                font=font,
            )
            bounds = self.chart_canvas.bbox(text_id)
            if bounds is not None:
                self.chart_canvas.create_line(
                    max(34, bounds[0] - 18),
                    row,
                    bounds[0] - 4,
                    row,
                    fill=color,
                    width=2,
                )

    def _open_help(self) -> None:
        if self._help_win is not None:
            try:
                if self._help_win.winfo_exists():
                    self._help_win.lift()
                    self._help_win.focus_set()
                    return
            except tk.TclError:
                pass
            self._help_win = None
            self._help_text = None
            self._help_close_button = None

        window = tk.Toplevel(self.root)
        self._help_win = window
        window.title(i18n.t("help_title"))
        window.geometry("560x520")
        window.minsize(480, 380)
        window.transient(self.root)

        content = ttk.Frame(window, padding=10)
        content.pack(fill="both", expand=True)
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        text_widget = tk.Text(
            content,
            wrap="word",
            font=self._ui_font(),
            padx=8,
            pady=8,
        )
        scrollbar = ttk.Scrollbar(
            content, orient="vertical", command=text_widget.yview
        )
        text_widget.configure(yscrollcommand=scrollbar.set)
        text_widget.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")
        self._help_text = text_widget

        self._help_close_button = ttk.Button(
            content, text=i18n.t("help_close"), command=self._close_help
        )
        self._help_close_button.grid(
            row=1, column=0, columnspan=2, sticky="e", pady=(8, 0)
        )
        window.protocol("WM_DELETE_WINDOW", self._close_help)
        self._render_help_text(text_widget)

    def _refresh_open_help(self) -> None:
        if self._help_win is None:
            return
        try:
            if not self._help_win.winfo_exists():
                self._help_win = None
                self._help_text = None
                self._help_close_button = None
                return
        except tk.TclError:
            self._help_win = None
            self._help_text = None
            self._help_close_button = None
            return

        self._help_win.title(i18n.t("help_title"))
        if self._help_close_button is not None:
            self._help_close_button.configure(text=i18n.t("help_close"))
        if self._help_text is not None:
            self._render_help_text(self._help_text)

    def _render_help_text(self, text_widget: tk.Text) -> None:
        sections = (
            ("help_latest_title", "help_latest_body"),
            ("help_average_title", "help_average_body"),
            ("help_min_title", "help_min_body"),
            ("help_max_title", "help_max_body"),
            ("help_loss_title", "help_loss_body"),
            ("help_probes_title", "help_probes_body"),
            ("help_together_title", "help_together_body"),
            ("help_time_title", "help_time_body"),
            ("help_request_path_title", "help_request_path_body"),
        )
        family = self._ui_font()[0]
        text_widget.configure(state="normal", font=self._ui_font())
        text_widget.tag_configure("h", font=(family, 11, "bold"))
        text_widget.delete("1.0", "end")
        for title_key, body_key in sections:
            text_widget.insert("end", f"{i18n.t(title_key)}\n", "h")
            text_widget.insert("end", f"{i18n.t(body_key)}\n\n")
        text_widget.insert(
            "end", f"{i18n.t('rtt_benchmarks_title')}\n", "h"
        )
        for benchmark in report.RTT_BENCHMARKS:
            text_widget.insert(
                "end",
                f"{i18n.t(benchmark['range_key'])} — "
                f"{i18n.t(benchmark['rating_key'])}: "
                f"{i18n.t(benchmark['detail_key'])}\n\n",
            )
        text_widget.insert(
            "end",
            f"{i18n.t('rtt_benchmarks_footer')}\n\n"
            f"{i18n.t('rtt_benchmarks_hk_note')}\n\n",
        )
        text_widget.insert("end", f"{i18n.t('help_caveat_title')}\n", "h")
        text_widget.insert("end", f"{i18n.t('help_caveat_body')}\n\n")
        text_widget.configure(state="disabled")
        text_widget.yview_moveto(0)

    def _close_help(self) -> None:
        window = self._help_win
        self._help_win = None
        self._help_text = None
        self._help_close_button = None
        if window is not None:
            try:
                if window.winfo_exists():
                    window.destroy()
            except tk.TclError:
                pass

    @staticmethod
    def _initial_metric_value(key: str) -> str:
        if key == "probes":
            return i18n.t("probes_format").format(total=0, success=0)
        if key == "loss":
            return i18n.t("loss_placeholder")
        return i18n.t("latency_placeholder")

    def _toggle_monitoring(self) -> None:
        if self._running.is_set():
            self._stop()
        else:
            self._start_monitoring()

    def _start_gateway_discovery(self) -> None:
        if self._gateway_discovery_pending:
            return
        if (
            self._gateway_discovery_thread is not None
            and self._gateway_discovery_thread.is_alive()
        ):
            return
        self._gateway_discovery_pending = True
        self._gateway_discovery_thread = threading.Thread(
            target=self._gateway_discovery_worker,
            name="gateway-discovery",
            daemon=True,
        )
        self._gateway_discovery_thread.start()

    def _start_gateway_discovery_after(self) -> None:
        self._gateway_discovery_job = None
        self._start_gateway_discovery()

    def _gateway_discovery_worker(self) -> None:
        gateway = lan_diag.get_default_gateway()
        self._results.put({"type": "gateway_info", "gateway": gateway})
        if gateway is not None:
            router_info = lan_diag.discover_router_info(gateway)
            self._results.put(
                {
                    "type": "router_info",
                    "gateway": gateway,
                    "value": router_info,
                }
            )

    def _show_empty_host_dialog(self) -> None:
        dialog = self._empty_host_dialog
        if dialog is not None:
            try:
                if dialog.winfo_exists():
                    dialog.lift()
                    dialog.focus_force()
                    return
            except tk.TclError:
                pass
            self._empty_host_dialog = None

        dialog = tk.Toplevel(self.root)
        self._empty_host_dialog = dialog
        dialog.title(i18n.t("empty_host_title"))
        dialog.transient(self.root)
        dialog.resizable(False, False)

        content = ttk.Frame(dialog, padding=16)
        content.pack(fill="both", expand=True)
        ttk.Label(
            content,
            text=i18n.t("empty_host_body"),
            wraplength=340,
            justify="left",
        ).pack(anchor="w")

        def close_dialog(_event: object = None) -> str:
            self._close_empty_host_dialog()
            return "break"

        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        dialog.bind("<Return>", close_dialog)
        dialog.bind("<Escape>", close_dialog)
        button = ttk.Button(
            content,
            text=i18n.t("ok"),
            command=close_dialog,
        )
        button.pack(anchor="e", pady=(12, 0))

        dialog.update_idletasks()
        width = dialog.winfo_reqwidth()
        height = dialog.winfo_reqheight()
        x = self.root.winfo_rootx() + (
            self.root.winfo_width() - width
        ) // 2
        y = self.root.winfo_rooty() + (
            self.root.winfo_height() - height
        ) // 2
        dialog.geometry(f"+{x}+{y}")
        dialog.grab_set()
        button.focus_set()

    def _close_empty_host_dialog(self, *, focus_host: bool = True) -> None:
        dialog = self._empty_host_dialog
        self._empty_host_dialog = None
        if dialog is not None:
            try:
                if dialog.winfo_exists():
                    dialog.destroy()
            except tk.TclError:
                pass
        if focus_host:
            self._host_entry.focus_set()

    def _start_monitoring(self) -> None:
        self._click_monotonic = time.perf_counter()
        start_requested_at = time.monotonic()
        self._cancel_shortcut_job()
        self._maybe_expand_shortcut()
        if self._worker_thread is not None and self._worker_thread.is_alive():
            self._set_status("status_waiting_for_worker")
            return

        raw_host = self._host_var.get().strip()
        if not raw_host:
            self._set_status("invalid_host")
            self._show_empty_host_dialog()
            return
        try:
            host = resolve_host(raw_host)
        except ValueError:
            self._set_status("invalid_host")
            return
        try:
            interval = validate_interval(self._interval_var.get())
        except ValueError:
            self._set_status("invalid_interval")
            return
        self._interval_var.set(str(interval))

        self._path_generation += 1
        self._path_clock_readout_enabled = True
        if self._gateway_ip is None:
            self._start_gateway_discovery()

        mode = self.mode_var.get()
        duration = report.mode_duration(mode)
        self._cancel_auto_stop()
        self._record_samples = []
        self._record_mode = mode
        self._record_host = host
        self._record_interval = interval
        self._record_requested_duration = duration
        self._run_started_monotonic = start_requested_at
        self._record_started = (
            self._run_started_monotonic if duration is not None else None
        )
        with self._gateway_rtt_samples_lock:
            self._gateway_rtt_samples = []
            self._recording_active = duration is not None
        self._run_ntp_successes = 0
        self._run_ntp_failures = 0
        traceroute_generation = (
            self._start_recording_traceroute(host)
            if duration is not None
            else None
        )

        self._reset_stats()
        self._path_metrics["run_started"] = True
        self._refresh_path_panel(rebuild_history=True)
        self._stopping = False
        self._stop_event.clear()
        self._running.set()
        self._start_animations()
        self._worker_thread = threading.Thread(
            target=self._monitor_worker,
            args=(host, interval),
            name="latency-monitor",
            daemon=True,
        )
        self._worker_thread.start()
        if traceroute_generation is not None:
            self._traceroute_thread = threading.Thread(
                target=self._traceroute_worker,
                args=(host, traceroute_generation),
                name="recording-traceroute",
                daemon=True,
            )
            self._traceroute_thread.start()
        if duration is not None:
            self._auto_stop_job = self.root.after(
                int(duration * 1000), self._auto_stop
            )
        self._set_running_controls()
        self._set_status(
            "status_monitoring", host=raw_host, port=DEFAULT_PORT
        )
        if self._hko_tick_job is None:
            self._tick_hko_clock()

    def _stop_monitoring(self) -> None:
        self._stop()

    def _auto_stop(self) -> None:
        self._auto_stop_job = None
        self._stop(auto=True)

    def _start_recording_traceroute(self, host: str) -> int:
        self._traceroute_generation += 1
        generation = self._traceroute_generation
        with self._traceroute_lock:
            self._traceroute_result = {
                "target": host,
                "status": "not_run",
                "hops": [],
            }
        return generation

    def _traceroute_worker(self, host: str, generation: int) -> None:
        result = lan_diag.run_traceroute(host, max_hops=15)
        with self._traceroute_lock:
            if generation == self._traceroute_generation:
                self._traceroute_result = result

    def _record_gateway_rtt_sample(self, value: dict) -> None:
        with self._gateway_rtt_samples_lock:
            if (
                self._recording_active
                and self._record_mode != report.MODE_MANUAL
            ):
                self._gateway_rtt_samples.append(dict(value))

    def _build_report_lan(self, gateway_samples: list[dict]) -> dict:
        router = self._router_info or {}
        router_source = router.get("source")
        with self._traceroute_lock:
            traceroute = dict(self._traceroute_result)
        traceroute["hops"] = [
            dict(hop) for hop in traceroute.get("hops", [])
        ]
        return {
            "gateway_ip": self._gateway_ip,
            "router": {
                "manufacturer": router.get("manufacturer"),
                "model": router.get("model"),
                "friendly_name": router.get("friendly_name"),
                "source": (
                    router_source if isinstance(router_source, str) else "none"
                ),
            },
            "gateway_rtt": report.aggregate_gateway_rtt(gateway_samples),
            "traceroute": traceroute,
        }

    def _cancel_auto_stop(self) -> None:
        if self._auto_stop_job is not None:
            self.root.after_cancel(self._auto_stop_job)
            self._auto_stop_job = None

    def _stop(self, auto: bool = False) -> None:
        self._cancel_auto_stop()
        report_meta = None
        report_samples = None
        report_lan = None
        with self._gateway_rtt_samples_lock:
            gateway_samples = list(self._gateway_rtt_samples)
            self._recording_active = False
        if (
            self._record_mode != report.MODE_MANUAL
            and self._record_samples
        ):
            report_meta = self._build_report_meta()
            report_samples = list(self._record_samples)
            report_lan = self._build_report_lan(gateway_samples)
        # Manual monitoring never opens a report.
        if self._running.is_set():
            self._path_generation += 1
        self._running.clear()
        self._stop_event.set()
        self._cancel_animations()
        if self._hko_tick_job is not None and not self._hko_clock_requested:
            self.root.after_cancel(self._hko_tick_job)
            self._hko_tick_job = None
        self._stopping = True
        self._host_entry.configure(state="normal", takefocus=True)
        self._set_host_active(False)
        self._interval_spinbox.configure(state="normal")
        for button in self._mode_buttons.values():
            button.configure(state="normal")
        self.start_button.configure(
            text=i18n.t("stopping_button"), state="disabled"
        )
        self._set_status("status_stopping")
        self._refresh_path_panel(recompute=False, rebuild_history=True)
        if (
            report_meta is not None
            and report_samples is not None
            and report_lan is not None
        ):
            self._open_report(report_meta, report_samples, report_lan)

    def _set_running_controls(self) -> None:
        self._host_entry.configure(state="disabled")
        self._interval_spinbox.configure(state="disabled")
        for button in self._mode_buttons.values():
            button.configure(state="disabled")
        self.start_button.configure(
            text=i18n.t("stop_button"), state="normal"
        )

    def _set_stopped_controls(self) -> None:
        self._host_entry.configure(state="normal", takefocus=True)
        self._interval_spinbox.configure(state="normal")
        for button in self._mode_buttons.values():
            button.configure(state="normal")
        self.start_button.configure(
            text=i18n.t("start_button"), state="normal"
        )

    def _build_report_meta(self) -> dict[str, object]:
        now = time.monotonic()
        last_success = self._last_ntp_success_monotonic
        ntp_age = None if last_success is None else max(0.0, now - last_success)
        generated_at = format_timestamp_ms()
        displayed_time = self._time_value_var.get()
        use_hko_timestamp = (
            self._hko_offset is not None
            and displayed_time
            and displayed_time != i18n.t("hko_sync_pending")
        )
        dns_ms = self._path_metrics.get("dns_ms")
        dns_cache_hit = (
            pathmetrics.is_likely_dns_cache_hit(dns_ms)
            if self._path_metrics.get("dns_received")
            and isinstance(dns_ms, (int, float))
            and not isinstance(dns_ms, bool)
            and pathmetrics.format_ms(dns_ms) is not None
            else None
        )
        request_path = {
            "click_to_router_ms": self._path_metrics.get(
                "click_to_router_ms"
            ),
            "click_to_server_ms": self._path_metrics.get(
                "click_to_server_ms"
            ),
            "click_to_server_dns_ms": self._path_metrics.get(
                "click_to_server_dns_ms"
            ),
            "click_to_server_path_ms": self._path_metrics.get(
                "click_to_server_path_ms"
            ),
            "site_rtt_ms": self._path_metrics.get("latest_site_rtt_ms"),
            "dns_ms": dns_ms,
            "dns_ip": self._path_metrics.get("dns_ip"),
            "dns_family": self._path_metrics.get("dns_family"),
            "dns_cache_hit": dns_cache_hit,
            "wan_ms": self._path_metrics.get("wan_ms"),
            "wan_clamped": self._path_metrics.get("wan_clamped"),
            "wan_estimated": self._path_metrics.get("wan_estimated"),
            "wan_source": self._path_metrics.get("wan_source"),
            "router_probe_method": self._path_metrics.get(
                "router_probe_method"
            ),
            "router_probe_port": self._path_metrics.get(
                "router_probe_port"
            ),
            "timestamp": (
                displayed_time if use_hko_timestamp else generated_at
            ),
            "timestamp_source": "hko" if use_hko_timestamp else "local",
            "probe_count": self._probe_path_count,
            "average_1way_ms": self._path_average_1way_ms,
        }
        return {
            "version": __version__,
            "mode": self._record_mode,
            "generated_at": generated_at,
            "request_path": request_path,
            "host": self._record_host or i18n.t("lan_unknown"),
            "interval": self._record_interval,
            "requested_duration": self._record_requested_duration,
            "actual_duration": (
                0.0
                if self._record_started is None
                else max(0.0, now - self._record_started)
            ),
            "latest": self._latest,
            "average": (
                self._latency_sum / self._success_count
                if self._success_count
                else None
            ),
            "minimum": self._minimum,
            "maximum": self._maximum,
            "loss_rate": (
                (self._total - self._success_count) / self._total * 100
                if self._total
                else 0.0
            ),
            "probes_total": self._total,
            "probes_ok": self._success_count,
            "ntp_successes": self._run_ntp_successes,
            "ntp_failures": self._run_ntp_failures,
            "last_hko_time": self._last_ntp_success_display,
            "hko_source_status": monitor.ntp_status(
                self._ntp_consecutive_failures,
                last_success is not None,
                ntp_age,
            ),
            "click_router_s": self._run_click_router_s,
            "dns_resolve_s": self._run_dns_resolve_s,
            "dns_ip": self._run_dns_ip,
            "router_site_wan_ms": self._run_router_site_wan_ms,
        }

    def _open_report(
        self,
        meta: dict[str, object],
        samples: list[dict[str, object]],
        lan: dict | None = None,
    ) -> None:
        self._report_meta = meta
        self._report_samples = samples
        self._report_lan = lan
        if self._report_win is not None and self._report_win.winfo_exists():
            self._report_win.refresh_report(preserve_scroll=False)
            self._report_win.deiconify()
            self._report_win.lift()
            self._report_win.focus_set()
        else:
            self._report_win = ReportWindow(self)

    def _reset_stats(self) -> None:
        self._stats_generation += 1
        self._total = 0
        self._success_count = 0
        self._latest = None
        self._latency_sum = 0.0
        self._minimum = None
        self._maximum = None
        self._assessment_rating = None
        self._assessment_weakness_count = 0
        self._render_assessment()
        self._run_click_router_s = None
        self._run_dns_resolve_s = None
        self._run_dns_ip = None
        self._run_wan_delta_sum = 0.0
        self._run_wan_delta_count = 0
        self._run_router_site_wan_ms = None
        self._reset_path_metrics()
        self._refresh_path_panel(rebuild_history=True)
        for key, variable in self._metric_vars.items():
            variable.set(self._initial_metric_value(key))

    def _reset_path_metrics(self) -> None:
        self._path_metrics = {
            "click_to_router_ms": None,
            "click_to_server_ms": None,
            "click_to_server_dns_ms": None,
            "click_to_server_path_ms": None,
            "click_to_server_status": "pending",
            "dns_ms": None,
            "dns_ip": None,
            "dns_family": None,
            "wan_ms": None,
            "wan_clamped": False,
            "wan_available": False,
            "router_probe_rtt_ms": None,
            "router_probe_method": None,
            "router_probe_port": None,
            "click_monotonic": self._click_monotonic,
            "dns_monotonic": None,
            "dns_perf_counter": None,
            "site_probe_monotonic": None,
            "site_probe_perf_counter": None,
            "router_probe_monotonic": None,
            "router_probe_perf_counter": None,
            "wan_monotonic": None,
            "dns_error": None,
            "router_probe_error": None,
            "run_started": False,
            "dns_received": False,
            "gateway_discovered": (
                self._gateway_ip is not None
                or not self._gateway_discovery_pending
            ),
            "gateway_available": self._gateway_ip is not None,
            "router_probe_received": False,
            "latest_site_rtt_ms": None,
            "icmp_rtt_received": False,
            "icmp_rtt_monotonic": None,
            "wan_source": None,
            "wan_estimated": False,
        }
        self._probe_path_history: list[dict[str, object]] = []
        self._probe_path_values: list[float] = []
        self._probe_path_count = 0
        self._path_average_1way_ms: float | None = None

    def _append_path_probe_history(self, probe_failed: bool) -> None:
        metrics = self._path_metrics
        was_empty = not self._probe_path_history
        estimate = metrics.get("click_to_server_ms")
        available = (
            metrics.get("click_to_server_status") == "available"
            and pathmetrics.format_ms(estimate) is not None
        )
        value_ms = float(estimate) if available else None
        dns_ms = metrics.get("dns_ms")
        dns_value = (
            float(dns_ms)
            if pathmetrics.format_ms(dns_ms) is not None
            and float(dns_ms) >= 0.0
            else None
        )
        self._probe_path_count += 1
        entry = {
            "index": self._probe_path_count,
            "value_ms": value_ms,
            "dns_ms": dns_value,
            "status": "ok" if available else "unavailable",
            "monotonic": time.monotonic(),
            "failed": probe_failed,
        }
        self._probe_path_history.append(entry)
        if value_ms is not None:
            self._probe_path_values.append(value_ms)
        trimmed = len(self._probe_path_history) > MAX_PROBE_HISTORY
        if trimmed:
            del self._probe_path_history[
                : len(self._probe_path_history) - MAX_PROBE_HISTORY
            ]
        self._path_average_1way_ms = pathmetrics.average_latency(
            self._probe_path_values
        )
        self._refresh_probe_path_summary()
        if trimmed:
            self._rebuild_probe_path_text()
        else:
            self._append_probe_path_text(
                entry,
                replace_placeholder=was_empty,
            )

    def _reset(self) -> None:
        self._cancel_shortcut_job()
        self._cancel_auto_stop()
        self._cancel_animations()
        self._record_samples = []
        with self._gateway_rtt_samples_lock:
            self._gateway_rtt_samples = []
            self._recording_active = False
        self._record_started = None
        self._record_requested_duration = None
        self._record_mode = report.MODE_MANUAL
        self._recording_active = False
        self._reset_stats()
        self.chart_buffer.clear()
        self._redraw_chart()
        if self._running.is_set():
            self._set_status("reset_host_locked")
        else:
            self._host_var.set("")
            self.mode_var.set(report.MODE_1MIN)
            self._set_host_active(False)

    def _monitor_worker(self, host: str, interval: int) -> None:
        path_generation = self._path_generation
        next_time_sync = 0.0
        next_gateway_ping = time.monotonic() + 10.0
        consecutive_failures = self._ntp_consecutive_failures
        resolved_ip: str | None = None
        dns_elapsed: float | None = None
        dns_measured_at: float | None = None
        first_router_reply_elapsed: float | None = None
        run_started = self._run_started_monotonic or time.monotonic()

        def publish_dns_result(
            result: dict[str, object],
            stats_generation: int,
        ) -> None:
            nonlocal resolved_ip, dns_elapsed, dns_measured_at
            ip = result.get("ip")
            family = result.get("family")
            elapsed_ms = result.get("elapsed_ms")
            measured_at = result.get("measured_at")
            resolved_ip = ip if isinstance(ip, str) and ip else None
            dns_elapsed = (
                float(elapsed_ms) / 1000.0
                if isinstance(elapsed_ms, (int, float))
                and math.isfinite(float(elapsed_ms))
                and elapsed_ms >= 0
                else None
            )
            dns_measured_at = (
                float(measured_at)
                if isinstance(measured_at, (int, float))
                and math.isfinite(float(measured_at))
                else None
            )
            completed_monotonic = (
                dns_measured_at
                if dns_measured_at is not None
                else time.monotonic()
            )
            completed_perf_counter = time.perf_counter()
            self._results.put(
                {
                    "type": "dns_result",
                    "ip": resolved_ip,
                    "family": family if isinstance(family, str) else None,
                    "elapsed_ms": (
                        float(elapsed_ms)
                        if isinstance(elapsed_ms, (int, float))
                        and math.isfinite(float(elapsed_ms))
                        else None
                    ),
                    "error": result.get("error"),
                    "monotonic": completed_monotonic,
                    "perf_counter": completed_perf_counter,
                    "generation": path_generation,
                }
            )
            if resolved_ip is not None and dns_elapsed is not None:
                self._results.put(
                    {
                        "type": "dns_resolve",
                        "elapsed": dns_elapsed,
                        "ip": resolved_ip,
                        "generation": stats_generation,
                    }
                )

        if not self._running.is_set() or self._stop_event.is_set():
            return
        try:
            initial_dns_result = monitor.resolve_site(host, force=True)
            if not self._running.is_set() or self._stop_event.is_set():
                return
            publish_dns_result(initial_dns_result, self._stats_generation)
        except Exception as exc:
            if not self._stop_event.is_set():
                self._results.put(
                    {
                        "type": "dns_result",
                        "ip": None,
                        "family": None,
                        "elapsed_ms": None,
                        "error": str(exc) or type(exc).__name__,
                        "monotonic": time.monotonic(),
                        "perf_counter": time.perf_counter(),
                        "generation": path_generation,
                    }
                )

        while self._running.is_set():
            try:
                if self._stop_event.is_set():
                    break
                stats_generation = self._stats_generation
                probe_host = resolved_ip or host
                latency = measure_tcp_latency(
                    probe_host,
                    DEFAULT_PORT,
                    stop_event=self._stop_event,
                )
                site_monotonic = time.monotonic()
                site_perf_counter = time.perf_counter()
                if self._stop_event.is_set():
                    break

                refreshed_dns = monitor.resolve_site(
                    host,
                    tcp_succeeded=latency is not None,
                )
                refreshed_at = refreshed_dns.get("measured_at")
                if (
                    isinstance(refreshed_at, (int, float))
                    and refreshed_at != dns_measured_at
                ):
                    if self._stop_event.is_set():
                        break
                    publish_dns_result(refreshed_dns, stats_generation)

                router_rtt = None
                gateway = self._gateway_ip
                if (
                    gateway is not None
                    and self._running.is_set()
                    and not self._stop_event.is_set()
                ):
                    router_probe = monitor.probe_router_tcp(gateway)
                    router_monotonic = time.monotonic()
                    router_perf_counter = time.perf_counter()
                    if self._stop_event.is_set():
                        break
                    self._results.put(
                        {
                            "type": "router_probe",
                            "rtt_ms": router_probe.get("rtt_ms"),
                            "port": router_probe.get("port"),
                            "method": router_probe.get("method"),
                            "monotonic": router_monotonic,
                            "perf_counter": router_perf_counter,
                            "site_rtt_ms": latency,
                            "site_monotonic": site_monotonic,
                            "site_perf_counter": site_perf_counter,
                            "error": router_probe.get("error"),
                            "generation": path_generation,
                        }
                    )

                    router_rtt = lan_diag.ping_once(
                        gateway,
                        stop_event=self._stop_event,
                    )
                    if (
                        router_rtt is not None
                        and first_router_reply_elapsed is None
                    ):
                        first_router_reply_elapsed = max(
                            0.0, time.monotonic() - run_started
                        )
                self._results.put(
                    {
                        "type": "latency",
                        "value": latency,
                        "generation": stats_generation,
                        "router_rtt": router_rtt,
                        "router_first_reply_s": first_router_reply_elapsed,
                        "dns_elapsed_s": dns_elapsed,
                        "dns_ip": resolved_ip,
                    }
                )

                if (
                    not self._running.is_set()
                    or self._stop_event.is_set()
                ):
                    break

                now = time.monotonic()
                if now >= next_time_sync:
                    sync_result, error = monitor.sync_hko_offset_with_error()
                    offset, tx = (
                        (None, None)
                        if sync_result is None
                        else sync_result
                    )
                    if sync_result is None:
                        consecutive_failures += 1
                    else:
                        consecutive_failures = 0
                    self._results.put(
                        {
                            "type": "hko_sync",
                            "offset": offset,
                            "tx": tx,
                            "error": error,
                        }
                    )
                    next_time_sync = (
                        time.monotonic()
                        + monitor.next_ntp_delay(consecutive_failures)
                    )

                now = time.monotonic()
                if now >= next_gateway_ping:
                    gateway = self._gateway_ip
                    next_gateway_ping += 10.0
                    if (
                        gateway is not None
                        and self._running.is_set()
                        and not self._stop_event.is_set()
                    ):
                        gateway_rtt = lan_diag.ping_host(
                            gateway,
                            count=4,
                            stop_event=self._stop_event,
                        )
                        if (
                            self._running.is_set()
                            and not self._stop_event.is_set()
                        ):
                            self._record_gateway_rtt_sample(gateway_rtt)
                            self._results.put(
                                {
                                    "type": "gateway_rtt",
                                    "value": gateway_rtt,
                                    "monotonic": time.monotonic(),
                                }
                            )
                    now = time.monotonic()
                    while next_gateway_ping <= now:
                        next_gateway_ping += 10.0
            except Exception as exc:
                error = str(exc) or type(exc).__name__
                self._results.put({"type": "error", "value": error})

            if self._stop_event.wait(interval):
                break

    def _poll_queue(self) -> None:
        self._poll_queue_job = None
        while True:
            try:
                result = self._results.get_nowait()
            except queue.Empty:
                break
            self._apply_result(result)

        worker_alive = (
            self._worker_thread is not None and self._worker_thread.is_alive()
        )
        if self._stopping and not worker_alive:
            self._stopping = False
            self._set_stopped_controls()
            self._set_status("status_stopped")
        elif self._running.is_set() and not worker_alive:
            self._running.clear()
            self._stop_event.set()
            self._cancel_animations()
            self._set_stopped_controls()
            self._set_status("status_worker_stopped")

        if not self._closing:
            self._poll_queue_job = self.root.after(200, self._poll_queue)

    def _apply_result(self, result: dict[str, object]) -> None:
        result_type = result.get("type")
        value = result.get("value")
        if result_type == "scheduled_click_triggered":
            if result.get("generation") == self._scheduled_click_generation:
                self._scheduled_clicker = None
                self._stop_scheduled_cursor_indicator()
                self._set_scheduled_click_status(
                    "scheduled_click_triggered"
                )
        elif result_type == "scheduled_click_error":
            if result.get("generation") == self._scheduled_click_generation:
                self._scheduled_clicker = None
                self._stop_scheduled_cursor_indicator()
                error = result.get("error")
                self._set_scheduled_click_status(
                    "scheduled_click_error",
                    str(error) if isinstance(error, str) else "",
                )
        elif result_type == "dns_result":
            if result.get("generation") != self._path_generation:
                return
            elapsed_ms = result.get("elapsed_ms")
            ip = result.get("ip")
            family = result.get("family")
            monotonic_value = result.get("monotonic")
            perf_counter_value = result.get("perf_counter")
            self._path_metrics.update(
                dns_ms=(
                    float(elapsed_ms)
                    if isinstance(elapsed_ms, (int, float))
                    and math.isfinite(float(elapsed_ms))
                    and elapsed_ms >= 0
                    else None
                ),
                dns_received=True,
                dns_ip=ip if isinstance(ip, str) and ip else None,
                dns_family=(
                    family
                    if family in ("ipv4", "ipv6")
                    else None
                ),
                dns_monotonic=(
                    float(monotonic_value)
                    if isinstance(monotonic_value, (int, float))
                    and math.isfinite(float(monotonic_value))
                    else None
                ),
                dns_perf_counter=(
                    float(perf_counter_value)
                    if isinstance(perf_counter_value, (int, float))
                    and math.isfinite(float(perf_counter_value))
                    else None
                ),
                dns_error=(
                    result.get("error")
                    if isinstance(result.get("error"), str)
                    else None
                ),
            )
            self._refresh_path_panel()
        elif result_type == "router_probe":
            if result.get("generation") != self._path_generation:
                return
            rtt_ms = result.get("rtt_ms")
            rtt_value = (
                float(rtt_ms)
                if isinstance(rtt_ms, (int, float))
                and math.isfinite(float(rtt_ms))
                and rtt_ms >= 0
                else None
            )
            site_rtt_ms = result.get("site_rtt_ms")
            site_rtt_value = (
                float(site_rtt_ms)
                if isinstance(site_rtt_ms, (int, float))
                and math.isfinite(float(site_rtt_ms))
                and site_rtt_ms >= 0
                else None
            )
            monotonic_value = result.get("monotonic")
            perf_counter_value = result.get("perf_counter")
            site_monotonic = result.get("site_monotonic")
            site_perf_counter = result.get("site_perf_counter")
            self._path_metrics.update(
                router_probe_rtt_ms=rtt_value,
                router_probe_received=True,
                router_probe_method=(
                    result.get("method")
                    if isinstance(result.get("method"), str)
                    else None
                ),
                router_probe_port=(
                    result.get("port")
                    if isinstance(result.get("port"), int)
                    and not isinstance(result.get("port"), bool)
                    else None
                ),
                router_probe_monotonic=(
                    float(monotonic_value)
                    if isinstance(monotonic_value, (int, float))
                    and math.isfinite(float(monotonic_value))
                    else None
                ),
                router_probe_perf_counter=(
                    float(perf_counter_value)
                    if isinstance(perf_counter_value, (int, float))
                    and math.isfinite(float(perf_counter_value))
                    else None
                ),
                site_probe_monotonic=(
                    float(site_monotonic)
                    if isinstance(site_monotonic, (int, float))
                    and math.isfinite(float(site_monotonic))
                    else None
                ),
                site_probe_perf_counter=(
                    float(site_perf_counter)
                    if isinstance(site_perf_counter, (int, float))
                    and math.isfinite(float(site_perf_counter))
                    else None
                ),
                latest_site_rtt_ms=site_rtt_value,
                router_probe_error=(
                    result.get("error")
                    if isinstance(result.get("error"), str)
                    else None
                ),
            )
            if rtt_value is not None:
                self._set_path_wan(
                    site_rtt_value,
                    rtt_value,
                    "tcp",
                    monotonic_value,
                )
            else:
                self._set_path_wan(
                    site_rtt_value,
                    None,
                    None,
                    monotonic_value,
                )
                self._use_path_icmp_fallback()
            click_monotonic = self._path_metrics.get("click_monotonic")
            if (
                self._path_metrics.get("click_to_router_ms") is None
                and rtt_value is not None
                and isinstance(click_monotonic, (int, float))
                and isinstance(perf_counter_value, (int, float))
                and math.isfinite(float(click_monotonic))
                and math.isfinite(float(perf_counter_value))
            ):
                self._path_metrics["click_to_router_ms"] = max(
                    0.0,
                    (float(perf_counter_value) - float(click_monotonic))
                    * 1000.0,
                )
            self._refresh_path_panel()
        elif result_type == "latency":
            if result.get("generation") != self._stats_generation:
                return
            self._path_metrics["latest_site_rtt_ms"] = (
                float(value)
                if isinstance(value, (int, float))
                and math.isfinite(float(value))
                and value >= 0
                else None
            )
            if self._path_metrics.get("router_probe_rtt_ms") is None:
                self._use_path_icmp_fallback()
            self._refresh_path_panel()
            first_reply = result.get("router_first_reply_s")
            if (
                self._run_click_router_s is None
                and isinstance(first_reply, (int, float))
                and first_reply >= 0
            ):
                self._run_click_router_s = float(first_reply)
            dns_elapsed = result.get("dns_elapsed_s")
            dns_ip = result.get("dns_ip")
            if (
                isinstance(dns_elapsed, (int, float))
                and dns_elapsed >= 0
                and isinstance(dns_ip, str)
                and dns_ip
            ):
                self._run_dns_resolve_s = float(dns_elapsed)
                self._run_dns_ip = dns_ip
            router_rtt = result.get("router_rtt")
            if (
                isinstance(value, (int, float))
                and isinstance(router_rtt, (int, float))
            ):
                self._run_wan_delta_sum += float(value) - float(router_rtt)
                self._run_wan_delta_count += 1
                self._run_router_site_wan_ms = (
                    self._run_wan_delta_sum / self._run_wan_delta_count
                )
            if value is None or isinstance(value, (int, float)):
                self._append_path_probe_history(value is None)
                self._update_latency(value)
                latest = None if value is None else float(value)
                average = (
                    self._latency_sum / self._success_count
                    if self._success_count
                    else None
                )
                self.chart_buffer.append((latest, average, time.monotonic()))
                if self._recording_active:
                    self._record_samples.append(
                        {
                            "ts_hko": (
                                self._time_value_var.get()
                                if self._hko_offset is not None
                                else None
                            ),
                            "ts_local": format_timestamp_ms(),
                            "latest": latest,
                            "average": average,
                            "min": self._minimum,
                            "max": self._maximum,
                            "loss_rate": (
                                (self._total - self._success_count)
                                / self._total
                                * 100
                            ),
                            "probes_total": self._total,
                            "probes_ok": self._success_count,
                        }
                    )
                self._redraw_chart()
        elif result_type == "dns_resolve":
            if result.get("generation") != self._stats_generation:
                return
            elapsed = result.get("elapsed")
            ip = result.get("ip")
            if (
                isinstance(elapsed, (int, float))
                and elapsed >= 0
                and isinstance(ip, str)
                and ip
            ):
                self._run_dns_resolve_s = float(elapsed)
                self._run_dns_ip = ip
        elif result_type == "hko_sync":
            offset = result.get("offset")
            tx = result.get("tx")
            synced = False
            if isinstance(offset, (int, float)) and isinstance(
                tx, (int, float)
            ):
                synced = True
                if self._recording_active:
                    self._run_ntp_successes += 1
                self._hko_offset = float(offset)
                self._last_ntp_success_monotonic = time.monotonic()
                self._last_ntp_success_display = format_timestamp_ms(
                    datetime.fromtimestamp(
                        float(tx), tz=timezone(timedelta(hours=8))
                    )
                )
                self._ntp_consecutive_failures = 0
                self._ntp_last_error = None
            else:
                if self._recording_active:
                    self._run_ntp_failures += 1
                previous_failures = self._ntp_consecutive_failures
                self._ntp_consecutive_failures += 1
                error = result.get("error")
                self._ntp_last_error = (
                    error
                    if isinstance(error, str) and error
                    else "NTP request failed"
                )
                if previous_failures == 0:
                    print(f"[ntp] {self._ntp_last_error}", file=sys.stderr)
            if self._running.is_set() or self._hko_clock_requested:
                self._refresh_hko_clock_display()
                self._refresh_path_clock_panel()
            pending_arm = self._pending_scheduled_arm
            if pending_arm is not None:
                self._pending_scheduled_arm = None
                generation, preset, area = pending_arm
                if (
                    synced
                    and generation == self._scheduled_click_generation
                ):
                    self._complete_scheduled_click_arm(
                        generation, preset, area
                    )
                elif generation == self._scheduled_click_generation:
                    self._set_scheduled_click_status(
                        "scheduled_click_hko_not_synced"
                    )
            if self._running.is_set():
                self._render_ntp_status()
        elif result_type == "gateway_info":
            self._gateway_discovery_pending = False
            gateway = result.get("gateway")
            gateway = gateway if isinstance(gateway, str) else None
            gateway_changed = gateway != self._gateway_ip
            if gateway_changed:
                self._gateway_rtt = None
                self._router_info = None
            self._gateway_ip = gateway
            if gateway is None:
                self._gateway_rtt = None
                self._router_info = None
            if self._path_metrics.get("run_started"):
                self._path_metrics.update(
                    gateway_discovered=True,
                    gateway_available=gateway is not None,
                )
                if gateway_changed:
                    self._path_metrics.update(
                        router_probe_rtt_ms=None,
                        router_probe_method=None,
                        router_probe_port=None,
                        router_probe_received=False,
                        icmp_rtt_received=False,
                        icmp_rtt_monotonic=None,
                        wan_ms=None,
                        wan_clamped=False,
                        wan_available=False,
                        wan_source=None,
                        wan_estimated=False,
                    )
                self._refresh_path_panel()
            self._refresh_local_network_panel()
        elif result_type == "router_info":
            gateway = result.get("gateway")
            value = result.get("value")
            if (
                gateway == self._gateway_ip
                and isinstance(value, dict)
            ):
                self._router_info = {
                    key: (
                        value.get(key)
                        if isinstance(value.get(key), str)
                        else None
                    )
                    for key in (
                        "manufacturer",
                        "model",
                        "friendly_name",
                        "source",
                    )
                }
                self._refresh_local_network_panel()
        elif result_type == "gateway_rtt":
            if isinstance(value, dict):
                self._gateway_rtt = value
                if self._path_metrics.get("run_started"):
                    monotonic_value = result.get("monotonic")
                    self._path_metrics.update(
                        icmp_rtt_received=True,
                        icmp_rtt_monotonic=(
                            float(monotonic_value)
                            if isinstance(monotonic_value, (int, float))
                            and math.isfinite(float(monotonic_value))
                            else None
                        ),
                    )
                    self._use_path_icmp_fallback()
                    self._refresh_path_panel()
                self._refresh_local_network_panel()
        elif result_type == "error":
            self._set_status("status_worker_error", error=str(value))

    def _update_latency(self, latency: int | float | None) -> None:
        self._total += 1
        if latency is not None:
            value = float(latency)
            self._latest = value
            self._latency_sum += value
            self._success_count += 1
            self._minimum = (
                value if self._minimum is None else min(self._minimum, value)
            )
            self._maximum = (
                value if self._maximum is None else max(self._maximum, value)
            )

        self._metric_vars["latest"].set(
            i18n.t("latency_placeholder")
            if self._latest is None
            else i18n.t("latency_format").format(value=self._latest)
        )
        self._metric_vars["minimum"].set(
            i18n.t("latency_placeholder")
            if self._minimum is None
            else i18n.t("latency_format").format(value=self._minimum)
        )
        self._metric_vars["maximum"].set(
            i18n.t("latency_placeholder")
            if self._maximum is None
            else i18n.t("latency_format").format(value=self._maximum)
        )
        loss_rate = (self._total - self._success_count) / self._total * 100
        self._metric_vars["loss"].set(
            i18n.t("loss_format").format(value=loss_rate)
        )
        self._metric_vars["probes"].set(
            i18n.t("probes_format").format(
                total=self._total, success=self._success_count
            )
        )
        if latency is None:
            self._set_status("status_probe_failed")
        self._update_live_assessment()

    def _on_close(self) -> None:
        self._closing = True
        picker = self._area_picker
        if picker is not None:
            try:
                picker.cancel()
            except tk.TclError:
                self._area_picker = None
        self._cancel_scheduled_click(update_status=False)
        self._destroy_scheduled_cursor_indicator()
        self._hko_clock_requested = False
        self._close_empty_host_dialog(focus_host=False)
        self._set_host_active(False)
        self._cancel_shortcut_job()
        self._cancel_auto_stop()
        if self._poll_queue_job is not None:
            self.root.after_cancel(self._poll_queue_job)
            self._poll_queue_job = None
        if self._gateway_discovery_job is not None:
            self.root.after_cancel(self._gateway_discovery_job)
            self._gateway_discovery_job = None
        if self._report_win is not None:
            self._report_win.close()
        if getattr(self, "_layout_job", None) is not None:
            self.root.after_cancel(self._layout_job)
            self._layout_job = None
        if hasattr(self, "_main_scroll_tag"):
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
                self.root.unbind_class(self._main_scroll_tag, sequence)
        self._path_generation += 1
        self._running.clear()
        self._stop_event.set()
        self._cancel_animations()
        if self._hko_tick_job is not None:
            self.root.after_cancel(self._hko_tick_job)
            self._hko_tick_job = None
        if self._chart_resize_job is not None:
            self.root.after_cancel(self._chart_resize_job)
            self._chart_resize_job = None
        self.root.destroy()

    def run(self) -> None:
        """Start the Tkinter event loop."""
        self.root.mainloop()


class ReportWindow(tk.Toplevel):
    """Display a localized, copyable recording report."""

    def __init__(self, app: LatencyApp) -> None:
        super().__init__(app.root)
        self.app = app
        self._report_text = ""
        self.geometry("640x520")
        self.transient(app.root)
        self.protocol("WM_DELETE_WINDOW", self.close)

        content = ttk.Frame(self, padding=10)
        content.pack(fill="both", expand=True)
        content.rowconfigure(0, weight=1)
        content.columnconfigure(0, weight=1)

        self.body = tk.Text(content, wrap="word", state="disabled")
        scrollbar = ttk.Scrollbar(
            content, orient="vertical", command=self.body.yview
        )
        self.body.configure(yscrollcommand=scrollbar.set)
        self.body.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        buttons = ttk.Frame(content)
        buttons.grid(row=1, column=0, columnspan=2, sticky="e", pady=(10, 0))
        self.copy_button = ttk.Button(buttons, command=self.copy)
        self.copy_button.pack(side="left", padx=(0, 8))
        self.close_button = ttk.Button(buttons, command=self.close)
        self.close_button.pack(side="left")
        self.retranslate()

    def retranslate(self) -> None:
        position = self.body.yview()[0]
        self.title(i18n.t("report_title"))
        self.copy_button.configure(text=i18n.t("report_copy"))
        self.close_button.configure(text=i18n.t("report_close"))
        if self.app._report_meta is not None:
            self._report_text = report.build_report(
                self.app._report_meta,
                self.app._report_samples,
                self.app._report_lan,
            )
        self.body.configure(state="normal")
        self.body.delete("1.0", "end")
        self.body.insert("1.0", self._report_text)
        self.body.configure(state="disabled")
        self.body.yview_moveto(position)

    def refresh_report(self, preserve_scroll: bool = True) -> None:
        position = self.body.yview()[0] if preserve_scroll else 0.0
        self.retranslate()
        if not preserve_scroll:
            self.body.yview_moveto(position)

    def copy(self) -> None:
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self._report_text)

    def close(self) -> None:
        if self.app._report_win is self:
            self.app._report_win = None
            self.app._report_meta = None
            self.app._report_samples = []
            self.app._report_lan = None
        self.destroy()


if __name__ == "__main__":
    LatencyApp().run()
