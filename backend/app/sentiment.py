"""A deliberately simple, explainable sentiment-analysis baseline."""

import re

POSITIVE_WORDS = {
    "отличный", "отлично", "хороший", "хорошо", "прекрасный", "прекрасно",
    "вкусно", "понравилось", "доволен", "довольна", "быстро", "рекомендую",
    "супер", "замечательный", "качественный", "спасибо",
}
NEGATIVE_WORDS = {
    "плохой", "плохо", "ужасный", "ужасно", "невкусно", "долго", "грязно",
    "дорого", "хамство", "разочарован", "разочарована", "не рекомендую",
    "холодный", "проблема", "обман", "медленно",
}


def analyze_sentiment(text: str) -> str:
    """Return positive, negative or neutral based on marker-word counts.

    This is intentionally a baseline, not a trained ML model.
    """
    normalized = text.lower().replace("ё", "е")
    tokens = re.findall(r"[\w-]+", normalized, flags=re.UNICODE)
    positive = sum(token in POSITIVE_WORDS for token in tokens)
    negative = sum(token in NEGATIVE_WORDS for token in tokens)

    # Check phrases that should count as negative despite containing a positive word.
    if "не рекомендую" in normalized:
        negative += 1

    if positive > negative:
        return "positive"
    if negative > positive:
        return "negative"
    return "neutral"
