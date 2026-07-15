"""CSV session logging for NTE Cafe bot."""
import csv
import os
from datetime import datetime


class SessionManager:
    """Logs session data to CSV files in ``sessions/`` directory."""

    COLUMNS = ["timestamp", "result", "round_number", "duration_s", "drinks_served", "notes"]

    def __init__(self, sessions_dir: str = "sessions") -> None:
        self.sessions_dir = sessions_dir
        self.current_file: str | None = None
        self._writer: csv.DictWriter | None = None
        self._file_handle = None

    def start_session(self) -> str:
        """Create a new CSV file with a header row. Returns the file path."""
        os.makedirs(self.sessions_dir, exist_ok=True)
        filename = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        filepath = os.path.join(self.sessions_dir, filename)
        self._file_handle = open(filepath, "w", newline="", encoding="utf-8")
        self._writer = csv.DictWriter(self._file_handle, fieldnames=self.COLUMNS)
        self._writer.writeheader()
        self.current_file = filepath
        return filepath

    def log_round(
        self,
        result: str,
        round_number: int,
        duration_s: float,
        drinks_served: int,
        notes: str = "",
    ) -> None:
        """Append a round result row to the current session CSV."""
        if self._writer is None:
            return
        self._writer.writerow({
            "timestamp": datetime.now().isoformat(),
            "result": result,
            "round_number": round_number,
            "duration_s": f"{duration_s:.2f}",
            "drinks_served": drinks_served,
            "notes": notes,
        })
        self._file_handle.flush()

    def get_current_session_path(self) -> str | None:
        """Return path to the active CSV file."""
        return self.current_file

    def get_all_sessions(self) -> list[str]:
        """List all CSV files in ``sessions/`` directory, sorted."""
        if not os.path.exists(self.sessions_dir):
            return []
        return sorted(
            os.path.join(self.sessions_dir, f)
            for f in os.listdir(self.sessions_dir)
            if f.endswith(".csv")
        )

    def close(self) -> None:
        """Close the current session file."""
        if self._file_handle and not self._file_handle.closed:
            self._file_handle.close()


if __name__ == "__main__":
    sm = SessionManager("sessions")
    p = sm.start_session()
    sm.log_round("success", 1, 15.5, 2, "red drinks served")
    sm.log_round("fail", 2, 5.0, 0, "non-red order abort")
    sm.close()
    lines = open(p, encoding="utf-8").readlines()
    assert len(lines) == 3, f"Expected 3 lines, got {len(lines)}"
    os.remove(p)
    print("SessionManager OK")
