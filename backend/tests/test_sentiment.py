import unittest

from app.sentiment import analyze_sentiment


class SentimentTests(unittest.TestCase):
    def test_positive_review(self):
        self.assertEqual(analyze_sentiment("Отличный сервис, очень вкусно!"), "positive")

    def test_negative_review(self):
        self.assertEqual(analyze_sentiment("Ужасно долго и невкусно"), "negative")

    def test_neutral_review(self):
        self.assertEqual(analyze_sentiment("Заказ был сделан во вторник"), "neutral")


if __name__ == "__main__":
    unittest.main()
