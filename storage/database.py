"""SQLite storage: auto-create DB, store sessions with scenario, transcript, state, evaluation, timestamp."""

import json
import sqlite3
from datetime import datetime

from config.settings import DB_PATH


def get_connection():
    return sqlite3.connect(DB_PATH)


def init_db():
    """Create tables if they do not exist."""
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scenario TEXT NOT NULL,
                transcript TEXT NOT NULL,
                emotional_state TEXT NOT NULL,
                evaluation_result TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def save_session(
    scenario_name: str,
    transcript: list[dict],
    emotional_state: dict,
    evaluation_result: dict | None,
) -> None:
    """Persist one session."""
    init_db()
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO sessions (scenario, transcript, emotional_state, evaluation_result, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                scenario_name,
                json.dumps(transcript),
                json.dumps(emotional_state),
                json.dumps(evaluation_result) if evaluation_result else None,
                datetime.utcnow().isoformat() + "Z",
            ),
        )
        conn.commit()
    finally:
        conn.close()
