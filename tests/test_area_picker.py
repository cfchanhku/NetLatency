from types import SimpleNamespace

import area_picker


class FakeMaster:
    def winfo_vrootx(self):
        return -1280

    def winfo_vrooty(self):
        return -120

    def winfo_vrootwidth(self):
        return 3200

    def winfo_vrootheight(self):
        return 1200

    def winfo_screenwidth(self):
        return 1920

    def winfo_screenheight(self):
        return 1080


class FakeCanvas:
    def __init__(self, rootx=0, rooty=0):
        self.coordinates = {}
        self.options = {}
        self.raised = []
        self.rootx = rootx
        self.rooty = rooty

    def coords(self, item_id, *coordinates):
        self.coordinates[item_id] = coordinates

    def winfo_rootx(self):
        return self.rootx

    def winfo_rooty(self):
        return self.rooty

    def itemconfigure(self, item_id, **options):
        self.options[item_id] = options

    def tag_raise(self, item_id):
        self.raised.append(item_id)


def test_virtual_screen_bounds_uses_windows_virtual_desktop_metrics(
    monkeypatch,
):
    metrics = {76: -1920, 77: 0, 78: 3840, 79: 1080}
    user32 = SimpleNamespace(GetSystemMetrics=lambda metric: metrics[metric])
    monkeypatch.setattr(area_picker.sys, "platform", "win32")
    monkeypatch.setattr(
        area_picker.ctypes,
        "windll",
        SimpleNamespace(user32=user32),
        raising=False,
    )

    assert area_picker.virtual_screen_bounds(FakeMaster()) == (
        -1920,
        0,
        3840,
        1080,
    )


def test_windows_picker_enables_per_monitor_v2_dpi_awareness(monkeypatch):
    class FakeFunction:
        def __call__(self, context):
            self.context = context
            return 1

    set_thread_context = FakeFunction()
    user32 = SimpleNamespace(
        SetThreadDpiAwarenessContext=set_thread_context
    )
    monkeypatch.setattr(area_picker.sys, "platform", "win32")
    monkeypatch.setattr(
        area_picker.ctypes,
        "windll",
        SimpleNamespace(user32=user32),
        raising=False,
    )

    area_picker.enable_windows_per_monitor_dpi_awareness()

    assert set_thread_context.context.value == (
        area_picker._PER_MONITOR_AWARE_V2.value
    )


def test_windows_picker_sets_and_verifies_physical_window_bounds(monkeypatch):
    observed = {}

    def set_window_pos(hwnd, insert_after, x, y, width, height, flags):
        observed["hwnd"] = hwnd.value
        observed["insert_after"] = insert_after.value
        observed["flags"] = flags
        observed["bounds"] = (x, y, x + width, y + height)
        return 1

    def get_window_rect(_hwnd, rect_pointer):
        rect = rect_pointer._obj
        rect.left, rect.top, rect.right, rect.bottom = observed["bounds"]
        return 1

    user32 = SimpleNamespace(
        SetWindowPos=set_window_pos,
        GetWindowRect=get_window_rect,
    )
    monkeypatch.setattr(
        area_picker.ctypes,
        "windll",
        SimpleNamespace(user32=user32),
        raising=False,
    )

    area_picker._position_windows_window(123, -1920, -120, 3840, 1200)

    assert observed == {
        "hwnd": 123,
        "insert_after": area_picker.ctypes.c_void_p(-1).value,
        "flags": 0x0010 | 0x0040,
        "bounds": (-1920, -120, 1920, 1080),
    }


def test_virtual_screen_bounds_uses_tk_virtual_root_on_macos(monkeypatch):
    expected = (-2560, -180, 4480, 1620)
    monkeypatch.setattr(area_picker.sys, "platform", "darwin")
    monkeypatch.setattr(
        area_picker,
        "_mac_virtual_screen_bounds",
        lambda: expected,
    )

    assert area_picker.virtual_screen_bounds(FakeMaster()) == expected


