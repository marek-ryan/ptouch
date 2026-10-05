from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


def get_db_path() -> Path:
    xdg = os.environ.get("XDG_DATA_HOME", "")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    data_dir = base / "ptouch"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "ptouch.db"


@contextmanager
def get_conn():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                mode TEXT NOT NULL DEFAULT 'text',
                lines TEXT NOT NULL DEFAULT '[]',
                font TEXT NOT NULL DEFAULT '',
                fontsize INTEGER NOT NULL DEFAULT 0,
                pad INTEGER NOT NULL DEFAULT 0,
                copies INTEGER NOT NULL DEFAULT 1,
                cutmark INTEGER NOT NULL DEFAULT 0,
                chain INTEGER NOT NULL DEFAULT 0,
                image_path TEXT NOT NULL DEFAULT ''
            );
            """
        )
        for ddl in (
            "ALTER TABLE history ADD COLUMN force_lines INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE history ADD COLUMN line_sizes TEXT NOT NULL DEFAULT '[]'",
            "ALTER TABLE history ADD COLUMN split INTEGER NOT NULL DEFAULT 1",
            "ALTER TABLE history ADD COLUMN frame INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE history ADD COLUMN invert INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE history ADD COLUMN vertical INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE history ADD COLUMN numbering INTEGER NOT NULL DEFAULT 0",
            "ALTER TABLE history ADD COLUMN number_start INTEGER NOT NULL DEFAULT 1",
        ):
            try:
                conn.execute(ddl)
            except sqlite3.OperationalError:
                pass


def add_entry(spec, created_at: datetime | None = None) -> None:
    """Store a printed LabelSpec with full styling so history reloads exactly."""
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO history (created_at, mode, lines, font, fontsize, line_sizes,"
            " force_lines, split, pad, copies, cutmark, chain, image_path,"
            " frame, invert, vertical, numbering, number_start)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                (created_at or datetime.now(timezone.utc)).isoformat(),
                spec.mode,
                json.dumps(spec.active_lines()),
                spec.font,
                spec.fontsize,
                json.dumps(spec.line_sizes),
                spec.force_lines,
                spec.split,
                spec.pad,
                spec.copies,
                int(spec.cutmark),
                int(spec.chain),
                spec.image_path,
                spec.frame,
                int(spec.invert),
                int(spec.vertical),
                int(spec.numbering),
                spec.number_start,
            ),
        )


def recent_entries(limit: int = 100) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM history ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    entries = []
    for row in rows:
        entry = dict(row)
        entry["lines"] = json.loads(entry["lines"])
        entry["line_sizes"] = json.loads(entry.get("line_sizes") or "[]")
        entries.append(entry)
    return entries


def delete_entry(entry_id: int) -> None:
    with get_conn() as conn:
        conn.execute("DELETE FROM history WHERE id = ?", (entry_id,))
