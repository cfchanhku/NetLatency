import pytest

import pulse


def test_pip_states_fill_cumulatively_and_hold_full():
    assert pulse.pip_states(0) == [True, False, False, False, False, False]
    assert pulse.pip_states(2) == [True, True, True, False, False, False]
    assert pulse.pip_states(5) == [True] * pulse.PIP_COUNT
    assert pulse.pip_states(6) == [True] * pulse.PIP_COUNT
    assert pulse.pip_states(7) == pulse.pip_states(0)
    assert pulse.pip_states(13) == pulse.pip_states(6)
    assert pulse.pip_states(-1) == pulse.pip_states(0)
    assert pulse.pip_states(0, 0) == []
    assert pulse.pip_states(1, 3) == [True, True, False]

    for hold_full in (True, False):
        for count in (1, 3, pulse.PIP_COUNT):
            for step in range(-1, count * 2 + 2):
                assert len(
                    pulse.pip_states(step, count, hold_full=hold_full)
                ) == count


def test_pip_states_can_skip_the_full_hold_step():
    assert pulse.pip_states(5, hold_full=False) == [True] * pulse.PIP_COUNT
    assert pulse.pip_states(6, hold_full=False) == pulse.pip_states(
        0, hold_full=False
    )
    assert len(pulse.pip_states(5, hold_full=False)) == pulse.PIP_COUNT


def test_next_flash_state_toggles():
    assert pulse.next_flash_state(True) is False
    assert pulse.next_flash_state(False) is True