def test_virtual_screen_bounds_falls_back_to_tk_virtual_root(monkeypatch):
    monkeypatch.setattr(area_picker.sys, "platform", "linux")

    assert area_picker.virtual_screen_bounds(FakeMaster()) == (
        -1280,
        -120,
        3200,
        1200,
    )


def test_pointer_indicator_tracks_cursor_with_circle_and_crosshair():
    picker = object.__new__(area_picker.AreaPicker)
    picker._pointer_indicator_ids = (1, 2, 3)
    picker.canvas = FakeCanvas()

    picker._on_pointer_motion(SimpleNamespace(x=100, y=50))

    assert picker.canvas.coordinates == {
        1: (80.0, 30.0, 120.0, 70.0),
        2: (92.0, 50.0, 108.0, 50.0),
        3: (100.0, 42.0, 100.0, 58.0),
    }
    assert picker.canvas.options == {
        1: {"state": "normal"},
        2: {"state": "normal"},
        3: {"state": "normal"},
    }
    assert picker.canvas.raised == [1, 2, 3]


def test_confirm_offsets_area_with_canvas_screen_coordinates():
    picker = object.__new__(area_picker.AreaPicker)
    picker._finished = False
    picker._bounds = (10.0, 20.0, 30.0, 50.0)
    picker.canvas = FakeCanvas(rootx=-1910, rooty=-80)
    result = []
    picker._callback = result.append
    picker._finish = lambda: setattr(picker, "_finished", True)

    picker._confirm()

    assert result == [(-1900, -60, -1880, -30)]


def test_cancel_api_uses_escape_callback_and_finishes_picker():
    picker = object.__new__(area_picker.AreaPicker)
    picker._finished = False
    cancelled = []
    picker._on_cancel = lambda: cancelled.append(True)
    picker._finish = lambda: setattr(picker, "_finished", True)

    picker.cancel()

    assert picker._finished is True
    assert cancelled == [True]
    assert picker._cancel() == "break"
    assert cancelled == [True]


def test_picker_initializes_indicators_and_input_bindings(monkeypatch):
    class FakeCanvas:
        def __init__(self, *_args, **_kwargs):
            self.bindings = {}
            self._next_id = 0

        def pack(self, **_kwargs):
            pass

        def create_oval(self, *_args, **_kwargs):
            self._next_id += 1
            return self._next_id

        def create_line(self, *_args, **_kwargs):
            self._next_id += 1
            return self._next_id

        def bind(self, sequence, callback):
            self.bindings[sequence] = callback

        def focus_set(self):
            pass

    def fake_toplevel_init(self, _master):
        self.bindings = {}

    def fake_bind(self, sequence, callback):
        self.bindings[sequence] = callback

    monkeypatch.setattr(area_picker.sys, "platform", "linux")
    monkeypatch.setattr(
        area_picker,
        "enable_windows_per_monitor_dpi_awareness",
        lambda: None,
    )
    monkeypatch.setattr(
        area_picker,
        "virtual_screen_bounds",
        lambda _master: (-1920, -120, 3840, 1200),
    )
    monkeypatch.setattr(area_picker.tk, "Canvas", FakeCanvas)
    monkeypatch.setattr(
        area_picker.tk.Toplevel, "__init__", fake_toplevel_init
    )
    for method in (
        "overrideredirect",
        "configure",
        "attributes",
        "geometry",
        "update_idletasks",
        "protocol",
        "lift",
        "focus_force",
    ):
        monkeypatch.setattr(
            area_picker.tk.Toplevel,
            method,
            lambda self, *_args, **_kwargs: None,
        )
    monkeypatch.setattr(area_picker.tk.Toplevel, "bind", fake_bind)

    picker = area_picker.AreaPicker(object(), lambda _coordinates: None)

    assert picker._pointer_indicator_ids == (1, 2, 3)
    assert {
        "<Motion>",
        "<ButtonPress-1>",
        "<B1-Motion>",
        "<ButtonRelease-1>",
        "<Double-Button-1>",
    } <= picker.canvas.bindings.keys()
    assert {"<Return>", "<Escape>"} <= picker.bindings.keys()
