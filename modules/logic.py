"""GameState enum + StepExecutor for the NTE Cafe mini-game.

Why NOT PID: The cafe bot uses **discrete click sequences**, not continuous
control. Each action is a point-and-click (glass → carton, then auto-serve). There is
no analogue bar to track or continuously adjust — hence a finite-state
machine with explicit step execution is the correct abstraction.
"""
from __future__ import annotations

import logging
import time
from enum import Enum

from config import AppConfig
from modules.utils import parse_coord_dict

log = logging.getLogger(__name__)


class GameState(Enum):
    IDLE = "idle"
    NAVIGATING_MENU = "navigating_menu"
    OPENING_SHOP = "opening_shop"
    IN_CHALLENGE = "in_challenge"
    CLAIMING_REWARD = "claiming"
    RECHALLENGING = "rechallenging"
    ERROR = "error"


# ── StepExecutor ──────────────────────────────────────────────────────

class StepExecutor:
    """Executes discrete click-sequence steps for the cafe mini-game.

    Each state knows which coordinates to click and in what order.
    Per-step delays (``delay_before_ms`` / ``delay_after_ms``) are read
    from *config* and applied externally by the caller (SequenceBot).
    """

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    # ── Navigation steps ──────────────────────────────────────────────

    def click_open_shop(self) -> tuple[float, float]:
        """Return the ratio coords for the 'Open Shop' button."""
        return parse_coord_dict(self.config.open_shop_pos)

    # ── Red drink sequence (2 clicks → auto-serve) ────────────────────

    def click_glass(self) -> tuple[float, float]:
        """Click the empty glass stack."""
        return parse_coord_dict(self.config.red_drink_glass_pos)

    def click_carton(self) -> tuple[float, float]:
        """Click the red carton ingredient."""
        return parse_coord_dict(self.config.red_drink_carton_pos)

    def get_red_drink_steps(self) -> list[tuple[float, float]]:
        """Return the ordered click sequence for one red drink.

        Glass → carton → auto-serve (no manual serve click needed).
        """
        return [self.click_glass(), self.click_carton()]

    # ── Exit / Claim / Rechallenge ────────────────────────────────────

    def click_claim(self) -> tuple[float, float]:
        return parse_coord_dict(self.config.claim_pos)

    def click_rechallenge(self) -> tuple[float, float]:
        return parse_coord_dict(self.config.rechallenge_pos)

    # ── State transitions ─────────────────────────────────────────────

    @staticmethod
    def get_next_state(
        current: GameState,
        success: bool,
        vision_result: str | None = None,
        red_drink_count: int = 0,
        max_red_drinks: int = 2,
    ) -> GameState:
        """Determine the next state given the current state and outcome."""
        if current == GameState.IDLE:
            return GameState.NAVIGATING_MENU

        if current == GameState.NAVIGATING_MENU:
            return GameState.OPENING_SHOP if success else GameState.ERROR

        if current == GameState.OPENING_SHOP:
            return GameState.IN_CHALLENGE if success else GameState.ERROR

        if current == GameState.IN_CHALLENGE:
            if vision_result == "other":
                return GameState.RECHALLENGING
            if success and red_drink_count >= max_red_drinks:
                return GameState.EXITING
            return GameState.IN_CHALLENGE  # keep serving

        if current == GameState.EXITING:
            return GameState.CLAIMING_REWARD if success else GameState.ERROR

        if current == GameState.CLAIMING_REWARD:
            return GameState.IDLE if success else GameState.ERROR

        if current == GameState.RECHALLENGING:
            return GameState.OPENING_SHOP if success else GameState.ERROR

        return GameState.ERROR
