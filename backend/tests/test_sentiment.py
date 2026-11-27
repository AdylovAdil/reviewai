import unittest

from app.sentiment import analyze_sentiment


class SentimentTests(unittest.TestCase):
    def test_positive_review(self):
        self.assertEqual(analyze_sentiment("Отличный сервис, очень вкусно!"), "positive")

    def test_negative_review(self):
        self.assertEqual(analyze_sentiment("Ужасно долго и невкусно"), "negative")

    def test_neutral_review(self):
        self.assertEqual(analyze_sentiment("Заказ был сделан во вторник"), "neutral")

    def test_negative_phrase_with_positive_word(self):
        self.assertEqual(analyze_sentiment("Больше сюда не рекомендую"), "negative")

    def test_equal_marker_counts_are_neutral(self):
        self.assertEqual(analyze_sentiment("Хорошо, но дорого"), "neutral")

    def test_kyrgyz_text_is_currently_neutral(self):
        # Documents a known baseline limitation for the future multilingual model.
        self.assertEqual(analyze_sentiment("Тейлөө абдан жакшы болду"), "neutral")


if __name__ == "__main__":
    unittest.main()
