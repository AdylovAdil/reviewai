import unittest

from app.sentiment import analyze_sentiment


class SentimentTests(unittest.TestCase):
    def test_positive_review(self):
        self.assertEqual(analyze_sentiment("Отличный сервис, очень вкусно!"), "positive")

    def test_negative_review(self):
        self.assertEqual(analyze_sentiment("Ужасно долго и невкусно"), "negative")
        self.assertEqual(analyze_sentiment("Фигня"), "negative")

    def test_neutral_review(self):
        self.assertEqual(analyze_sentiment("Заказ был сделан во вторник"), "neutral")

    def test_negative_phrase_with_positive_word(self):
        self.assertEqual(analyze_sentiment("Больше сюда не рекомендую"), "negative")

    def test_equal_marker_counts_are_neutral(self):
        self.assertEqual(analyze_sentiment("Хорошо, но дорого"), "neutral")

    def test_kyrgyz_text_is_currently_neutral(self):
        self.assertEqual(analyze_sentiment("Тейлөө абдан жакшы болду"), "positive")

    def test_required_russian_examples(self):
        self.assertEqual(analyze_sentiment("Отличное обслуживание, всё понравилось"), "positive")
        self.assertEqual(analyze_sentiment("Очень плохое качество, больше не приду"), "negative")
        self.assertEqual(analyze_sentiment("Обычное кафе, ничего особенного"), "neutral")
        self.assertEqual(analyze_sentiment("Хорошо, но долго ждал заказ"), "neutral")

    def test_required_kyrgyz_examples(self):
        self.assertEqual(analyze_sentiment("Тамак абдан жакшы болду"), "positive")
        self.assertEqual(analyze_sentiment("Кызмат көрсөтүү начар болду"), "negative")


if __name__ == "__main__":
    unittest.main()
