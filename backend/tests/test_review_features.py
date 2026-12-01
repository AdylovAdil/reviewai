import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import database
from app.analysis import AnalysisResult
from app.main import app


class ReviewFeatureTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "reviews.db"
        self.database_patch = patch.object(database, "DATABASE_PATH", self.database_path)
        self.database_patch.start()
        database.initialize_database()
        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)
        self.database_patch.stop()
        self.temporary_directory.cleanup()

    def test_create_and_list_review_with_rating_and_multiple_tags(self):
        with patch("app.main.analyze_review", return_value=AnalysisResult("positive", "baseline", "ru")):
            response = self.client.post(
                "/reviews",
                json={"text": "Очень вкусно, спасибо!", "rating": 5, "tags": ["Отличная еда", "Вежливый персонал"]},
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["rating"], 5)
        self.assertEqual(response.json()["tags"], ["Отличная еда", "Вежливый персонал"])
        listed = self.client.get("/reviews")
        self.assertEqual(listed.json()[0]["rating"], 5)
        self.assertEqual(listed.json()[0]["tags"], ["Отличная еда", "Вежливый персонал"])

    def test_text_only_review_is_accepted(self):
        with patch("app.main.analyze_review", return_value=AnalysisResult("positive", "baseline", "ru")):
            response = self.client.post("/reviews", json={"text": "Хорошее место"})

        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["rating"])
        self.assertEqual(response.json()["tags"], [])

    def test_mixed_sentiment_is_valid_and_filterable(self):
        with patch("app.main.analyze_review", return_value=AnalysisResult("mixed", "baseline", "ru")):
            response = self.client.post("/reviews", json={"text": "Еда вкусная, но сервис медленный."})

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["sentiment"], "mixed")
        filtered = self.client.get("/reviews?sentiment=mixed")
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(len(filtered.json()), 1)
        self.assertEqual(filtered.json()[0]["sentiment"], "mixed")

    def test_rating_only_review_is_saved_without_analysis(self):
        with patch("app.main.analyze_review") as analyze:
            response = self.client.post(
                "/reviews",
                json={"rating": 4, "tags": ["Чистота", "Уютная атмосфера"]},
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["text"], "")
        self.assertEqual(response.json()["rating"], 4)
        self.assertEqual(response.json()["tags"], ["Чистота", "Уютная атмосфера"])
        self.assertEqual(response.json()["sentiment"], "neutral")
        self.assertEqual(response.json()["classifier"], "not-analyzed")
        self.assertIsNone(response.json()["confidence"])
        analyze.assert_not_called()

        saved_review = database.list_reviews()[0]
        self.assertEqual(saved_review["text"], "")
        self.assertEqual(saved_review["rating"], 4)
        self.assertEqual(saved_review["tags"], ["Чистота", "Уютная атмосфера"])

    def test_empty_review_without_rating_is_rejected(self):
        response = self.client.post("/reviews", json={"text": "   "})

        self.assertEqual(response.status_code, 422)

    def test_rejects_invalid_rating_or_tags(self):
        invalid_rating = self.client.post("/reviews", json={"text": "Хорошее место", "rating": 6})
        tags_without_rating = self.client.post("/reviews", json={"text": "Хорошее место", "tags": ["Отличная еда"]})
        wrong_rating_tag = self.client.post(
            "/reviews", json={"text": "Хорошее место", "rating": 1, "tags": ["Отличная еда"]}
        )

        self.assertEqual(invalid_rating.status_code, 422)
        self.assertEqual(tags_without_rating.status_code, 422)
        self.assertEqual(wrong_rating_tag.status_code, 422)

    def test_migration_preserves_existing_reviews_as_unrated(self):
        legacy_database = Path(self.temporary_directory.name) / "legacy.db"
        with patch.object(database, "DATABASE_PATH", legacy_database):
            with database.get_connection() as connection:
                connection.execute(
                    """
                    CREATE TABLE reviews (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        text TEXT NOT NULL,
                        sentiment TEXT NOT NULL CHECK(sentiment IN ('positive', 'negative', 'neutral')),
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        language TEXT NOT NULL DEFAULT 'unknown',
                        classifier TEXT NOT NULL DEFAULT 'baseline',
                        confidence REAL
                    )
                    """
                )
                connection.execute(
                    "INSERT INTO reviews (text, sentiment, language, classifier) VALUES (?, ?, ?, ?)",
                    ("Старый отзыв", "positive", "ru", "baseline"),
                )

            database.initialize_database()
            reviews = database.list_reviews()
            mixed_review = database.add_review(
                "Еда вкусная, но сервис медленный.", "mixed", "ru", "baseline", None
            )

        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0]["id"], 1)
        self.assertEqual(reviews[0]["text"], "Старый отзыв")
        self.assertIsNone(reviews[0]["rating"])
        self.assertEqual(reviews[0]["tags"], [])
        self.assertEqual(mixed_review["sentiment"], "mixed")

    def test_sentiment_migration_preserves_rating_tags_and_confidence(self):
        legacy_database = Path(self.temporary_directory.name) / "complete-legacy.db"
        with patch.object(database, "DATABASE_PATH", legacy_database):
            with database.get_connection() as connection:
                connection.execute(
                    """
                    CREATE TABLE reviews (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        text TEXT NOT NULL,
                        sentiment TEXT NOT NULL CHECK(sentiment IN ('positive', 'negative', 'neutral')),
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        language TEXT NOT NULL DEFAULT 'unknown',
                        classifier TEXT NOT NULL DEFAULT 'baseline',
                        confidence REAL,
                        rating INTEGER,
                        tags TEXT NOT NULL DEFAULT '[]'
                    )
                    """
                )
                connection.execute(
                    """
                    INSERT INTO reviews
                    (text, sentiment, language, classifier, confidence, rating, tags)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    ("Старый отзыв", "positive", "ru", "nlp-rubert-tiny2", 0.87, 4, '["Чистота"]'),
                )

            database.initialize_database()
            review = database.list_reviews()[0]

        self.assertEqual(review["id"], 1)
        self.assertEqual(review["text"], "Старый отзыв")
        self.assertEqual(review["confidence"], 0.87)
        self.assertEqual(review["rating"], 4)
        self.assertEqual(review["tags"], ["Чистота"])


if __name__ == "__main__":
    unittest.main()