def test_start_retranslate_stop_restart_and_close_lifecycle(monkeypatch):
    import tkinter as tk
    import tkinter.font as tkfont

    import app as app_module
    import i18n
    import report

    class FakeThread:
        def __init__(self, *args, **kwargs):
            self.name = kwargs.get("name")
            self.started = False

        def start(self):
            self.started = True

        def is_alive(self):
            return self.started

        def join(self, timeout=None):
            pass

    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    original_language = i18n.get_language()
    i18n.set_language("en")
    try:
        app = app_module.LatencyApp()
    except tk.TclError as exc:
        i18n.set_language(original_language)
        pytest.skip(f"Tk display unavailable: {exc}")

    def pip_colors():
        return [
            app._pips_canvas.itemcget(f"pip{index}", "fill")
            for index in range(pulse.PIP_COUNT)
        ]

    def assert_pips(expected_step):
        assert pip_colors() == [
            app_module.PIP_ACTIVE_COLOR
            if active
            else app_module.PIP_DEFAULT_COLOR
            for active in pulse.pip_states(expected_step)
        ]

    def assert_only_gateway_flashes(expected_style):
        assert app.gateway_rtt_line_label.cget("style") == expected_style
        assert all(
            label.cget("style") not in {"PulseOn.TLabel", "PulseOff.TLabel"}
            for label in app.metric_value_labels.values()
        )

    def run_next_tick(job_name, callback):
        job = getattr(app, job_name)
        assert job is not None
        app.root.after_cancel(job)
        setattr(app, job_name, None)
        callback()

    closed = False
    try:
        app.root.update()
        canvas = app._pips_canvas
        assert canvas.master is app.metrics_header_frame
        assert canvas.master.master is app.metrics_frame
        body_children = app._body_frame.pack_slaves()
        assert body_children.index(app.metrics_frame) < (
            body_children.index(app.scheduled_click_separator)
        )
        assert int(canvas.cget("width")) == 150
        assert int(canvas.cget("height")) == 24
        assert canvas.winfo_height() == 24
        assert canvas.master.winfo_height() >= canvas.winfo_height()
        assert app.root.winfo_width() > 0
        assert app.root.winfo_height() > 0
        assert app_module.PIP_DEFAULT_COLOR == "#999999"
        assert app_module.PIP_ACTIVE_COLOR == "#00a000"
        pip_coords = [
            canvas.coords(f"pip{index}")
            for index in range(pulse.PIP_COUNT)
        ]
        assert all(
            pytest.approx(coords[2] - coords[0]) == 5
            and pytest.approx(coords[3] - coords[1]) == 5
            for coords in pip_coords
        )
        assert all(
            pytest.approx(right[0] - left[2]) == 8
            for left, right in zip(pip_coords, pip_coords[1:])
        )
        assert pytest.approx(pip_coords[0][0]) == 40
        assert pytest.approx(pip_coords[-1][2]) == 110
        assert app._flash_job is None
        assert app._pips_job is None
        assert pip_colors() == [app_module.PIP_DEFAULT_COLOR] * pulse.PIP_COUNT
        assert set(app.metric_value_labels) == {
            "latest",
            "minimum",
            "maximum",
            "loss",
            "probes",
        }
        assert_only_gateway_flashes("PulseOn.TLabel")
        style = app_module.ttk.Style(app.root)
        assert style.lookup("PulseOn.TLabel", "foreground") == (
            app_module.PULSE_ON_COLOR
        )
        assert style.lookup("PulseOff.TLabel", "foreground") == (
            app_module.PULSE_OFF_COLOR
        )
        gateway_font = tkfont.Font(
            root=app.root,
            font=app.gateway_rtt_line_label.cget("font"),
        )
        assert gateway_font.actual("weight") == "bold"
        app.mode_var.set(report.MODE_MANUAL)
        app._host_var.set("example.com")
        app._start_monitoring()

        assert app._running.is_set()
        assert app._flash_job is not None
        assert app._pips_job is not None
        assert_pips(0)
        assert_only_gateway_flashes("PulseOn.TLabel")
        gateway_font = tkfont.Font(
            root=app.root,
            font=app.gateway_rtt_line_label.cget("font"),
        )
        assert gateway_font.actual("size") == 9
        assert gateway_font.actual("weight") == "bold"

        flash_job = app._flash_job
        pips_job = app._pips_job
        app._start_monitoring()
        assert app._flash_job == flash_job
        assert app._pips_job == pips_job

        run_next_tick("_flash_job", app._flash_tick)
        assert_only_gateway_flashes("PulseOff.TLabel")
        run_next_tick("_flash_job", app._flash_tick)
        assert_only_gateway_flashes("PulseOn.TLabel")

        for step in range(1, 4):
            run_next_tick("_pips_job", app._pip_tick)
            assert_pips(step)

        run_next_tick("_flash_job", app._flash_tick)
        assert_only_gateway_flashes("PulseOff.TLabel")
        current_pips = pip_colors()
        flash_job = app._flash_job
        pips_job = app._pips_job
        original_size = (
            app.root.winfo_width(),
            app.root.winfo_height(),
        )
        app._toggle_language()
        assert app._flash_job == flash_job
        assert app._pips_job == pips_job
        assert_only_gateway_flashes("PulseOff.TLabel")
        assert pip_colors() == current_pips
        assert app.root.winfo_width() >= original_size[0]
        assert app.root.winfo_height() >= original_size[1]
        usable_width, usable_height = app._screen_usable_size()
        assert app.root.winfo_width() <= usable_width
        assert app.root.winfo_height() <= usable_height

        app._stop()
        assert app._flash_job is None
        assert app._pips_job is None
        assert app._pip_step == 0
        assert pip_colors() == [app_module.PIP_DEFAULT_COLOR] * pulse.PIP_COUNT
        assert_only_gateway_flashes("PulseOn.TLabel")
        assert app._pip_step == 0

        app._reset()
        assert app._flash_job is None
        assert app._pips_job is None
        assert app._pip_step == 0
        assert pip_colors() == [app_module.PIP_DEFAULT_COLOR] * pulse.PIP_COUNT
        assert_only_gateway_flashes("PulseOn.TLabel")

        app._worker_thread = None
        app._host_var.set("example.com")
        app._start_monitoring()
        assert app._flash_job is not None
        assert app._pips_job is not None
        assert_pips(0)
        for step in range(1, pulse.PIP_COUNT * 2 + 3):
            run_next_tick("_pips_job", app._pip_tick)
            assert_pips(step)
        assert app._pip_step == pulse.PIP_COUNT * 2 + 3
        app._stop()
        assert app._pips_job is None
        assert app._pip_step == 0
        assert pip_colors() == [app_module.PIP_DEFAULT_COLOR] * pulse.PIP_COUNT

        app._worker_thread = None
        app._start_monitoring()
        assert app._pips_job is not None
        assert_pips(0)
        for step in range(1, 4):
            run_next_tick("_pips_job", app._pip_tick)
            assert_pips(step)
        app._on_close()
        closed = True
        assert app._flash_job is None
        assert app._pips_job is None
    finally:
        if not closed:
            try:
                if app.root.winfo_exists():
                    app._on_close()
            except tk.TclError:
                pass
        i18n.set_language(original_language)
