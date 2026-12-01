import pytest

pytest.importorskip("_tkinter")

import app as app_module
import i18n
import pulse


def test_main_window_layout_scales_and_scrolls():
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
        window._metric_vars["average"].set("42.5 ms")
        window._running.set()
        window._start_animations()

        for scaling in (1.33, 1.67, 2.0):
            root.tk.call("tk", "scaling", scaling)
            for language in ("en", "zh_HK"):
                i18n.set_language(language)
                window.retranslate_ui()
                root.update_idletasks()
                root.update()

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
                for widget in (
                    window.title_label,
                    window.subtitle_label,
                    window.lang_button,
                    *window._mode_buttons.values(),
                    window.host_label,
                    window.interval_label,
                    window.reset_button,
                    window.start_button,
                    window.metrics_frame,
                    window._pips_canvas,
                    window.time_prefix_label,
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
