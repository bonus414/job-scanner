"""
Dedup state — tracks (company, ats_job_id) so we only post net-new jobs.
"""

import sqlite3
from pathlib import Path
from datetime import datetime, timezone

DB_PATH = Path(__file__).parent / "state" / "seen_jobs.db"


def _conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.execute("""
        CREATE TABLE IF NOT EXISTS seen_jobs (
            company TEXT NOT NULL,
            job_id TEXT NOT NULL,
            title TEXT,
            url TEXT,
            first_seen TEXT NOT NULL,
            last_seen TEXT NOT NULL,
            PRIMARY KEY (company, job_id)
        )
    """)
    return c


def is_new(company: str, job_id: str) -> bool:
    with _conn() as c:
        row = c.execute(
            "SELECT 1 FROM seen_jobs WHERE company=? AND job_id=?",
            (company, job_id),
        ).fetchone()
        return row is None


def mark_seen(company: str, job_id: str, title: str, url: str):
    now = datetime.now(timezone.utc).isoformat()
    with _conn() as c:
        c.execute("""
            INSERT INTO seen_jobs (company, job_id, title, url, first_seen, last_seen)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(company, job_id) DO UPDATE SET last_seen=excluded.last_seen
        """, (company, job_id, title, url, now, now))


def stats() -> dict:
    with _conn() as c:
        n = c.execute("SELECT COUNT(*) FROM seen_jobs").fetchone()[0]
    return {"total_seen": n}
