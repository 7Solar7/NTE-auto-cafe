"""VisionModule — template matching, HSV color detection, error banners, scene stability."""
from __future__ import annotations

import logging
import os
import time
from enum import Enum

import cv2
import numpy as np

from config import AppConfig
from modules.utils import pixel_to_ratio

log = logging.getLogger(__name__)

DEBUG_SCREENSHOT_DIR = "screenshots"


class OrderType(Enum):
    RED = "red"
    OTHER = "other"


class VisionModule:
    """Computer-vision pipeline for the NTE Cafe mini-game."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._template_cache: dict[str, np.ndarray] = {}
        self._prev_positions: dict[str, tuple[float, float]] = {}

    # ── Template loading ──────────────────────────────────────────────

    def _load_template(self, element_type: str) -> np.ndarray | None:
        """Load a template from disk, with in-memory caching."""
        if element_type in self._template_cache:
            return self._template_cache[element_type]

        path = os.path.join(self.config.templates_dir, f"{element_type}.png")
        if not os.path.exists(path):
            log.debug("Template not found: %s", path)
            return None
        tpl = cv2.imread(path, cv2.IMREAD_COLOR)
        if tpl is None:
            log.warning("Failed to read template: %s", path)
            return None
        self._template_cache[element_type] = tpl
        return tpl

    # ── Multi-scale template matching ─────────────────────────────────

    def detect_ui_element(
        self, frame: np.ndarray, element_type: str
    ) -> tuple[float, float, float] | None:
        tpl = self._load_template(element_type)
        if tpl is None:
            return None

        h_frame, w_frame = frame.shape[:2]
        scales = [0.5, 0.75, 1.0, 1.25, 1.5]
        best: tuple[float, float, float] | None = None

        for scale in scales:
            sw = int(tpl.shape[1] * scale)
            sh = int(tpl.shape[0] * scale)
            if sw < 10 or sh < 10:
                continue
            if sw > w_frame or sh > h_frame:
                continue
            resized = cv2.resize(tpl, (sw, sh), interpolation=cv2.INTER_AREA)
            result = cv2.matchTemplate(frame, resized, cv2.TM_CCOEFF_NORMED)
            _, max_val, _, max_loc = cv2.minMaxLoc(result)
            if max_val >= self.config.template_threshold:
                cx = max_loc[0] + sw // 2
                cy = max_loc[1] + sh // 2
                rx, ry = pixel_to_ratio(cx, cy, w_frame, h_frame)
                if best is None or max_val > best[2]:
                    best = (rx, ry, float(max_val))

        if best is None:
            log.debug("detect_ui_element(%s): no match above %.2f", element_type, self.config.template_threshold)

        return best

    # ── HSV colour detection (fallback) ───────────────────────────────

    def detect_ui_element_by_color(
        self, frame: np.ndarray, element_type: str
    ) -> tuple[float, float, float] | None:
        """HSV-based colour detection fallback.

        Currently supports ``"red_carton"`` and ``"order_red"`` element types
        via the red HSV ranges in config.

        Returns ``(x_ratio, y_ratio, confidence)`` or ``None``.
        """
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        low1 = np.array(self.config.hsv_low_red1, dtype=np.uint8)
        high1 = np.array(self.config.hsv_high_red1, dtype=np.uint8)
        low2 = np.array(self.config.hsv_low_red2, dtype=np.uint8)
        high2 = np.array(self.config.hsv_high_red2, dtype=np.uint8)
        mask = cv2.inRange(hsv, low1, high1) | cv2.inRange(hsv, low2, high2)

        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        if not contours:
            return None

        h_frame, w_frame = frame.shape[:2]
        largest = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(largest)
        if area < 500:
            return None

        x, y, w, h = cv2.boundingRect(largest)
        cx = x + w // 2
        cy = y + h // 2
        rx, ry = pixel_to_ratio(cx, cy, w_frame, h_frame)
        confidence = min(1.0, area / 10000.0)
        return (rx, ry, confidence)

    # ── Error / banner detection ──────────────────────────────────────

    def detect_error_banner(self, frame: np.ndarray) -> bool:
        for name in ("error_banner", "disconnect"):
            if self.detect_ui_element(frame, name) is not None:
                return True
        return False

    # ── Scene stability ───────────────────────────────────────────────

    def is_scene_stable(
        self,
        frame: np.ndarray,
        prev_frame: np.ndarray | None,
        element_type: str,
        stability_threshold: float = 5.0,
    ) -> bool:
        """Compare template-match positions across frames for stability."""
        if prev_frame is None:
            return True
        cur = self.detect_ui_element(frame, element_type)
        prev = self._prev_positions.get(element_type)
        if cur is None:
            return False
        self._prev_positions[element_type] = (cur[0], cur[1])
        if prev is None:
            return True
        dist = ((cur[0] - prev[0]) ** 2 + (cur[1] - prev[1]) ** 2) ** 0.5
        return dist < stability_threshold / 1000.0  # normalise for ratio coords

    # ── Order detection ───────────────────────────────────────────────

    def detect_order_bubble(self, frame: np.ndarray) -> str | None:
        red_match = self.detect_ui_element(frame, "order_bubble")
        log.debug("detect_order_bubble: order_bubble match=%s", red_match is not None)
        if red_match is not None:
            if self.config.save_screenshots:
                blank_mask = np.zeros(frame.shape[:2], dtype=np.uint8)
                self._save_debug_frame(frame, blank_mask, -1)
            return "red"

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        low1 = np.array(self.config.hsv_low_red1, dtype=np.uint8)
        high1 = np.array(self.config.hsv_high_red1, dtype=np.uint8)
        low2 = np.array(self.config.hsv_low_red2, dtype=np.uint8)
        high2 = np.array(self.config.hsv_high_red2, dtype=np.uint8)
        red_mask = cv2.inRange(hsv, low1, high1) | cv2.inRange(hsv, low2, high2)
        red_pixels = cv2.countNonZero(red_mask)
        log.debug("detect_order_bubble: HSV red pixels=%d (threshold=500)", red_pixels)

        if self.config.save_screenshots:
            self._save_debug_frame(frame, red_mask, red_pixels)

        if red_pixels > 500:
            return "red"

        return None

    def _save_debug_frame(self, frame: np.ndarray, red_mask: np.ndarray, red_pixels: int) -> None:
        os.makedirs(DEBUG_SCREENSHOT_DIR, exist_ok=True)
        ts = int(time.time() * 1000)
        overlay = frame.copy()
        overlay[red_mask > 0] = [0, 0, 255]
        blended = cv2.addWeighted(frame, 0.6, overlay, 0.4, 0)
        path = os.path.join(DEBUG_SCREENSHOT_DIR, f"debug_order_{ts}_rpx{red_pixels}.png")
        cv2.imwrite(path, blended)
        log.debug("Debug screenshot saved: %s", path)

    # ── ROI helper ────────────────────────────────────────────────────

    @staticmethod
    def extract_roi(
        frame: np.ndarray,
        roi_dict: dict[str, float],
    ) -> np.ndarray:
        """Extract a sub-image using a ratio-based ROI dict.

        ``roi_dict`` keys: ``x_ratio``, ``y_ratio``, ``w_ratio``, ``h_ratio``
        (all floats 0.0–1.0).
        """
        h, w = frame.shape[:2]
        x = int(roi_dict.get("x_ratio", 0.0) * w)
        y = int(roi_dict.get("y_ratio", 0.0) * h)
        rw = int(roi_dict.get("w_ratio", 1.0) * w)
        rh = int(roi_dict.get("h_ratio", 1.0) * h)
        return frame[y : y + rh, x : x + rw]


if __name__ == "__main__":
    cfg = AppConfig()
    vm = VisionModule(cfg)
    # Smoke-test: detect on a blank frame should return None
    blank = np.zeros((1080, 1920, 3), dtype=np.uint8)
    assert vm.detect_ui_element(blank, "nonexistent") is None
    assert vm.detect_error_banner(blank) is False
    assert vm.detect_order_bubble(blank) is None
    print("VisionModule smoke OK")
