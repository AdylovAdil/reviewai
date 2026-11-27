import unittest

from app.analysis import analyze_review, detect_language


class AnalysisServiceTests(unittest.TestCase):
    def test_detects_russian_and_kyrgyz_routing(self):
        self.assertEqual(detect_language("Отличный сервис"), "ru")
        self.assertEqual(detect_language("Тамак абдан жакшы болду"), "ky")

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


if __name__ == "__main__":
    unittest.main()
