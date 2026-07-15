"""Terminal bridge — prints bot status and logs to stdout."""
from __future__ import annotations

import sys
from datetime import datetime


class TerminalBridge:
    """Minimal bridge that prints bot messages to the terminal.

    Drop-in replacement for gui.bridge.BotBridge — same interface,
    no queues, no threads.
    """

    def __init__(self) -> None:
        pass

    # ── Bot → Terminal ───────────────────────────────────────────────

    def send_status(self, status_type: str, message: str, data: dict | None = None) -> None:
        """Print a status update to stdout."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        prefix = {"state": "●", "info": "ℹ", "warning": "⚠", "error": "✗"}.get(status_type, "·")
        print(f"[{timestamp}] {prefix} {message}", file=sys.stdout, flush=True)

    def send_log(self, level: str, message: str) -> None:
        """Print a log entry to stdout."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        if level in ("WARNING", "ERROR"):
            print(f"[{timestamp}] {level}: {message}", file=sys.stderr, flush=True)
        else:
            print(f"[{timestamp}] {message}", file=sys.stdout, flush=True)

    # ── Stubs (compatibility with BotBridge interface) ────────────────

    def send_command(self, command: str, data: dict | None = None) -> None:
        """No-op — terminal mode has no command queue."""
        pass

    def receive_status(self) -> None:
        """No-op — always returns None."""
        return None

    def receive_log(self) -> None:
        """No-op — always returns None."""
        return None

    def receive_command(self) -> None:
        """No-op — always returns None."""
        return None

    def clear_all(self) -> None:
        """No-op — no queues to clear."""
        pass

    def __enter__(self) -> "TerminalBridge":
        return self

    def __exit__(self, *args: object) -> None:
        pass
