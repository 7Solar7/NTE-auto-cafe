"""AppConfig dataclass with JSON serialization for NTE Cafe bot."""
import dataclasses
import json
import os
from typing import Any


@dataclasses.dataclass
class AppConfig:
    """Central configuration for the NTE Cafe automation bot.

    7 config groups + max_red_drinks. All coordinate positions are ratio dicts
    with keys ``x`` and ``y`` (floats 0.0-1.0).
    """

    # ── Sequence ──────────────────────────────────────────────────────
    open_shop_pos: dict[str, float] = dataclasses.field(default_factory=lambda: {"x": 0.5, "y": 0.7})
    red_drink_glass_pos: dict[str, float] = dataclasses.field(default_factory=lambda: {"x": 0.743229, "y": 0.583333})
    red_drink_carton_pos: dict[str, float] = dataclasses.field(default_factory=lambda: {"x": 0.707812, "y": 0.471296})
    claim_pos: dict[str, float] = dataclasses.field(default_factory=lambda: {"x": 0.5, "y": 0.7})
    rechallenge_pos: dict[str, float] = dataclasses.field(default_factory=lambda: {"x": 0.5, "y": 0.7})
    max_red_drinks: int = 2

    # ── Vision ────────────────────────────────────────────────────────
    template_threshold: float = 0.7
    templates_dir: str = "templates/"
    hsv_low_red1: tuple[int, int, int] = (0, 100, 40)
    hsv_high_red1: tuple[int, int, int] = (10, 255, 255)
    hsv_low_red2: tuple[int, int, int] = (165, 100, 40)
    hsv_high_red2: tuple[int, int, int] = (180, 255, 255)

    # ── Timing ────────────────────────────────────────────────────────
    cast_delay: float = 1.0
    cooldown_between_rounds: float = 2.0
    round_timeout: float = 120.0

    # ── Input ─────────────────────────────────────────────────────────
    click_offset_x: int = 0
    click_offset_y: int = 0
    sensitivity: float = 1.0

    # ── Calibration ───────────────────────────────────────────────────
    screen_index: int = 0
    game_window_title: str = "HTGAME"

    # ── Humanization ──────────────────────────────────────────────────
    humanize_input: bool = True
    jitter_range: int = 3
    reaction_delay_min: float = 0.05
    reaction_delay_max: float = 0.15

    # ── System ────────────────────────────────────────────────────────
    debug_mode: bool = False
    save_screenshots: bool = True
    log_level: str = "INFO"

    # ── Serialization ─────────────────────────────────────────────────

    def save(self, filepath: str) -> None:
        """Write config to JSON file with 2-space indent."""
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        with open(filepath, "w", encoding="utf-8") as fh:
            json.dump(dataclasses.asdict(self), fh, indent=2)

    @staticmethod
    def load(filepath: str, defaults: "AppConfig | None" = None) -> "AppConfig":
        """Load config from JSON, filling missing keys from defaults.

        If the file does not exist, returns a default AppConfig instance.
        """
        if defaults is None:
            defaults = AppConfig()

        if not os.path.exists(filepath):
            return defaults

        with open(filepath, "r", encoding="utf-8") as fh:
            data: dict[str, Any] = json.load(fh)

        # Build kwargs from defaults, overridden by file data
        field_names = {f.name for f in dataclasses.fields(defaults)}
        kwargs: dict[str, Any] = {}
        for name in field_names:
            if name in data:
                kwargs[name] = data[name]
            else:
                kwargs[name] = getattr(defaults, name)

        return AppConfig(**kwargs)


if __name__ == "__main__":
    # Quick round-trip test
    cfg = AppConfig()
    print(f"Fields: {len(dataclasses.fields(cfg))}")
    test_path = "config_test.json"
    cfg.save(test_path)
    loaded = AppConfig.load(test_path)
    print(f"Loaded: {len(dataclasses.fields(loaded))} fields")
    assert len(dataclasses.fields(cfg)) == len(dataclasses.fields(loaded))
    os.remove(test_path)
    print("Config save/load OK")
