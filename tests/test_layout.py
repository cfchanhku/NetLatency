import pytest

pytest.importorskip("_tkinter")

import app as app_module
import i18n
import pulse


def test_scheduled_cursor_indicator_flashes_and_cleans_up(monkeypatch):
    class FakeRoot:
        def __init__(self):
            self.jobs = {}
            self.after_calls = []
            self.cancelled = []
            self.next_job = 0

        def after(self, delay, callback):
            self.next_job += 1
            job_id = f"after#{self.next_job}"
            self.jobs[job_id] = callback
            self.after_calls.append((delay, job_id))
            return job_id

        def after_cancel(self, job_id):
            self.cancelled.append(job_id)
            self.jobs.pop(job_id, None)

        def winfo_pointerxy(self):
            return (100, 200)

        def run(self, job_id):
            self.jobs.pop(job_id)()

    class FakeWindow:
        def __init__(self, _root):
            self.visible = False
            self.destroyed = False
            self.attributes_set = []
            self.geometry_value = None

        def wm_overrideredirect(self, value):
            self.overrideredirect = value

        def attributes(self, *values):
            self.attributes_set.append(values)

        def withdraw(self):
            self.visible = False

        def deiconify(self):
            self.visible = True

        def geometry(self, value):
            self.geometry_value = value

        def destroy(self):
            self.destroyed = True

    class FakeCanvas:
        def __init__(self, _window, **options):
            self.options = options
            self.lines = []

        def pack(self):
            pass

        def create_line(self, *coordinates, **options):
            self.lines.append((coordinates, options))

    monkeypatch.setattr(app_module.tk, "Toplevel", FakeWindow)
    monkeypatch.setattr(app_module.tk, "Canvas", FakeCanvas)
    root = FakeRoot()
    indicator = app_module.ScheduledCursorIndicator(root)

    indicator.start()

    assert indicator._window.visible
    assert indicator._window.geometry_value == "22x22+124+224"
    assert indicator._canvas.options["background"] == "#FFD400"
    assert len(indicator._canvas.lines) == 2
    assert root.after_calls[0][0] == 40
    assert root.after_calls[1][0] == 500
    root.run(indicator._flash_job)
    assert not indicator._window.visible
    assert root.after_calls[-1][0] == 500

    indicator.stop()

    assert not indicator._active
    assert not indicator._window.visible
    assert not root.jobs
    indicator.destroy()
    assert indicator._window.destroyed


