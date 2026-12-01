"""Small SQLite data layer for the demo MVP."""

from contextlib import contextmanager
from collections.abc import Iterator
from datetime import date, timedelta
import json
import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).resolve().parent.parent / "reviewai.db"


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                sentiment TEXT NOT NULL CHECK(sentiment IN ('positive', 'negative', 'neutral', 'mixed')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        columns = {row["name"] for row in connection.execute("PRAGMA table_info(reviews)")}
        migrations = {
            "language": "ALTER TABLE reviews ADD COLUMN language TEXT NOT NULL DEFAULT 'unknown'",
            "classifier": "ALTER TABLE reviews ADD COLUMN classifier TEXT NOT NULL DEFAULT 'baseline'",
            "confidence": "ALTER TABLE reviews ADD COLUMN confidence REAL",
            "rating": "ALTER TABLE reviews ADD COLUMN rating INTEGER",
            "tags": "ALTER TABLE reviews ADD COLUMN tags TEXT NOT NULL DEFAULT '[]'",
        }
        for name, statement in migrations.items():
            if name not in columns:
                connection.execute(statement)

        table_sql = connection.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'reviews'"
        ).fetchone()["sql"]
        if "'mixed'" not in table_sql:
            connection.execute(
                """
                CREATE TABLE reviews_mixed_migration (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    text TEXT NOT NULL,
                    sentiment TEXT NOT NULL CHECK(sentiment IN ('positive', 'negative', 'neutral', 'mixed')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    language TEXT NOT NULL DEFAULT 'unknown',
                    classifier TEXT NOT NULL DEFAULT 'baseline',
                    confidence REAL,
                    rating INTEGER,
                    tags TEXT NOT NULL DEFAULT '[]'
                )
                """
            )
            columns = [
                row["name"] for row in connection.execute("PRAGMA table_info(reviews)")
            ]
            column_list = ", ".join(columns)
            connection.execute(
                f"INSERT INTO reviews_mixed_migration ({column_list}) "
                f"SELECT {column_list} FROM reviews"
            )
            connection.execute("DROP TABLE reviews")
            connection.execute("ALTER TABLE reviews_mixed_migration RENAME TO reviews")


def _review_from_row(row: sqlite3.Row) -> dict:
    review = dict(row)
    review["tags"] = json.loads(review["tags"])
    return review


def add_review(
    text: str,
    sentiment: str,
    language: str,
    classifier: str,
    confidence: float | None,
    rating: int | None = None,
    tags: list[str] | None = None,
) -> dict:
    with get_connection() as connection:
        cursor = connection.execute(
            "INSERT INTO reviews (text, sentiment, language, classifier, confidence, rating, tags) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (text, sentiment, language, classifier, confidence, rating, json.dumps(tags or [])),
        )
        row = connection.execute(
            "SELECT id, text, sentiment, language, classifier, confidence, rating, tags, created_at "
            "FROM reviews WHERE id = ?",
            (cursor.lastrowid,),
        ).fetchone()
    return _review_from_row(row)


def list_reviews(
    sentiment: str | None = None,
    language: str | None = None,
    rating: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
) -> list[dict]:
    conditions: list[str] = []
    parameters: list[object] = []
    if sentiment:
        conditions.extend(["sentiment = ?", "classifier != 'not-analyzed'", "trim(text) != ''"])
        parameters.append(sentiment)
    if language:
        conditions.append("language = ?")
        parameters.append(language)
    if rating is not None:
        conditions.append("rating = ?")
        parameters.append(rating)
    if date_from:
        conditions.append("substr(created_at, 1, 10) >= ?")
        parameters.append(date_from)
    if date_to:
        conditions.append("substr(created_at, 1, 10) <= ?")
        parameters.append(date_to)
    with get_connection() as connection:
        query = (
            "SELECT id, text, sentiment, language, classifier, confidence, rating, tags, created_at "
            "FROM reviews"
        )
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        rows = connection.execute(query + " ORDER BY id DESC", parameters).fetchall()
    if search:
        normalized_search = search.casefold()
        rows = [row for row in rows if normalized_search in row["text"].casefold()]
    return [_review_from_row(row) for row in rows]


