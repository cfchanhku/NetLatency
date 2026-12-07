"""Borderless Tk overlay for selecting a resizable screen area."""

from __future__ import annotations

from collections.abc import Callable
import ctypes
import sys
import tkinter as tk


_HANDLE_SIZE = 10
_MIN_SIZE = 1
_POINTER_CIRCLE_RADIUS = 20
_CROSSHAIR_HALF_LENGTH = 8
_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
_HANDLE_POSITIONS = {
    "nw": (0.0, 0.0),
    "n": (0.5, 0.0),
    "ne": (1.0, 0.0),
    "e": (1.0, 0.5),
    "se": (1.0, 1.0),
    "s": (0.5, 1.0),
    "sw": (0.0, 1.0),
    "w": (0.0, 0.5),
}


class _CGPoint(ctypes.Structure):
    _fields_ = (("x", ctypes.c_double), ("y", ctypes.c_double))


class _CGSize(ctypes.Structure):
    _fields_ = (("width", ctypes.c_double), ("height", ctypes.c_double))


class _CGRect(ctypes.Structure):
    _fields_ = (("origin", _CGPoint), ("size", _CGSize))


class _WinRect(ctypes.Structure):
    _fields_ = (
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    )


def enable_windows_per_monitor_dpi_awareness() -> None:
    """Set the current UI thread to per-monitor-v2 awareness before Tk setup."""
    if sys.platform != "win32":
        return

    user32 = ctypes.windll.user32
    set_thread_context = getattr(
        user32, "SetThreadDpiAwarenessContext", None
    )
    if set_thread_context is not None:
        set_thread_context.argtypes = (ctypes.c_void_p,)
        set_thread_context.restype = ctypes.c_void_p
        if set_thread_context(_PER_MONITOR_AWARE_V2):
            return

    shcore = getattr(ctypes.windll, "shcore", None)
    if shcore is not None:
        set_process_awareness = getattr(
            shcore, "SetProcessDpiAwareness", None
        )
        if set_process_awareness is not None:
            set_process_awareness.argtypes = (ctypes.c_int,)
            set_process_awareness.restype = ctypes.c_long
            if set_process_awareness(2) == 0:
                return

            get_process_awareness = getattr(
                shcore, "GetProcessDpiAwareness", None
            )
            if get_process_awareness is not None:
                get_process_awareness.argtypes = (
                    ctypes.c_void_p,
                    ctypes.POINTER(ctypes.c_int),
                )
                get_process_awareness.restype = ctypes.c_long
                awareness = ctypes.c_int()
                process = ctypes.windll.kernel32.GetCurrentProcess()
                if (
                    get_process_awareness(
                        process, ctypes.byref(awareness)
                    )
                    == 0
                    and awareness.value == 2
                ):
                    return

    raise OSError("Could not enable per-monitor DPI awareness on Windows")


def _position_windows_window(
    hwnd: int, x: int, y: int, width: int, height: int
) -> None:
    """Set and verify a Tk window's physical virtual-desktop bounds."""
    user32 = ctypes.windll.user32
    set_window_pos = user32.SetWindowPos
    set_window_pos.argtypes = (
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_uint,
    )
    set_window_pos.restype = ctypes.c_int
    if not set_window_pos(
        ctypes.c_void_p(hwnd),
        ctypes.c_void_p(-1),
        x,
        y,
        width,
        height,
        0x0010 | 0x0040,
    ):
        raise OSError("SetWindowPos failed for the picker overlay")

    get_window_rect = user32.GetWindowRect
    get_window_rect.argtypes = (
        ctypes.c_void_p,
        ctypes.POINTER(_WinRect),
    )
    get_window_rect.restype = ctypes.c_int
    rect = _WinRect()
    if not get_window_rect(ctypes.c_void_p(hwnd), ctypes.byref(rect)):
        raise OSError("GetWindowRect failed for the picker overlay")
    actual = (rect.left, rect.top, rect.right, rect.bottom)
    expected = (x, y, x + width, y + height)
    if actual != expected:
        raise OSError(
            f"Picker window bounds {actual} do not match virtual desktop "
            f"bounds {expected}"
        )


