"""SequenceBot — main state machine for NTE Cafe automation with retry-scumming."""
from __future__ import annotations

import logging
import threading
import time

from config import AppConfig
from terminal_bridge import TerminalBridge
from modules.io_module import CaptureModule, InputModule, is_game_foreground
from modules.logic import GameState, StepExecutor
from modules.session_manager import SessionManager
from modules.utils import parse_coord_dict
from modules.vision import VisionModule

log = logging.getLogger(__name__)


class SequenceBot:
    """Cafe mini-game bot using retry-scumming strategy.

    Only recognises red drink orders. Non-red orders trigger an immediate
    abort → rechallenge cycle. Two successful red drinks win the round.
    """

    def __init__(
        self,
        config: AppConfig,
        bridge: TerminalBridge,
    ) -> None:
        self.config = config
        self.bridge = bridge

        # Modules
        self.vision = VisionModule(config)
        self.capture = CaptureModule(config)
        self.input_mod = InputModule(config)
        self.step_executor = StepExecutor(config)
        self.session = SessionManager()

        # State
        self.state: GameState = GameState.IDLE
        self.red_drink_count: int = 0
        self.current_round: int = 0
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._prev_frame = None
        self._state_entered_at: float = 0.0
        self._running: bool = False
        self._scrolled_to_top: bool = False
        self._last_serve_at: float = 0.0

    # ── Lifecycle ─────────────────────────────────────────────────────

    def start(self) -> None:
        """Start the bot in a new thread."""
        if self._running:
            return
        self._stop_event.clear()
        self._pause_event.clear()
        self.red_drink_count = 0
        self._scrolled_to_top = False
        self.current_round = 0
        self._transition_to(GameState.NAVIGATING_MENU)
        self.session.start_session()
        self._send_status("state", "Bot starting")
        t = threading.Thread(target=self.run, daemon=True)
        t.start()
        self._running = True

    def stop(self) -> None:
        """Signal the bot to stop after the current frame."""
        self._stop_event.set()
        self._send_status("state", "Stopping…")

    def pause(self) -> None:
        """Toggle pause."""
        if self._pause_event.is_set():
            self._pause_event.clear()
            self._send_status("info", "Resumed")
        else:
            self._pause_event.set()
            self._send_status("info", "Paused")

    @property
    def is_running(self) -> bool:
        return self._running

    # ── Main loop ─────────────────────────────────────────────────────

    def run(self) -> None:
        """Capture → process → sleep loop (~60 fps cap)."""
        screen_w, screen_h = self.capture.get_screen_size()
        log.info("Bot started — screen %dx%d", screen_w, screen_h)
        self._send_log("INFO", f"Bot started — screen {screen_w}x{screen_h}")

        try:
            while not self._stop_event.is_set():
                if self._pause_event.is_set():
                    time.sleep(0.1)
                    continue

                frame = self.capture.grab_frame()
                log.debug("Frame captured, state=%s", self.state.value)
                self.process_frame(frame, screen_w, screen_h)
                self._prev_frame = frame.copy()
                time.sleep(0.016)  # ~60 fps cap

        except Exception as exc:
            log.exception("Bot crashed")
            self._send_status("error", f"Bot crashed: {exc}")
            self._transition_to(GameState.ERROR)
        finally:
            self._running = False
            self.session.close()
            self._send_status("state", "Bot stopped")
            self._send_log("INFO", "Bot stopped")

    # ── Frame processing ──────────────────────────────────────────────

    def process_frame(self, frame, screen_w: int, screen_h: int) -> None:
        """Single-frame decision dispatch."""
        # Timeout check
        if self.state != GameState.IDLE:
            elapsed = time.time() - self._state_entered_at
            if elapsed > self.config.round_timeout:
                self._send_log("WARNING", f"Timeout in state {self.state.value}")
                self._transition_to(GameState.ERROR)
                return

        # Error banner → ERROR (skip during claiming/rechallenging — those are expected screens)
        if self.state not in (GameState.CLAIMING_REWARD, GameState.RECHALLENGING):
            if self.vision.detect_error_banner(frame):
                self._send_log("ERROR", "Error banner detected")
                self._transition_to(GameState.ERROR)
                return

        if self.state == GameState.NAVIGATING_MENU:
            self._handle_navigating_menu(frame, screen_w, screen_h)
        elif self.state == GameState.OPENING_SHOP:
            self._handle_opening_shop(frame, screen_w, screen_h)
        elif self.state == GameState.IN_CHALLENGE:
            self._handle_in_challenge(frame, screen_w, screen_h)
        elif self.state == GameState.CLAIMING_REWARD:
            self._handle_claiming(frame, screen_w, screen_h)
        elif self.state == GameState.RECHALLENGING:
            self._handle_rechallenging(frame, screen_w, screen_h)
        elif self.state == GameState.IDLE:
            self._send_log("INFO", "Round complete — returning to menu")
            self._transition_to(GameState.NAVIGATING_MENU)

    # ── State handlers ────────────────────────────────────────────────

    def _handle_navigating_menu(self, frame, sw: int, sh: int) -> None:
        if not self._scrolled_to_top:
            log.info("Scrolling to top of challenge list")
            self._send_log("INFO", "Scrolling to top of challenge list")
            self.input_mod.move_and_click(50 / sw, 0.5, sw, sh)
            scroll_duration = 2.0
            start = time.time()
            while time.time() - start < scroll_duration:
                self.input_mod.scroll(5)
                time.sleep(0.05)
            self._scrolled_to_top = True
            time.sleep(0.5)
            return

        match = self.vision.detect_ui_element(frame, "challenge_1_1")
        if match:
            log.info("Found challenge_1_1 at (%s, %s)", match[0], match[1])
            self._click(match[0], match[1], sw, sh)
            self._send_log("INFO", "Selected challenge 1-1")
            self._transition_to(GameState.OPENING_SHOP)
        else:
            log.debug("challenge_1_1 not found in frame")

    def _handle_opening_shop(self, frame, sw: int, sh: int) -> None:
        match = self.vision.detect_ui_element(frame, "open_shop")
        if match:
            self._click(match[0], match[1], sw, sh)
            self._send_log("INFO", "Clicked Open Shop")
            self.current_round += 1
            self.red_drink_count = 0
            time.sleep(5.0)
            self._last_serve_at = 0.0
            self._transition_to(GameState.IN_CHALLENGE)

    def _handle_in_challenge(self, frame, sw: int, sh: int) -> None:
        elapsed = time.time() - self._state_entered_at
        if elapsed < 3.0:
            return

        serve_cooldown = 4.0
        since_last_serve = time.time() - self._last_serve_at
        if since_last_serve < serve_cooldown:
            log.debug("_handle_in_challenge: serve cooldown %.1fs remaining", serve_cooldown - since_last_serve)
            return

        h, w = frame.shape[:2]
        log.debug("_handle_in_challenge: frame %dx%d, elapsed %.1fs", w, h, elapsed)

        order = self.vision.detect_order_bubble(frame)

        if order == "red":
            self._serve_red_drink(sw, sh)
        elif order == "other":
            self._send_log("WARNING", "Non-red order → aborting round")
            self.input_mod.press_key("esc")
            time.sleep(2.0)
            self._transition_to(GameState.RECHALLENGING)
        # None → no order visible yet, wait

    def _serve_red_drink(self, sw: int, sh: int) -> None:
        for click_pos in self.step_executor.get_red_drink_steps():
            px = int(click_pos[0] * sw)
            py = int(click_pos[1] * sh)
            log.info("Clicking (%.4f, %.4f) → pixel (%d, %d) on %dx%d", click_pos[0], click_pos[1], px, py, sw, sh)
            self._click(click_pos[0], click_pos[1], sw, sh)
            time.sleep(0.2)

        self.red_drink_count += 1
        self._last_serve_at = time.time()
        self._send_log("INFO", f"Red drink {self.red_drink_count}/{self.config.max_red_drinks}")

        if self.red_drink_count >= self.config.max_red_drinks:
            self._send_status("info", f"Served {self.config.max_red_drinks} red drinks — exiting")
            self.input_mod.press_key("esc")
            time.sleep(self.config.cooldown_between_rounds)
            self._transition_to(GameState.CLAIMING_REWARD)

    def _handle_claiming(self, frame, sw: int, sh: int) -> None:
        match = self.vision.detect_ui_element(frame, "claim_button")
        if match:
            self._click(match[0], match[1], sw, sh)
            self._send_log("INFO", "Claimed reward")
            self.session.log_round("success", self.current_round, 0, self.red_drink_count)
            self._send_status("info", f"Round {self.current_round} complete — reward claimed")
            time.sleep(2.0)
            self._scrolled_to_top = False
            self._transition_to(GameState.IDLE)
        else:
            # Fallback
            cx, cy = parse_coord_dict(self.config.claim_pos)
            self._click(cx, cy, sw, sh)

    def _handle_rechallenging(self, frame, sw: int, sh: int) -> None:
        # Timeout check — if stuck >15s, force back to menu
        elapsed = time.time() - self._state_entered_at
        if elapsed > 15.0:
            self._send_log("WARNING", "Rechallenging timeout — returning to menu")
            self.input_mod.press_key("esc")
            time.sleep(1.0)
            self._transition_to(GameState.NAVIGATING_MENU)
            self._scrolled_to_top = False
            return

        match = self.vision.detect_ui_element(frame, "rechallenge_button")
        log.debug("rechallenge_button match=%s", match is not None)
        if match:
            self._click(match[0], match[1], sw, sh)
            self._send_log("INFO", "Rechallenging")
            self.red_drink_count = 0
            self.session.log_round("fail", self.current_round, 0, 0, "non-red abort")
            self._transition_to(GameState.OPENING_SHOP)
        else:
            # Fallback — click every 1s, not every frame
            if elapsed > 0.5 and int(elapsed * 10) % 10 == 0:
                rx, ry = parse_coord_dict(self.config.rechallenge_pos)
                log.debug("Rechallenge fallback click at (%.2f, %.2f)", rx, ry)
                self._click(rx, ry, sw, sh)

    # ── Helpers ───────────────────────────────────────────────────────

    def _click(self, x_ratio: float, y_ratio: float, sw: int, sh: int) -> None:
        self.input_mod.move_and_click(x_ratio, y_ratio, sw, sh)

    def _transition_to(self, new_state: GameState) -> None:
        old = self.state
        self.state = new_state
        self._state_entered_at = time.time()
        self._send_status("state", new_state.value)
        self._send_log("DEBUG", f"State: {old.value} → {new_state.value}")

    def _send_status(self, status_type: str, message: str) -> None:
        self.bridge.send_status(status_type, message)

    def _send_log(self, level: str, message: str) -> None:
        self.bridge.send_log(level, message)
        log.log(getattr(logging, level, logging.INFO), message)
