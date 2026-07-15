"""CaptureModule (mss) + InputModule (pydirectinput) for screen I/O."""
from __future__ import annotations

import ctypes
import logging
import random
import time

import mss
import numpy as np
import pydirectinput

from config import AppConfig
from modules.utils import jitter_coords, rand_range, ratio_to_pixel

log = logging.getLogger(__name__)

# Allow pydirectinput to work even when mouse is at screen corner
pydirectinput.FAILSAFE = False


# ── Foreground window check ───────────────────────────────────────────

def is_game_foreground(window_title: str) -> bool:
    """Return ``True`` if the foreground window title contains *window_title*."""
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        length = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, buf, length + 1)
        return window_title.lower() in buf.value.lower()
    except Exception:
        return False


# ── CaptureModule ─────────────────────────────────────────────────────

class CaptureModule:
    """Fast screen capture via :mod:`mss`."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._sct: mss.mss | None = None

    def _get_sct(self) -> mss.mss:
        if self._sct is None:
            self._sct = mss.mss()
        return self._sct

    def grab_frame(self, monitor_index: int | None = None) -> np.ndarray:
        """Grab a screenshot and return a BGR numpy array."""
        idx = monitor_index if monitor_index is not None else self.config.screen_index
        sct = self._get_sct()
        monitors = sct.monitors
        monitor = monitors[idx + 1] if idx + 1 < len(monitors) else monitors[1]
        raw = sct.grab(monitor)
        # mss returns BGRA — convert to BGR for OpenCV
        return np.array(raw)[:, :, :3]

    def get_screen_size(self, monitor_index: int | None = None) -> tuple[int, int]:
        """Return ``(width, height)`` for the given monitor."""
        idx = monitor_index if monitor_index is not None else self.config.screen_index
        sct = self._get_sct()
        monitors = sct.monitors
        monitor = monitors[idx + 1] if idx + 1 < len(monitors) else monitors[1]
        return monitor["width"], monitor["height"]

    def close(self) -> None:
        if self._sct is not None:
            self._sct.close()
            self._sct = None


# ── InputModule ───────────────────────────────────────────────────────

class InputModule:
    """Mouse + keyboard input via *pydirectinput* and :mod:`keyboard`."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def _humanize_delay(self) -> None:
        """Sleep for a random pre-click delay when humanization is on."""
        if self.config.humanize_input:
            time.sleep(rand_range(self.config.reaction_delay_min, self.config.reaction_delay_max))

    def move_and_click(
        self,
        x_ratio: float,
        y_ratio: float,
        screen_width: int,
        screen_height: int,
        button: str = "left",
    ) -> None:
        """Move the mouse to a ratio-based position and click.

        Applies humanization jitter and pre-click delay when enabled.
        """
        px, py = ratio_to_pixel(x_ratio, y_ratio, screen_width, screen_height)
        px += self.config.click_offset_x
        py += self.config.click_offset_y

        if self.config.humanize_input:
            px, py = jitter_coords(px, py, self.config.jitter_range)

        self._humanize_delay()
        pydirectinput.click(x=px, y=py, button=button)

    def press_key(self, key: str) -> None:
        """Send a single key press + release."""
        pydirectinput.press(key)

    def scroll(self, clicks: int) -> None:
        """Scroll the mouse wheel (*clicks* > 0 = up) via Win32 SendInput."""
        import ctypes
        INPUT_MOUSE = 0
        MOUSEEVENTF_WHEEL = 0x0800
        WHEEL_DELTA = 120

        class MOUSEINPUT(ctypes.Structure):
            _fields_ = [
                ("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
            ]

        class INPUT(ctypes.Structure):
            class _INPUT_UNION(ctypes.Union):
                _fields_ = [("mi", MOUSEINPUT)]
            _fields_ = [
                ("type", ctypes.c_ulong),
                ("union", _INPUT_UNION),
            ]

        inp = INPUT()
        inp.type = INPUT_MOUSE
        inp.union.mi.mouseData = clicks * WHEEL_DELTA
        inp.union.mi.dwFlags = MOUSEEVENTF_WHEEL
        ctypes.windll.user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(inp))