def _mac_virtual_screen_bounds() -> tuple[int, int, int, int] | None:
    core_graphics = ctypes.CDLL(
        "/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics"
    )
    get_displays = core_graphics.CGGetActiveDisplayList
    get_displays.argtypes = (
        ctypes.c_uint32,
        ctypes.POINTER(ctypes.c_uint32),
        ctypes.POINTER(ctypes.c_uint32),
    )
    get_displays.restype = ctypes.c_int32
    display_count = ctypes.c_uint32()
    if get_displays(0, None, ctypes.byref(display_count)) != 0:
        return None
    if display_count.value == 0:
        return None

    displays = (ctypes.c_uint32 * display_count.value)()
    if (
        get_displays(
            display_count.value,
            displays,
            ctypes.byref(display_count),
        )
        != 0
    ):
        return None

    get_bounds = core_graphics.CGDisplayBounds
    get_bounds.argtypes = (ctypes.c_uint32,)
    get_bounds.restype = _CGRect
    bounds = [
        get_bounds(displays[index])
        for index in range(display_count.value)
    ]
    left = min(rect.origin.x for rect in bounds)
    top = min(rect.origin.y for rect in bounds)
    right = max(rect.origin.x + rect.size.width for rect in bounds)
    bottom = max(rect.origin.y + rect.size.height for rect in bounds)
    return round(left), round(top), round(right - left), round(bottom - top)


def virtual_screen_bounds(master: tk.Misc) -> tuple[int, int, int, int]:
    """Return the virtual desktop origin and size in screen coordinates."""
    if sys.platform == "win32":
        get_system_metrics = ctypes.windll.user32.GetSystemMetrics
        x = get_system_metrics(76)
        y = get_system_metrics(77)
        width = get_system_metrics(78)
        height = get_system_metrics(79)
        if width > 0 and height > 0:
            return x, y, width, height
    elif sys.platform == "darwin":
        bounds = _mac_virtual_screen_bounds()
        if bounds is not None:
            return bounds

    x = master.winfo_vrootx()
    y = master.winfo_vrooty()
    width = master.winfo_vrootwidth()
    height = master.winfo_vrootheight()
    if width > 0 and height > 0:
        return x, y, width, height
    return 0, 0, master.winfo_screenwidth(), master.winfo_screenheight()


