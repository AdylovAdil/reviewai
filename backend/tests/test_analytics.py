import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import database
from app.main import app


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_patch = patch.object(
            database, "DATABASE_PATH", Path(self.temporary_directory.name) / "analytics.db"
        )
        self.database_patch.start()
        database.initialize_database()
        self.client_context = TestClient(app)
        self.client = self.client_context.__enter__()

    def tearDown(self):
        self.client_context.__exit__(None, None, None)
        self.database_patch.stop()
        self.temporary_directory.cleanup()

    def test_empty_database_returns_zeroed_analytics(self):
        response = self.client.get("/stats")

        self.assertEqual(response.status_code, 200)
        stats = response.json()
        self.assertEqual(stats["total"], 0)
        self.assertEqual(stats["analyzed_reviews"], 0)
        self.assertEqual(stats["total_text_reviews"], 0)
        self.assertEqual(stats["baseline_reviews"], 0)
        self.assertEqual(stats["baseline_fallback_reviews"], 0)
        self.assertEqual(stats["nlp_model_reviews"], 0)
        self.assertEqual(stats["positive"], 0)
        self.assertEqual(stats["negative"], 0)
        self.assertEqual(stats["neutral"], 0)
        self.assertEqual(stats["mixed"], 0)
        self.assertEqual(stats["average_rating"], None)
        self.assertEqual(stats["rating_distribution"][0]["percentage"], 0)
        self.assertEqual(stats["popular_tags"], [])
        self.assertEqual(stats["activity"], [])

    def test_analytics_use_real_reviews_and_exclude_rating_only_from_sentiment(self):
        database.add_review("Очень вкусно", "positive", "ru", "baseline", None, 5, ["Вкусная еда"])
        database.add_review("Долго ждали", "negative", "ru", "baseline", None, None, ["Долгое ожидание"])
        database.add_review("Обычный опыт", "neutral", "ru", "baseline-fallback", None, 3, ["Чистота"])
        database.add_review("Отличная атмосфера", "positive", "ru", "nlp-rubert-tiny2", 0.92, 4, [])
        database.add_review("", "neutral", "unknown", "not-analyzed", None, 5, ["Вкусная еда"])

        response = self.client.get("/stats?period=30d")

        self.assertEqual(response.status_code, 200)
        stats = response.json()
        self.assertEqual(stats["total"], 5)
        self.assertEqual(stats["total_text_reviews"], 4)
        self.assertEqual(stats["baseline_reviews"], 2)
        self.assertEqual(stats["baseline_fallback_reviews"], 1)
        self.assertEqual(stats["nlp_model_reviews"], 1)
        self.assertEqual(stats["rating_only_reviews"], 1)
        self.assertEqual(stats["analyzed_reviews"], 4)
        self.assertEqual(stats["positive"], 2)
        self.assertEqual(stats["negative"], 1)
        self.assertEqual(stats["neutral"], 1)
        self.assertEqual(stats["sentiment_percentages"], {
            "positive": 50.0,
            "negative": 25.0,
            "neutral": 25.0,
            "mixed": 0.0,
        })
        self.assertEqual(stats["rated_reviews"], 4)
        self.assertEqual(stats["average_rating"], 4.25)
        self.assertEqual(
            [(item["rating"], item["count"]) for item in stats["rating_distribution"]],
            [(5, 2), (4, 1), (3, 1), (2, 0), (1, 0)],
        )
        self.assertEqual(stats["popular_tags"][0], {"tag": "Вкусная еда", "count": 2, "percentage": 40.0})
        self.assertEqual(sum(item["reviews"] for item in stats["activity"]), 5)
        self.assertEqual(sum(item["average_rating"] is not None for item in stats["activity"]), 1)

    def test_mixed_sentiment_counts_percentages_and_rating_comparison(self):
        database.add_review(
            "Хорошая еда, но сервис медленный",
            "mixed",
            "ru",
            "nlp-rubert-tiny2+mixed-signals",
            None,
            2,
        )
        database.add_review("Отличная еда", "positive", "ru", "baseline", None, 5)
        database.add_review("", "neutral", "unknown", "not-analyzed", None, 3)

        response = self.client.get("/stats")
        mixed_filter = self.client.get("/stats?sentiment=mixed")

        self.assertEqual(response.status_code, 200)
        stats = response.json()
        self.assertEqual(stats["analyzed_reviews"], 2)
        self.assertEqual(stats["mixed"], 1)
        self.assertEqual(stats["nlp_model_reviews"], 1)
        self.assertEqual(stats["sentiment_percentages"], {
            "positive": 50.0,
            "negative": 0.0,
            "neutral": 0.0,
            "mixed": 50.0,
        })
        self.assertEqual(
            next(item for item in stats["sentiment_distribution"] if item["sentiment"] == "mixed"),
            {"sentiment": "mixed", "count": 1, "percentage": 50.0},
        )
        self.assertEqual(stats["sentiment_by_rating"][1]["mixed"], 1)
        self.assertEqual(mixed_filter.status_code, 200)
        self.assertEqual(mixed_filter.json()["total"], 1)

    def test_rejects_unknown_period(self):
        response = self.client.get("/stats?period=year")

        self.assertEqual(response.status_code, 422)

    def test_filters_apply_to_metrics_and_comparison_data(self):
        database.add_review("Хороший сервис", "positive", "ru", "baseline", None, 5, ["Хорошее обслуживание"])
        database.add_review("Нормально", "neutral", "ky", "baseline-fallback", None, 3, ["Приемлемые цены"])
        database.add_review("Нет текста", "neutral", "unknown", "not-analyzed", None, 5, [])

        response = self.client.get("/stats?language=ru&sentiment=positive&group_by=weekly")

        self.assertEqual(response.status_code, 200)
        stats = response.json()
        self.assertEqual(stats["total"], 1)
        self.assertEqual(stats["analyzed_reviews"], 1)
        self.assertEqual(stats["rating_distribution"][0]["count"], 1)
        self.assertEqual(stats["sentiment_by_rating"][4]["positive"], 1)
        self.assertEqual(stats["group_by"], "weekly")
        self.assertEqual(len(stats["activity"]), 1)

    def test_review_filters_and_settings_report_actual_data(self):
        database.add_review("Очень вкусная еда", "positive", "ru", "baseline", None, 5, ["Отличная еда"])
        database.add_review("Хорошее место", "positive", "ru", "baseline", None, 4, [])

        reviews = self.client.get("/reviews?language=ru&rating=5&search=ВКУСНАЯ")
        settings = self.client.get("/settings")

        self.assertEqual(reviews.status_code, 200)
        self.assertEqual(len(reviews.json()), 1)
        self.assertEqual(reviews.json()[0]["rating"], 5)
        self.assertEqual(settings.status_code, 200)
        self.assertEqual(settings.json()["database"]["review_count"], 2)
        self.assertEqual([item["code"] for item in settings.json()["supported_languages"]], ["ru", "ky"])
        self.assertIn(settings.json()["nlp_model"]["state"], {"loaded", "downloaded", "unavailable"})
        self.assertTrue(settings.json()["nlp_model"]["label"])

    def test_rejects_inverted_date_range_and_unsupported_language(self):
        inverted_range = self.client.get("/stats?date_from=2026-02-01&date_to=2026-01-01")
        unsupported_language = self.client.get("/reviews?language=en")

        self.assertEqual(inverted_range.status_code, 422)
        self.assertEqual(unsupported_language.status_code, 422)


if __name__ == "__main__":
    unittest.main()
