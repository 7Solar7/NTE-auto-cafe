"""Terminal entry point — dependency check → SequenceBot → start."""
from __future__ import annotations

import logging
import sys
import time

sys.path.insert(0, ".")


def main() -> None:
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    from modules.deps import check_dependencies

    ok, details = check_dependencies()
    if not ok:
        missing = [name for name, (found, _) in details.items() if not found]
        print(f"\nMissing dependencies: {', '.join(missing)}")
        print("Install with: pip install -r requirements.txt")
        sys.exit(1)

    from config import AppConfig
    from main import SequenceBot
    from terminal_bridge import TerminalBridge

    config = AppConfig.load("config.json")
    bridge = TerminalBridge()
    bot = SequenceBot(config, bridge)

    print("NTE Cafe Bot — Terminal Mode")
    print("=" * 40)
    print("Controls:")
    print("  P   — Start / Stop")
    print("  F10 — Emergency stop")
    print("  F11 — Pause / Resume")
    print("  Ctrl+C — Exit")
    print("=" * 40)
    print()

    import keyboard

    def on_start_stop() -> None:
        if bot.is_running:
            print("\nStopping bot...")
            bot.stop()
        else:
            print("\nStarting bot...")
            bot.start()

    def on_emergency() -> None:
        print("\n!!! EMERGENCY STOP !!!")
        bot.stop()

    def on_pause() -> None:
        if bot.is_running:
            bot.pause()

    keyboard.add_hotkey("p", on_start_stop)
    keyboard.add_hotkey("F10", on_emergency)
    keyboard.add_hotkey("F11", on_pause)

    print("Press P to start the bot...")
    print()

    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nExiting...")
        if bot.is_running:
            bot.stop()
            time.sleep(0.5)


if __name__ == "__main__":
    main()
