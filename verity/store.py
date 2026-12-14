"""SQLite persistence: privacy-preserving event log, user feedback, drift stats.

Analysed messages are NOT stored (only a SHA-256 of the text for de-duplication
and aggregate numbers).  Text is stored only when a user explicitly submits a
correction via the feedback endpoint, so it can be used for retraining.
"""
from __future__ import annotations

import hashlib
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

from .datagen import LABELS

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL, text_sha TEXT NOT NULL, verdict TEXT NOT NULL,
    category TEXT NOT NULL, risk REAL NOT NULL, language TEXT NOT NULL,
    model_version TEXT
);
CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL, text TEXT NOT NULL, predicted TEXT NOT NULL,
    correct_label TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
"""


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.executescript(SCHEMA)  # idempotent; survives a deleted/reset database file
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def log_event(self, text: str, result: dict) -> None:
        sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
        with self._conn() as c:
            c.execute(
                "INSERT INTO events(ts,text_sha,verdict,category,risk,language,model_version)"
                " VALUES (?,?,?,?,?,?,?)",
                (time.time(), sha, result["verdict"], result["category"],
                 result["risk"], result["language"], result.get("model_version")),
            )

    def reset_events(self) -> int:
        """Clear usage statistics (keeps user feedback, which is training data)."""
        with self._conn() as c:
            return c.execute("DELETE FROM events").rowcount

    def add_feedback(self, text: str, predicted: str, correct_label: str) -> int:
        if correct_label not in LABELS:
            raise ValueError(f"correct_label must be one of {LABELS}")
        with self._conn() as c:
            cur = c.execute(
                "INSERT INTO feedback(ts,text,predicted,correct_label) VALUES (?,?,?,?)",
                (time.time(), text, predicted, correct_label),
            )
            return int(cur.lastrowid)

    def feedback_rows(self) -> list[tuple[str, str]]:
        with self._conn() as c:
            return [(r["text"], r["correct_label"])
                    for r in c.execute("SELECT text, correct_label FROM feedback")]

    def stats(self) -> dict:
        with self._conn() as c:
            total = c.execute("SELECT COUNT(*) n FROM events").fetchone()["n"]
            grouped = {col: {r[col]: r["n"] for r in c.execute(
                f"SELECT {col}, COUNT(*) n FROM events GROUP BY {col}")}
                for col in ("verdict", "category", "language")}
            avg = c.execute("SELECT AVG(risk) a FROM events").fetchone()["a"] or 0.0
            daily = [dict(r) for r in c.execute(
                "SELECT date(ts,'unixepoch','localtime') day, COUNT(*) n, "
                "ROUND(AVG(risk),3) avg_risk FROM events "
                "GROUP BY day ORDER BY day DESC LIMIT 7")]
            recent = [r["risk"] for r in c.execute(
                "SELECT risk FROM events ORDER BY id DESC LIMIT 100")]
            older = [r["risk"] for r in c.execute(
                "SELECT risk FROM events ORDER BY id DESC LIMIT -1 OFFSET 100")]
            fb_total = c.execute("SELECT COUNT(*) n FROM feedback").fetchone()["n"]
            fb_wrong = c.execute(
                "SELECT COUNT(*) n FROM feedback WHERE predicted != correct_label"
            ).fetchone()["n"]
        drift = None
        if len(recent) >= 30 and len(older) >= 30:
            drift = round(sum(recent) / len(recent) - sum(older) / len(older), 4)
        return {
            "total_analyses": total,
            "by_verdict": grouped["verdict"],
            "by_category": grouped["category"],
            "by_language": grouped["language"],
            "avg_risk": round(avg, 4),
            "daily": daily,
            "feedback": {"total": fb_total, "model_was_wrong": fb_wrong,
                         "error_rate": round(fb_wrong / fb_total, 4) if fb_total else None},
            "drift": {"mean_risk_shift": drift,
                      "alert": drift is not None and abs(drift) > 0.15},
        }
