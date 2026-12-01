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

    def test_opposing_signals_are_mixed(self):
        examples = [
            "Еда вкусная, но сервис медленный.",
            "Хорошая атмосфера, но очень дорого.",
            "Сотрудники приветливые, но ждал слишком долго.",
        ]
        for text in examples:
            with self.subTest(text=text):
                self.assertEqual(analyze_sentiment(text), "mixed")

    def test_contrast_words_without_opposing_signals_are_not_mixed(self):
        self.assertEqual(analyze_sentiment("Хорошо, но всё как обычно."), "positive")
        self.assertEqual(analyze_sentiment("Хотя ничего особенного."), "neutral")
        self.assertEqual(analyze_sentiment("Хорошо, но."), "positive")

    def test_short_ambiguous_text_is_neutral(self):
        self.assertEqual(analyze_sentiment("Ок."), "neutral")

    def test_negated_positive_marker_does_not_create_mixed_sentiment(self):
        self.assertEqual(analyze_sentiment("Не рекомендую, было не вкусно."), "negative")

    def test_kyrgyz_text_uses_positive_markers(self):
        self.assertEqual(analyze_sentiment("Тейлөө абдан жакшы болду"), "positive")

    def test_kyrgyz_mixed_opinions_are_mixed(self):
        self.assertEqual(analyze_sentiment("Тамак даамдуу, бирок кызмат жай болду."), "mixed")

    def test_english_example_is_mixed(self):
        self.assertEqual(analyze_sentiment("The food is delicious, but the service is slow."), "mixed")
        self.assertEqual(analyze_sentiment("Good atmosphere, but very expensive."), "mixed")
        self.assertEqual(analyze_sentiment("The staff were friendly, but I waited for an hour."), "mixed")
        self.assertEqual(analyze_sentiment("Everything was excellent."), "positive")
        self.assertEqual(analyze_sentiment("The service was terrible."), "negative")
        self.assertEqual(analyze_sentiment("Nothing special."), "neutral")

    def test_required_russian_examples(self):
        self.assertEqual(analyze_sentiment("Отличное обслуживание, всё понравилось"), "positive")
        self.assertEqual(analyze_sentiment("Очень плохое качество, больше не приду"), "negative")
        self.assertEqual(analyze_sentiment("Обычное кафе, ничего особенного"), "neutral")
        self.assertEqual(analyze_sentiment("Хорошо, но долго ждал заказ"), "mixed")

    def test_required_kyrgyz_examples(self):
        self.assertEqual(analyze_sentiment("Тамак абдан жакшы болду"), "positive")
        self.assertEqual(analyze_sentiment("Кызмат көрсөтүү начар болду"), "negative")


if __name__ == "__main__":
    unittest.main()