def get_stats(
    period: str = "all",
    language: str | None = None,
    sentiment: str | None = None,
    rating: int | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    group_by: str = "daily",
) -> dict:
    period_days = {"7d": "-7 days", "30d": "-30 days", "90d": "-90 days"}
    if period not in {"7d", "30d", "90d", "all"}:
        raise ValueError("period must be 7d, 30d, 90d or all")
    if group_by not in {"daily", "weekly", "monthly"}:
        raise ValueError("group_by must be daily, weekly or monthly")

    conditions: list[str] = []
    parameters: list[object] = []
    if period != "all":
        conditions.append("created_at >= datetime('now', ?)")
        parameters.append(period_days[period])
    if language:
        conditions.append("language = ?")
        parameters.append(language)
    if sentiment:
        conditions.extend(["sentiment = ?", "classifier != 'not-analyzed'", "trim(text) != ''"])
        parameters.append(sentiment)
    if rating is not None:
        conditions.append("rating = ?")
        parameters.append(rating)
    if date_from:
        conditions.append("substr(created_at, 1, 10) >= ?")
        parameters.append(date_from)
    if date_to:
        conditions.append("substr(created_at, 1, 10) <= ?")
        parameters.append(date_to)

    with get_connection() as connection:
        query = (
            "SELECT text, sentiment, classifier, rating, tags, created_at "
            "FROM reviews"
        )
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        rows = connection.execute(query, parameters).fetchall()

    stats = {
        "period": period,
        "group_by": group_by,
        "total": len(rows),
        "analyzed_reviews": 0,
        "total_text_reviews": 0,
        "baseline_reviews": 0,
        "baseline_fallback_reviews": 0,
        "nlp_model_reviews": 0,
        "positive": 0,
        "negative": 0,
        "neutral": 0,
        "mixed": 0,
        "sentiment_percentages": {"positive": 0, "negative": 0, "neutral": 0, "mixed": 0},
        "sentiment_distribution": [],
        "rated_reviews": 0,
        "rating_only_reviews": 0,
        "average_rating": None,
        "rating_distribution": [],
        "sentiment_by_rating": [],
        "popular_tags": [],
        "activity": [],
    }
    rating_counts = {rating: 0 for rating in range(5, 0, -1)}
    sentiment_by_rating = {
        rating: {"rating": rating, "positive": 0, "neutral": 0, "negative": 0, "mixed": 0}
        for rating in range(1, 6)
    }
    rating_sum = 0
    tag_counts: dict[str, int] = {}
    activity_by_date: dict[str, dict] = {}
    classifier_counts = {
        "baseline": "baseline_reviews",
        "baseline-fallback": "baseline_fallback_reviews",
        "nlp-rubert-tiny2": "nlp_model_reviews",
        "nlp-rubert-tiny2+mixed-signals": "nlp_model_reviews",
    }

    for row in rows:
        review_day = row["created_at"][:10]
        if group_by == "weekly":
            day = date.fromisoformat(review_day)
            review_day = (day - timedelta(days=day.weekday())).isoformat()
        elif group_by == "monthly":
            review_day = f"{review_day[:7]}-01"
        activity = activity_by_date.setdefault(
            review_day,
            {"date": review_day, "reviews": 0, "rating_sum": 0, "rated_reviews": 0},
        )
        activity["reviews"] += 1

        has_text = bool(row["text"].strip())
        is_analyzed = has_text and row["classifier"] in classifier_counts
        if has_text:
            stats["total_text_reviews"] += 1
            metric = classifier_counts.get(row["classifier"])
            if metric:
                stats[metric] += 1
        if is_analyzed:
            stats["analyzed_reviews"] += 1
            stats[row["sentiment"]] += 1
            if row["rating"] in sentiment_by_rating:
                sentiment_by_rating[row["rating"]][row["sentiment"]] += 1
        elif not row["text"].strip():
            stats["rating_only_reviews"] += 1

        rating = row["rating"]
        if rating in rating_counts:
            rating_counts[rating] += 1
            rating_sum += rating
            activity["rating_sum"] += rating
            activity["rated_reviews"] += 1

        for tag in set(json.loads(row["tags"])):
            tag_counts[tag] = tag_counts.get(tag, 0) + 1

    if stats["analyzed_reviews"]:
        for sentiment in ("positive", "negative", "neutral", "mixed"):
            stats["sentiment_percentages"][sentiment] = round(
                stats[sentiment] / stats["analyzed_reviews"] * 100, 1
            )
    stats["sentiment_distribution"] = [
        {
            "sentiment": sentiment,
            "count": stats[sentiment],
            "percentage": stats["sentiment_percentages"][sentiment],
        }
        for sentiment in ("positive", "neutral", "mixed", "negative")
    ]

    stats["rated_reviews"] = sum(rating_counts.values())
    if stats["rated_reviews"]:
        stats["average_rating"] = round(rating_sum / stats["rated_reviews"], 2)

    for rating, count in rating_counts.items():
        stats["rating_distribution"].append(
            {
                "rating": rating,
                "count": count,
                "percentage": round(count / stats["rated_reviews"] * 100, 1) if stats["rated_reviews"] else 0,
            }
        )
    stats["sentiment_by_rating"] = list(sentiment_by_rating.values())

    stats["popular_tags"] = [
        {"tag": tag, "count": count, "percentage": round(count / stats["total"] * 100, 1)}
        for tag, count in sorted(tag_counts.items(), key=lambda item: (-item[1], item[0]))
    ]

    stats["activity"] = [
        {
            "date": activity["date"],
            "reviews": activity["reviews"],
            "average_rating": (
                round(activity["rating_sum"] / activity["rated_reviews"], 2)
                if activity["rated_reviews"]
                else None
            ),
        }
        for activity in sorted(activity_by_date.values(), key=lambda item: item["date"])
    ]
    return stats


def get_database_info() -> dict:
    with get_connection() as connection:
        review_count = connection.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
    return {
        "engine": "SQLite",
        "filename": DATABASE_PATH.name,
        "size_bytes": DATABASE_PATH.stat().st_size,
        "review_count": review_count,
    }