class AreaPicker(tk.Toplevel):
    """Let the user draw, adjust, and confirm a rectangle on the desktop."""

    def __init__(
        self,
        master: tk.Misc,
        callback: Callable[[tuple[int, int, int, int]], None],
        on_cancel: Callable[[], None] | None = None,
    ) -> None:
        enable_windows_per_monitor_dpi_awareness()
        super().__init__(master)
        self._callback = callback
        self._on_cancel = on_cancel
        self._finished = False
        self._bounds: tuple[float, float, float, float] | None = None
        self._rectangle_id: int | None = None
        self._handle_ids: dict[str, int] = {}
        self._drag_mode: str | None = None
        self._active_handle: str | None = None
        self._anchor = (0.0, 0.0)
        self._start_bounds: tuple[float, float, float, float] | None = None
        self._pointer_indicator_ids: tuple[int, int, int] | None = None

        x, y, width, height = virtual_screen_bounds(master)
        self.overrideredirect(True)
        self.configure(background="#000000")
        self.attributes("-alpha", 0.3)
        self.attributes("-topmost", True)

        self.canvas = tk.Canvas(
            self,
            background="#000000",
            cursor="crosshair",
            highlightthickness=0,
            takefocus=True,
        )
        self.canvas.pack(fill="both", expand=True)
        self.geometry(f"{width}x{height}{x:+d}{y:+d}")
        self.update_idletasks()
        self._pointer_indicator_ids = (
            self.canvas.create_oval(
                0,
                0,
                0,
                0,
                fill="#ffff00",
                outline="#c9a900",
                stipple="gray50",
                state="hidden",
            ),
            self.canvas.create_line(
                0,
                0,
                0,
                0,
                fill="#ffff00",
                width=2,
                state="hidden",
            ),
            self.canvas.create_line(
                0,
                0,
                0,
                0,
                fill="#ffff00",
                width=2,
                state="hidden",
            ),
        )
        self.canvas.bind("<Motion>", self._on_pointer_motion)
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Double-Button-1>", self._on_double_click)
        self.bind("<Return>", self._confirm)
        self.bind("<Escape>", self._cancel)
        self.protocol("WM_DELETE_WINDOW", self._cancel)

        if sys.platform == "win32":
            _position_windows_window(
                self.winfo_id(), x, y, width, height
            )
            self.update_idletasks()

        self.lift()
        self.focus_force()
        self.canvas.focus_set()

    def _on_press(self, event: tk.Event) -> str:
        self._on_pointer_motion(event)
        point = self._point(event)
        self._anchor = point
        self._active_handle = self._hit_handle(*point)
        if self._active_handle is not None and self._bounds is not None:
            self._drag_mode = "resize"
            self._start_bounds = self._bounds
        elif self._bounds is not None and self._contains(*point):
            self._drag_mode = "move"
            self._start_bounds = self._bounds
        else:
            self._drag_mode = "draw"
            self._active_handle = None
            self._start_bounds = None
            self._bounds = (point[0], point[1], point[0], point[1])
            self._draw_selection()
        return "break"

    def _on_drag(self, event: tk.Event) -> str:
        self._on_pointer_motion(event)
        if self._drag_mode is None:
            return "break"
        x, y = self._point(event)
        if self._drag_mode == "draw":
            x1, y1 = self._anchor
            self._bounds = (min(x1, x), min(y1, y), max(x1, x), max(y1, y))
        elif self._drag_mode == "move" and self._start_bounds is not None:
            x1, y1, x2, y2 = self._start_bounds
            width, height = x2 - x1, y2 - y1
            dx, dy = x - self._anchor[0], y - self._anchor[1]
            left = min(max(0.0, x1 + dx), self._canvas_width() - width)
            top = min(max(0.0, y1 + dy), self._canvas_height() - height)
            self._bounds = (left, top, left + width, top + height)
        elif self._drag_mode == "resize" and self._start_bounds is not None:
            self._bounds = self._resized_bounds(x, y)
        self._draw_selection()
        return "break"

    def _on_pointer_motion(self, event: tk.Event) -> None:
        if self._pointer_indicator_ids is None:
            return
        x, y = float(event.x), float(event.y)
        radius = _POINTER_CIRCLE_RADIUS
        crosshair = _CROSSHAIR_HALF_LENGTH
        circle_id, horizontal_id, vertical_id = self._pointer_indicator_ids
        self.canvas.coords(
            circle_id, x - radius, y - radius, x + radius, y + radius
        )
        self.canvas.coords(
            horizontal_id, x - crosshair, y, x + crosshair, y
        )
        self.canvas.coords(
            vertical_id, x, y - crosshair, x, y + crosshair
        )
        for item_id in self._pointer_indicator_ids:
            self.canvas.itemconfigure(item_id, state="normal")
            self.canvas.tag_raise(item_id)

    def _on_release(self, _event: tk.Event) -> str:
        if self._drag_mode == "draw" and self._bounds is not None:
            x1, y1, x2, y2 = self._bounds
            if x2 - x1 < _MIN_SIZE or y2 - y1 < _MIN_SIZE:
                self._clear_selection()
        self._drag_mode = None
        self._active_handle = None
        self._start_bounds = None
        return "break"

    def _on_double_click(self, _event: tk.Event) -> str:
        self._confirm()
        return "break"

    def _point(self, event: tk.Event) -> tuple[float, float]:
        return (
            min(max(0.0, float(event.x)), float(self._canvas_width())),
            min(max(0.0, float(event.y)), float(self._canvas_height())),
        )

    def _canvas_width(self) -> int:
        return max(1, self.canvas.winfo_width())

    def _canvas_height(self) -> int:
        return max(1, self.canvas.winfo_height())

    def _contains(self, x: float, y: float) -> bool:
        if self._bounds is None:
            return False
        x1, y1, x2, y2 = self._bounds
        return x1 <= x <= x2 and y1 <= y <= y2

    def _hit_handle(self, x: float, y: float) -> str | None:
        if self._bounds is None:
            return None
        x1, y1, x2, y2 = self._bounds
        half = _HANDLE_SIZE
        for handle, (x_ratio, y_ratio) in _HANDLE_POSITIONS.items():
            hx = x1 + (x2 - x1) * x_ratio
            hy = y1 + (y2 - y1) * y_ratio
            if abs(x - hx) <= half and abs(y - hy) <= half:
                return handle
        return None

    def _resized_bounds(
        self, x: float, y: float
    ) -> tuple[float, float, float, float]:
        if self._start_bounds is None or self._active_handle is None:
            raise RuntimeError("resize has no active handle")
        x1, y1, x2, y2 = self._start_bounds
        handle = self._active_handle
        width, height = self._canvas_width(), self._canvas_height()
        if "w" in handle:
            x1 = min(max(0.0, x), x2 - _MIN_SIZE)
        if "e" in handle:
            x2 = max(min(float(width), x), x1 + _MIN_SIZE)
        if "n" in handle:
            y1 = min(max(0.0, y), y2 - _MIN_SIZE)
        if "s" in handle:
            y2 = max(min(float(height), y), y1 + _MIN_SIZE)
        return x1, y1, x2, y2

    def _draw_selection(self) -> None:
        if self._bounds is None:
            return
        x1, y1, x2, y2 = self._bounds
        if self._rectangle_id is None:
            self._rectangle_id = self.canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                outline="#00ff66",
                width=2,
                fill="#00ff66",
                stipple="gray25",
            )
        else:
            self.canvas.coords(self._rectangle_id, x1, y1, x2, y2)

        for handle, (x_ratio, y_ratio) in _HANDLE_POSITIONS.items():
            hx = x1 + (x2 - x1) * x_ratio
            hy = y1 + (y2 - y1) * y_ratio
            half = _HANDLE_SIZE / 2
            coords = (hx - half, hy - half, hx + half, hy + half)
            handle_id = self._handle_ids.get(handle)
            if handle_id is None:
                self._handle_ids[handle] = self.canvas.create_rectangle(
                    *coords,
                    fill="#ffffff",
                    outline="#003311",
                    width=1,
                )
            else:
                self.canvas.coords(handle_id, *coords)
        if self._pointer_indicator_ids is not None:
            for item_id in self._pointer_indicator_ids:
                self.canvas.tag_raise(item_id)

    def _clear_selection(self) -> None:
        if self._rectangle_id is not None:
            self.canvas.delete(self._rectangle_id)
            self._rectangle_id = None
        for handle_id in self._handle_ids.values():
            self.canvas.delete(handle_id)
        self._handle_ids.clear()
        self._bounds = None

    def _confirm(self, _event: tk.Event | None = None) -> str:
        if self._finished or self._bounds is None:
            return "break"
        x1, y1, x2, y2 = self._bounds
        if x2 - x1 < _MIN_SIZE or y2 - y1 < _MIN_SIZE:
            return "break"
        offset_x = self.canvas.winfo_rootx()
        offset_y = self.canvas.winfo_rooty()
        result = (
            round(x1 + offset_x),
            round(y1 + offset_y),
            round(x2 + offset_x),
            round(y2 + offset_y),
        )
        callback = self._callback
        self._finish()
        callback(result)
        return "break"

    def _cancel(self, _event: tk.Event | None = None) -> str:
        if not self._finished:
            callback = self._on_cancel
            self._finish()
            if callback is not None:
                callback()
        return "break"

    def cancel(self) -> None:
        """Cancel the active selection through the same path as Escape."""
        self._cancel()

    def _finish(self) -> None:
        self._finished = True
        self.destroy()
