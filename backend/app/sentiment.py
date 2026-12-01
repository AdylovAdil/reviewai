"""A deliberately simple, explainable sentiment-analysis baseline."""

import re
import unicodedata

POSITIVE_WORDS = {
    "отличный", "отлично", "хороший", "хорошая", "хорошее", "хорошие", "хорошо",
    "прекрасный", "прекрасная", "прекрасное", "прекрасно",
    "вкусно", "вкусный", "вкусная", "понравилось", "доволен", "довольна", "быстро",
    "рекомендую", "супер", "замечательный", "качественный", "спасибо", "отличное",
    "красивый", "приветливый", "приветливая", "приветливые", "дружелюбный",
    "жакшы", "даамдуу", "рахмат", "сонун",
    "delicious", "good", "great", "excellent", "friendly", "nice", "beautiful",
}
NEGATIVE_WORDS = {
    "плохой", "плохо", "ужасный", "ужасно", "невкусно", "долго", "грязно",
    "дорого", "дорогой", "дорогая", "хамство", "разочарован", "разочарована",
    "не рекомендую", "холодный", "проблема", "обман", "медленно", "медленный",
    "медленная", "плохое", "фигня", "начар", "күттүк", "муздак", "кымбат", "жай",
    "slow", "expensive", "terrible", "bad", "waited", "rude",
}
NEGATIVE_PHRASES = {"не рекомендую", "не приду", "не советую"}
NEGATIONS = {"не", "нет", "not", "never"}
TOKEN_PATTERN = re.compile(r"[\w-]+", flags=re.UNICODE)


def _sentiment_signal_counts(text: str) -> tuple[int, int]:
    normalized = unicodedata.normalize("NFKC", text).casefold().replace("ё", "е")
    tokens = TOKEN_PATTERN.findall(normalized)
    positive = 0
    negative = 0

    for index, token in enumerate(tokens):
        is_positive = token in POSITIVE_WORDS
        is_negative = token in NEGATIVE_WORDS
        if index > 0 and tokens[index - 1] in NEGATIONS:
            is_positive, is_negative = is_negative, is_positive
        positive += is_positive
        negative += is_negative

    negative += sum(phrase in normalized for phrase in NEGATIVE_PHRASES)
    return positive, negative


def has_mixed_signals(text: str) -> bool:
    """Return whether text contains at least one positive and one negative signal."""
    positive, negative = _sentiment_signal_counts(text)
    return positive > 0 and negative > 0


def analyze_sentiment(text: str) -> str:
    """Return positive, negative, neutral or mixed from explainable marker signals."""
    positive, negative = _sentiment_signal_counts(text)
    if positive and negative:
        return "mixed"
    if positive:
        return "positive"
    if negative:
        return "negative"
    return "neutral"
