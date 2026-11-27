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
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(reviews)")}
        migrations = {
            "language": "ALTER TABLE reviews ADD COLUMN language TEXT NOT NULL DEFAULT 'unknown'",
            "classifier": "ALTER TABLE reviews ADD COLUMN classifier TEXT NOT NULL DEFAULT 'baseline'",
            "confidence": "ALTER TABLE reviews ADD COLUMN confidence REAL",
        }
        for name, statement in migrations.items():
            if name not in columns:
                connection.execute(statement)


def add_review(text: str, sentiment: str, language: str, classifier: str, confidence: float | None) -> dict:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO reviews (text, sentiment, language, classifier, confidence) VALUES (?, ?, ?, ?, ?)",
            (text, sentiment, language, classifier, confidence),
        )
        row = connection.execute(
            "SELECT id, text, sentiment, language, classifier, confidence, created_at FROM reviews WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
    return dict(row)


def list_reviews(sentiment: str | None = None) -> list[dict]:
    with get_connection() as connection:
        query = "SELECT id, text, sentiment, language, classifier, confidence, created_at FROM reviews"
        parameters: tuple[str, ...] = ()
        if sentiment:
            query += " WHERE sentiment = ?"
            parameters = (sentiment,)
        rows = connection.execute(query + " ORDER BY id DESC", parameters).fetchall()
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
