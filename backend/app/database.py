"""Small SQLite data layer for the demo MVP."""

import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent.parent / "reviewai.db"


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                sentiment TEXT NOT NULL CHECK(sentiment IN ('positive', 'negative', 'neutral')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def add_review(text: str, sentiment: str) -> dict:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO reviews (text, sentiment) VALUES (?, ?)", (text, sentiment)
        )
        row = connection.execute(
            "SELECT id, text, sentiment, created_at FROM reviews WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row)


def list_reviews() -> list[dict]:
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT id, text, sentiment, created_at FROM reviews ORDER BY id DESC"
        ).fetchall()
    return [dict(row) for row in rows]


def get_stats() -> dict:
    stats = {"positive": 0, "negative": 0, "neutral": 0}
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT sentiment, COUNT(*) AS total FROM reviews GROUP BY sentiment"
        ).fetchall()
    for row in rows:
        stats[row["sentiment"]] = row["total"]
    stats["total"] = sum(stats.values())
    return stats