def test_initial_window_fits_or_scrolls_content_in_both_languages(monkeypatch):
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
    original_language = i18n.get_language()
    try:
        for language in ("en", "zh_HK"):
            i18n.set_language(language)
            try:
                window = app_module.LatencyApp()
            except app_module.tk.TclError as exc:
                pytest.skip(f"Tk display unavailable: {exc}")
            try:
                root = window.root
                root.update()
                assert root.title() == i18n.t("app_title")
                assert window.title_label.cget("text") == i18n.t(
                    "app_title"
                )
                assert len(window.path_frame.winfo_children()) == 2
                assert window.path_frame.winfo_children() == [
                    window.path_probe_title,
                    window.path_body,
                ]
                assert window.path_body.master is window.path_frame
                assert window.path_body.grid_info()["row"] == 1
                assert window.path_left.master is window.path_body
                assert window.path_average_card.master is window.path_body
                assert window.path_clock_card.master is window.path_body
                assert window.path_body.winfo_children() == [
                    window.path_left,
                    window.path_average_card,
                    window.path_clock_card,
                ]
                assert window.path_clock_card.winfo_children() == [
                    window.path_clock_expression,
                    window.path_clock_result,
                ]
                assert window.path_body.grid_columnconfigure(0)[
                    "weight"
                ] == 0
                assert window.path_body.grid_columnconfigure(1)[
                    "weight"
                ] == 1
                assert window.path_left.grid_info()["row"] == 0
                assert window.path_left.grid_info()["column"] == 0
                if window._path_panel_layout_mode == 0:
                    assert window.path_left.grid_info()["columnspan"] == 1
                    assert window.path_average_card.grid_info()["row"] == 0
                    assert window.path_average_card.grid_info()["column"] == 1
                    assert window.path_clock_card.grid_info()["row"] == 1
                    assert window.path_clock_card.grid_info()["columnspan"] == 2
                elif window._path_panel_layout_mode == 1:
                    assert window.path_average_card.grid_info()["row"] == 0
                    assert window.path_average_card.grid_info()["column"] == 1
                    assert window.path_clock_card.grid_info()["row"] == 1
                    assert window.path_clock_card.grid_info()["column"] == 0
                    assert window.path_clock_card.grid_info()["columnspan"] == 2
                else:
                    assert window.path_clock_card.grid_info()["row"] == 0
                    assert window.path_average_card.grid_info()["row"] == 0
                    assert window.path_average_card.grid_info()["column"] == 1
                    assert window.path_clock_card.grid_info()["column"] == 2
                    assert window.path_clock_card.winfo_rootx() >= (
                        window.path_average_card.winfo_rootx()
                        + window.path_average_card.winfo_width()
                    )
                window._hko_offset = 100.0
                window._hko_clock_requested = True
                window._time_value_var.set("2026-12-04 08:15:30.500")
                window._refresh_path_clock_panel()
                assert window._path_clock_result_var.get() == "08:15:30.500"
                assert window.path_clock_result.cget("style") == (
                    "KpiValue.TLabel"
                )
                assert window.path_clock_result.cget("style") == (
                    window.path_probe_average.cget("style")
                )
                clock_style = app_module.ttk.Style(root)
                clock_font = app_module.tkfont.Font(
                    root=root,
                    font=clock_style.lookup(
                        window.path_clock_result.cget("style"),
                        "font",
                    ),
                )
                average_font = app_module.tkfont.Font(
                    root=root,
                    font=clock_style.lookup(
                        window.path_probe_average.cget("style"),
                        "font",
                    ),
                )
                assert clock_font.actual("weight") == "bold"
                assert clock_font.actual("size") == average_font.actual(
                    "size"
                )
                assert clock_font.actual("weight") == average_font.actual(
                    "weight"
                )
                assert window.path_clock_result.winfo_ismapped()
                window._hko_clock_requested = False
                window._refresh_path_clock_panel()
                root.update_idletasks()
                assert window.path_clock_result.cget("style") == (
                    "KpiValue.TLabel"
                )
                assert window.path_clock_expression.winfo_ismapped()
                assert window.path_clock_result.winfo_ismapped()
                assert window.scheduled_click_time_entry.cget("validate") == (
                    "key"
                )
                assert window._validate_scheduled_time_edit(
                    "12:30:01.250", "1"
                )
                assert window._validate_scheduled_time_edit("12:3", "1")
                assert not window._validate_scheduled_time_edit(
                    "12:60", "1"
                )
                entry = window.scheduled_click_time_entry
                entry.insert(0, "12x")
                assert entry.get() == ""
                assert window.scheduled_click_time_hint.cget("text") == (
                    i18n.t("scheduled_click_time_invalid")
                )
                entry.insert(0, "12:3")
                entry.insert("end", "0:01.250")
                assert entry.get() == "12:30:01.250"
                window._update_scheduled_time_feedback()
                assert window.scheduled_click_time_hint.cget("text") == (
                    i18n.t("scheduled_click_time_valid")
                )
                window._scheduled_time_var.set("12:3")
                window._update_scheduled_time_feedback()
                assert window.scheduled_click_time_hint.cget("text") == (
                    i18n.t("scheduled_click_time_incomplete")
                )
                window._scheduled_time_var.set("12:60")
                window._update_scheduled_time_feedback()
                assert window.scheduled_click_time_hint.cget("text") == (
                    i18n.t("scheduled_click_time_invalid")
                )
                window._scheduled_time_var.set("")
                window._update_scheduled_time_feedback()
                assert window._path_clock_expression_var.get() == "—"
                assert window._path_clock_result_var.get() == "—"
                required = window._required_content_size()
                usable = window._screen_usable_size()
                actual = (root.winfo_width(), root.winfo_height())
                if (
                    required[0] > usable[0]
                    or required[1] > usable[1]
                    or actual[1] < required[1]
                ):
                    assert actual[0] <= usable[0]
                    assert actual[1] <= usable[1]
                    assert window._body_scrollbar.winfo_ismapped()
                else:
                    assert actual == required
                    assert not window._body_scrollbar.winfo_ismapped()
                assert window.time_prefix_label.master.winfo_ismapped()
                assert window.path_probe_text.winfo_ismapped()
                assert window.path_average_card.winfo_ismapped()
                assert window.path_probe_average.winfo_ismapped()
                assert window._path_probe_average_var.get() == "—"
                assert window._path_probe_average_unit_var.get() == ""
                assert not window.path_average_unit.winfo_ismapped()
                assert window.metrics_frame.winfo_ismapped()
                assert window._pips_canvas.winfo_ismapped()
                assert not hasattr(window, "metrics_heading_label")
                assert window.lan_frame.winfo_ismapped()
                assert window.part_i_label.winfo_ismapped()
                assert window.scheduled_click_separator.winfo_ismapped()
                assert window.scheduled_click_frame.winfo_ismapped()
                assert window.verdict_label.winfo_ismapped()
                assert window.chart_canvas.winfo_ismapped()
                assert window.status_label.winfo_ismapped()
            finally:
                window._on_close()
    finally:
        i18n.set_language(original_language)


