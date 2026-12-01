import unittest
from unittest.mock import patch

from app.analysis import analyze_review, detect_language


class AnalysisServiceTests(unittest.TestCase):
    def test_detects_cyrillic_russian(self):
        self.assertEqual(detect_language("Отличный сервис"), "ru")

    def test_detects_kyrgyz_specific_characters(self):
        self.assertEqual(detect_language("Кызмат көрсөтүү жакшы"), "ky")

    def test_detects_kyrgyz_marker_words(self):
        self.assertEqual(detect_language("Тамак абдан жакшы болду"), "ky")

    def test_kyrgyz_particle_is_not_enough_to_mark_text_as_mixed(self):
        self.assertEqual(detect_language("Жакшы да"), "ky")

    def test_detects_mixed_russian_and_kyrgyz(self):
        self.assertEqual(detect_language("Очень вкусно, бирок кызмат жакшы"), "mixed")

    def test_unknown_for_text_without_cyrillic(self):
        self.assertEqual(detect_language("Great service"), "unknown")

    def test_baseline_result_has_consistent_metadata(self):
        result = analyze_review("Очень вкусно, спасибо", "baseline")
        self.assertEqual(result.sentiment, "positive")
        self.assertEqual(result.classifier, "baseline")
        self.assertEqual(result.language, "ru")
        self.assertIsNone(result.confidence)

    def test_nlp_request_for_kyrgyz_falls_back_transparently(self):
        result = analyze_review("Кызмат көрсөтүү начар болду", "nlp")
        self.assertEqual(result.classifier, "baseline-fallback")
        self.assertEqual(result.language, "ky")
        self.assertIsNotNone(result.warning)

    def test_mixed_language_does_not_use_russian_nlp_model(self):
        with patch("app.analysis.nlp_classifier.predict") as predict:
            result = analyze_review("Очень вкусно, бирок кызмат жакшы")

        self.assertEqual(result.classifier, "baseline-fallback")
        self.assertEqual(result.language, "mixed")
        predict.assert_not_called()

    def test_russian_mixed_sentiment_overrides_three_class_model_transparently(self):
        with patch("app.analysis.nlp_classifier.predict", return_value=("positive", 0.94)):
            result = analyze_review("Еда вкусная, но сервис медленный.")

        self.assertEqual(result.sentiment, "mixed")
        self.assertEqual(result.classifier, "nlp-rubert-tiny2+mixed-signals")
        self.assertIsNone(result.confidence)

    def test_kyrgyz_mixed_sentiment_uses_baseline_fallback(self):
        with patch("app.analysis.nlp_classifier.predict") as predict:
            result = analyze_review("Тамак даамдуу, бирок кызмат жай болду.")

        self.assertEqual(result.sentiment, "mixed")
        self.assertEqual(result.classifier, "baseline-fallback")
        self.assertEqual(result.language, "ky")
        predict.assert_not_called()

    def test_russian_uses_baseline_fallback_when_local_model_is_unavailable(self):
        with patch("app.analysis.nlp_classifier.predict", side_effect=RuntimeError("model unavailable")):
            result = analyze_review("Отличный сервис")

        self.assertEqual(result.classifier, "baseline-fallback")
        self.assertEqual(result.language, "ru")
        self.assertIn("model unavailable", result.warning)


if __name__ == "__main__":
    unittest.main()