def test_main_window_layout_scales_and_scrolls(monkeypatch):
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
    original_language = i18n.get_language()
    i18n.set_language("en")
    try:
        window = app_module.LatencyApp()
    except app_module.tk.TclError as exc:
        i18n.set_language(original_language)
        pytest.skip(f"Tk display unavailable: {exc}")

    original_scaling = float(window.root.tk.call("tk", "scaling"))
    try:
        root = window.root
        metric_keys = {"latest", "minimum", "maximum", "loss", "probes"}
        assert set(window.metric_labels) == metric_keys
        assert set(window.metric_value_labels) == metric_keys
        assert len({id(label) for label in window.metric_labels.values()}) == 5
        assert len(
            {id(label) for label in window.metric_value_labels.values()}
        ) == 5
        metric_cells = [
            label.master for label in window.metric_labels.values()
        ]
        assert len(metric_cells) == 5
        assert metric_cells[0] is window.metric_labels["latest"].master
        assert window.metric_labels["latest"].master.grid_info()["row"] == 0
        assert window.metric_labels["latest"].master.grid_info()["column"] == 0
        assert len(window.metrics_values_frame.grid_slaves(row=0)) == 3
        assert len(window.metrics_values_frame.grid_slaves(row=1)) == 3
        assert window.metric_labels["maximum"].master.grid_info()["row"] == 0
        assert window.metric_labels["loss"].master.grid_info()["row"] == 1
        assert window.metric_labels["probes"].master.grid_info()["row"] == 1
        assert window._pips_canvas.master is window.metrics_header_frame
        assert window.metrics_header_frame.master is window.metrics_frame
        assert window.metrics_values_frame.master is window.metrics_frame
        assert window.metrics_frame.master is window._body_frame
        assert not hasattr(window, "metrics_heading_label")
        ordered_widgets = [
            window.host_label.master,
            window.metrics_frame,
            window.scheduled_click_separator,
            window.scheduled_click_frame,
            window.path_frame,
            window.lan_frame,
            window.verdict_label,
            window.chart_canvas,
        ]
        packed_children = window._body_frame.pack_slaves()
        assert packed_children.index(window.mode_row) < packed_children.index(
            ordered_widgets[0]
        )
        order_start = packed_children.index(ordered_widgets[0])
        assert packed_children[
            order_start : order_start + len(ordered_widgets)
        ] == ordered_widgets
        child_widgets = window._body_frame.winfo_children()
        child_start = child_widgets.index(ordered_widgets[0])
        assert child_widgets[
            child_start : child_start + len(ordered_widgets)
        ] == ordered_widgets
        assert len({id(widget) for widget in packed_children}) == len(
            packed_children
        )
        assert window.time_prefix_label.master.winfo_class() == "TFrame"
        assert (
            window.time_value_label.master
            is window.time_prefix_label.master
        )
        assert window.time_prefix_label.master.master is (
            window.metrics_header_frame
        )
        assert window.time_prefix_label.master.pack_info()["side"] == "left"
        assert window.reset_button.master.master is (
            window.metrics_values_frame
        )
        assert window.reset_button.master.grid_info()["row"] == 1
        assert window.time_prefix_label.cget("style") == (
            "ClockLabel.TLabel"
        )
        assert window.time_value_label.cget("style") == (
            "ClockValue.TLabel"
        )
        window._time_value_var.set("2026-12-03 17:19:01.575")
        for language in ("en", "zh_HK"):
            i18n.set_language(language)
            window.retranslate_ui()
            root.update()
            style = app_module.ttk.Style(root)
            assert window.part_i_label.cget("text") == i18n.t(
                "part_i_title"
            )
            assert window.part_i_label.cget("style") == (
                "SectionHeading.TLabel"
            )
            assert window.mode_buttons_frame.master is window.mode_row
            assert (
                window.mode_buttons_frame.pack_info()["side"] == "right"
            )
            assert window.part_i_label.winfo_rootx() < (
                window.mode_buttons_frame.winfo_rootx()
            )
            assert all(
                button.master is window.mode_buttons_frame
                for button in window._mode_buttons.values()
            )
            assert str(
                window.scheduled_click_separator.cget("orient")
            ) == "horizontal"
            assert window.scheduled_click_frame.cget("text") == i18n.t(
                "scheduled_click_title"
            )
            assert window.scheduled_click_area_button.winfo_class() == (
                "TButton"
            )
            assert window.scheduled_click_area_button.cget("text") == (
                i18n.t("scheduled_click_select_area")
            )
            assert window.scheduled_click_separator.winfo_y() < (
                window.scheduled_click_frame.winfo_y()
            )
            assert window.scheduled_click_arm_button.cget("text") == i18n.t(
                "scheduled_click_arm"
            )
            assert window.scheduled_click_test_button.cget("text") == i18n.t(
                "scheduled_click_test"
            )
            assert window.scheduled_click_time_entry.grid_info()["row"] == 0
            assert window.scheduled_click_time_hint.grid_info()["row"] == 0
            assert (
                window.scheduled_click_time_entry.winfo_x()
                < window.scheduled_click_time_hint.winfo_x()
            )
            assert (
                abs(
                    window.scheduled_click_time_entry.winfo_y()
                    - window.scheduled_click_time_hint.winfo_y()
                )
                <= 6
            )
            assert (
                window.scheduled_click_time_entry.winfo_width()
                <= window.scheduled_click_frame.winfo_width() // 2
            )
            assert window.scheduled_click_area_button.grid_info()["row"] == 1
            assert window.scheduled_click_area_label.grid_info()["row"] == 1
            assert (
                window.scheduled_click_area_button.winfo_x()
                < window.scheduled_click_area_label.winfo_x()
            )
            assert (
                abs(
                    window.scheduled_click_area_button.winfo_y()
                    - window.scheduled_click_area_label.winfo_y()
                )
                <= 6
            )
            assert (
                window.scheduled_click_arm_button.master
                is window.scheduled_click_actions
            )
            assert (
                window.scheduled_click_test_button.master
                is window.scheduled_click_actions
            )
            assert (
                abs(
                    window.scheduled_click_arm_button.winfo_y()
                    - window.scheduled_click_test_button.winfo_y()
                )
                <= 2
            )
            assert (
                window.scheduled_click_arm_button.winfo_x()
                < window.scheduled_click_test_button.winfo_x()
            )
            assert window.scheduled_click_actions.grid_info()["row"] == 2
            assert window.metrics_frame.winfo_ismapped()
            assert window._pips_canvas.winfo_ismapped()
            assert window.path_frame.cget("style") == (
                "SectionTitle.TLabelframe"
            )
            assert window.lan_frame.cget("style") == (
                "SectionTitle.TLabelframe"
            )
            for style_name in (
                "SectionTitle.TLabelframe.Label",
                "SectionHeading.TLabel",
            ):
                title_font = app_module.tkfont.Font(
                    root=root,
                    font=style.lookup(style_name, "font"),
                )
                assert title_font.actual("weight") == "bold"
                assert title_font.actual("size") == 10
                assert style.lookup(style_name, "foreground") == "#202020"

            def vertical_gap(above, below):
                return below.winfo_y() - (
                    above.winfo_y() + above.winfo_height()
                )

            assert (
                window.path_probe_text.cget("background")
                == app_module.PATH_PROBE_BACKGROUND
                == "#000000"
            )
            assert (
                window.path_probe_text.cget("foreground")
                == app_module.PATH_PROBE_FOREGROUND
                == "#00FF00"
            )
            assert window.metrics_frame.winfo_rooty() >= (
                window.host_label.master.winfo_rooty()
                + window.host_label.master.winfo_height()
            )
            first_metric_cell = window.metric_labels["latest"].master
            first_cell_offset = (
                first_metric_cell.winfo_rooty()
                - window.metrics_frame.winfo_rooty()
            )
            assert first_cell_offset < window.metrics_frame.winfo_height()
            metrics_to_lan_gap = vertical_gap(
                window.path_frame,
                window.lan_frame,
            )
            assert metrics_to_lan_gap >= 0
            _required_width, required_height = (
                window._required_content_size()
            )
            if root.winfo_height() >= required_height:
                assert not window._body_scrollbar.winfo_ismapped()
                assert all(
                    widget.winfo_ismapped()
                    for widget in window._body_frame.winfo_children()
                )
                assert window.status_label.winfo_ismapped()
        window._running.set()
        window._start_animations()
        window._probe_path_history = [
            {
                "index": index + 1,
                "value_ms": float(index),
                "dns_ms": 0.0,
                "status": "unavailable" if index == 2 else "ok",
                "monotonic": float(index),
                "failed": index == 2,
            }
            for index in range(8)
        ]
        window._probe_path_values = [
            float(index) for index in range(8) if index != 2
        ]
        window._probe_path_count = 8
        window._path_average_1way_ms = 26.0 / 7
        window._refresh_path_panel(recompute=False)

        for language in ("en", "zh_HK"):
            i18n.set_language(language)
            window.retranslate_ui()
            root.geometry("480x640")
            root.update()
            probe_text = window.path_probe_text.get("1.0", "end-1c")
            assert window.root.winfo_width() == 480
            assert window.root.winfo_height() == 640
            assert window._path_clock_stacked
            assert window.path_left.grid_info()["row"] == 0
            assert window.path_left.grid_info()["column"] == 0
            assert window.path_left.grid_info()["columnspan"] == 1
            assert window.path_average_card.grid_info()["row"] == 0
            assert window.path_average_card.grid_info()["column"] == 1
            assert window.path_average_card.grid_info()["columnspan"] == 1
            assert window.path_clock_card.grid_info()["row"] == 1
            assert window.path_clock_card.grid_info()["column"] == 0
            assert window.path_clock_card.grid_info()["columnspan"] == 2
            assert window.path_clock_card.grid_info()["pady"] == (6, 0)
            assert window.path_clock_expression.winfo_ismapped()
            assert window.path_clock_result.winfo_ismapped()
            assert window.path_clock_card.winfo_children() == [
                window.path_clock_expression,
                window.path_clock_result,
            ]
            assert window.path_body.grid_columnconfigure(0)["weight"] == 0
            assert window.path_body.grid_columnconfigure(1)["weight"] == 1
            assert window.metrics_header_frame.winfo_ismapped()
            assert window._pips_canvas.winfo_ismapped()
            assert window._part_i_pips_below_clock
            assert (
                window._pips_canvas.winfo_rooty()
                >= window.time_value_label.winfo_rooty()
                + window.time_value_label.winfo_height()
            )
            assert window.time_prefix_label.winfo_ismapped()
            assert window.time_value_label.winfo_ismapped()
            assert (
                window.time_prefix_label.winfo_y()
                == window.time_value_label.winfo_y()
            )
            time_panel = window.time_prefix_label.master
            style = app_module.ttk.Style(root)
            assert time_panel.cget("style") == "ClockPanel.TFrame"
            assert style.lookup(
                "ClockPanel.TFrame", "background"
            ) == app_module.KPI_CARD_BACKGROUND
            prefix_font = app_module.tkfont.Font(
                root=root, font=style.lookup("ClockLabel.TLabel", "font")
            )
            value_font = app_module.tkfont.Font(
                root=root, font=style.lookup("ClockValue.TLabel", "font")
            )
            assert prefix_font.actual("weight") == "bold"
            assert prefix_font.actual("size") == 10
            assert value_font.actual("weight") == "bold"
            assert value_font.actual("size") == 10
            assert (
                style.lookup("ClockValue.TLabel", "foreground")
                == app_module.KPI_VALUE_COLOR
            )
            assert (
                style.lookup("ClockValue.TLabel", "background")
                == app_module.KPI_CARD_BACKGROUND
            )
            assert (
                style.lookup("ClockLabel.TLabel", "foreground")
                == app_module.KPI_CAPTION_COLOR
            )
            prefix_width = prefix_font.measure(
                window.time_prefix_label.cget("text")
            )
            timestamp = window._time_value_var.get()
            assert len(timestamp) == 23
            timestamp_width = value_font.measure(timestamp)
            assert timestamp_width <= window.time_value_label.winfo_width()
            assert int(
                window.time_prefix_label.cget("wraplength")
            ) * max(
                1,
                window.time_prefix_label.winfo_height()
                // prefix_font.metrics("linespace"),
            ) >= prefix_width
            assert (
                window.time_prefix_label.winfo_x()
                + window.time_prefix_label.winfo_width()
                + 4
                + window.time_value_label.winfo_width()
                <= time_panel.winfo_width()
            )
            assert (
                window.time_value_label.winfo_x()
                + window.time_value_label.winfo_width()
                <= time_panel.winfo_width()
            )
            assert window.path_probe_title.winfo_ismapped()
            assert window.path_probe_average.winfo_ismapped()
            assert window.path_average_card.winfo_ismapped()
            assert window.path_average_caption.winfo_ismapped()
            assert window.path_average_flow.winfo_ismapped()
            assert window.path_average_unit.winfo_ismapped()
            assert window._path_probe_average_var.get() == "3.7"
            expected_unit = "ms" if language == "en" else "毫秒"
            assert window._path_probe_average_unit_var.get() == (
                expected_unit
            )
            assert window.path_average_caption.cget("text") == (
                i18n.t("path_average_caption")
            )
            assert window.path_average_flow.cget("text") == (
                i18n.t("path_average_flow")
            )
            value_font = app_module.tkfont.Font(
                root=root,
                font=style.lookup("KpiValue.TLabel", "font"),
            )
            assert value_font.actual("weight") == "bold"
            assert value_font.actual("size") == 24
            assert style.lookup("KpiValue.TLabel", "foreground") == (
                "#00E5FF"
            )
            assert value_font.measure(
                window._path_probe_average_var.get()
            ) <= window.path_probe_average.winfo_width()
            unit_font = app_module.tkfont.Font(
                root=root,
                font=style.lookup("KpiUnit.TLabel", "font"),
            )
            assert unit_font.measure(expected_unit) <= (
                window.path_average_unit.winfo_width()
            )
            assert window.path_average_card.winfo_width() <= (
                window.path_frame.winfo_width()
            )
            clock_font = app_module.tkfont.Font(
                root=root,
                font=style.lookup("KpiValue.TLabel", "font"),
            )
            for label, variable in (
                (
                    window.path_clock_expression,
                    window._path_clock_expression_var,
                ),
                (
                    window.path_clock_result,
                    window._path_clock_result_var,
                ),
            ):
                assert label.winfo_height() >= label.winfo_reqheight() - 1
                assert clock_font.measure(variable.get()) <= (
                    int(label.cget("wraplength"))
                    * max(
                        1,
                        label.winfo_height()
                        // clock_font.metrics("linespace"),
                    )
                )
                assert label.winfo_rootx() >= (
                    window.path_clock_card.winfo_rootx()
                )
                assert label.winfo_rootx() + label.winfo_width() <= (
                    window.path_clock_card.winfo_rootx()
                    + window.path_clock_card.winfo_width()
                )
            for label in (
                window.path_average_caption,
                window.path_average_flow,
            ):
                assert label.winfo_width() <= (
                    window.path_average_card.winfo_width()
                )
                assert label.winfo_height() >= (
                    label.winfo_reqheight() - 1
                )
            assert window.path_probe_scrollbar.winfo_ismapped()
            assert window.path_probe_text.yview()[0] > 0
            assert window.path_probe_text.winfo_height() >= (
                window.path_probe_text.winfo_reqheight() - 1
            )
            for widget in (
                window.path_probe_title,
                window.verdict_label,
                window.status_label,
            ):
                assert widget.winfo_height() >= (
                    widget.winfo_reqheight() - 1
                )
            assert window.chart_canvas.winfo_height() >= 120
            assert "▶" in probe_text
            assert i18n.t("path_probe_failed_marker") in probe_text
            assert "8" in window._path_probe_title_var.get()
            list_font = app_module.tkfont.Font(
                root=root,
                font=window.path_probe_text.cget("font"),
            )
            assert list_font.measure("▶") > 0
            longest_line = max(probe_text.splitlines(), key=list_font.measure)
            assert list_font.measure(longest_line) <= 430

        for scaling in (1.33, 1.67, 2.0):
            root.tk.call("tk", "scaling", scaling)
            for language in ("en", "zh_HK"):
                i18n.set_language(language)
                window.retranslate_ui()
                root.geometry("480x640")
                root.update_idletasks()
                root.update()
                style = app_module.ttk.Style(root)

                screen_width = root.winfo_screenwidth()
                screen_height = root.winfo_screenheight()
                maximum_width, maximum_height = root.wm_maxsize()
                assert root.winfo_ismapped()
                assert root.winfo_width() <= maximum_width
                assert root.winfo_height() <= maximum_height
                assert (
                    root.winfo_rootx() + root.winfo_width()
                    <= screen_width
                )
                assert (
                    root.winfo_rooty() + root.winfo_height()
                    <= screen_height
                )

                assert window.status_label.winfo_ismapped()
                assert window.status_label.winfo_height() >= (
                    window.status_label.winfo_reqheight() - 1
                )
                assert window.chart_canvas.winfo_height() >= 120
                assert window.chart_canvas.master is window._body_frame
                for style_name in (
                    "SectionTitle.TLabelframe.Label",
                    "SectionHeading.TLabel",
                ):
                    title_font = app_module.tkfont.Font(
                        root=root,
                        font=style.lookup(style_name, "font"),
                    )
                    assert title_font.actual("weight") == "bold"
                    assert title_font.actual("size") == 10
                kpi_font = app_module.tkfont.Font(
                    root=root,
                    font=style.lookup("KpiValue.TLabel", "font"),
                )
                assert kpi_font.actual("weight") == "bold"
                assert kpi_font.actual("size") == 24
                assert style.lookup("KpiValue.TLabel", "foreground") == (
                    "#00E5FF"
                )
                for widget in (
                    window.title_label,
                    window.subtitle_label,
                    window.lang_button,
                    window.part_i_label,
                    *window._mode_buttons.values(),
                    window.host_label,
                    window.interval_label,
                    window.reset_button,
                    window.start_button,
                    window.metrics_header_frame,
                    window.metrics_frame,
                    window._pips_canvas,
                    window.time_prefix_label,
                    window.scheduled_click_separator,
                    window.scheduled_click_frame,
                    window.scheduled_click_arm_button,
                    window.lan_frame,
                    window.path_frame,
                    window.verdict_label,
                    window.chart_canvas,
                    window.help_button,
                ):
                    assert widget.winfo_ismapped()

                expected_scrollbar = (
                    window._body_frame.winfo_reqheight()
                    > window._body_canvas.winfo_height() + 1
                )
                assert (
                    bool(window._body_scrollbar.winfo_ismapped())
                    is expected_scrollbar
                )

                root.geometry("480x480")
                root.update_idletasks()
                root.update()
                assert window.path_average_card.winfo_ismapped()
                assert window.path_average_caption.winfo_ismapped()
                assert window.path_average_flow.winfo_ismapped()
                assert window.path_probe_average.winfo_ismapped()
                assert window.path_average_unit.winfo_ismapped()
                assert window.path_average_card.winfo_width() <= (
                    window.path_frame.winfo_width()
                )
                assert all(
                    label.winfo_height() >= label.winfo_reqheight() - 1
                    for label in (
                        window.path_average_caption,
                        window.path_average_flow,
                        window.path_clock_expression,
                        window.path_clock_result,
                    )
                )
                assert window.path_left.grid_info()["row"] == 0
                assert window.path_average_card.grid_info()["row"] == 0
                assert window.path_average_card.grid_info()["column"] == 1
                assert window.path_clock_card.grid_info()["row"] == 1
                assert window.path_clock_card.grid_info()["columnspan"] == 2
                assert window.path_body.grid_columnconfigure(0)[
                    "weight"
                ] == 0
                assert window.path_body.grid_columnconfigure(1)[
                    "weight"
                ] == 1
                bounds = window._body_canvas.bbox("all")
                assert bounds is not None
                assert (
                    bounds[3] - bounds[1]
                    == window._body_frame.winfo_reqheight()
                )
                assert window.status_label.winfo_height() >= (
                    window.status_label.winfo_reqheight() - 1
                )
                assert window.chart_canvas.winfo_height() >= 120
                assert window._body_scrollbar.winfo_ismapped()

                cached_metrics = tuple(
                    variable.get()
                    for variable in window._metric_vars.values()
                )
                cached_path = dict(window._path_metrics)
                flash_job = window._flash_job
                pips_job = window._pips_job
                pip_step = window._pip_step
                pip_colors = [
                    window._pips_canvas.itemcget(
                        f"pip{index}", "fill"
                    )
                    for index in range(pulse.PIP_COUNT)
                ]

                window._toggle_language()

                assert tuple(
                    variable.get()
                    for variable in window._metric_vars.values()
                ) == cached_metrics
                assert window._path_metrics == cached_path
                assert window._flash_job == flash_job
                assert window._pips_job == pips_job
                assert window._pip_step == pip_step
                assert [
                    window._pips_canvas.itemcget(
                        f"pip{index}", "fill"
                    )
                    for index in range(pulse.PIP_COUNT)
                ] == pip_colors
                assert window.status_label.winfo_ismapped()
                assert window.status_label.winfo_height() >= (
                    window.status_label.winfo_reqheight() - 1
                )

        window._open_help()
        assert window._help_text is not None
        assert window._main_scroll_tag not in (
            window._help_text.bindtags()
        )
    finally:
        try:
            window.root.tk.call("tk", "scaling", original_scaling)
        except app_module.tk.TclError:
            pass
        try:
            window._on_close()
        except app_module.tk.TclError:
            pass
        i18n.set_language(original_language)
