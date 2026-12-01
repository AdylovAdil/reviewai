"""Unified analysis service with an explainable baseline and local NLP model."""

from dataclasses import dataclass
from pathlib import Path
import re
import unicodedata

from .sentiment import analyze_sentiment, has_mixed_signals

MODEL_ID = "seara/rubert-tiny2-russian-sentiment"
CACHE_DIR = Path(__file__).resolve().parent.parent / ".hf_cache" / "hub"
KYRGYZ_MARKERS = {
    "абдан",
    "арзан",
    "бар",
    "биз",
    "болду",
    "бүгүн",
    "даамдуу",
    "жакшы",
    "жаман",
    "жок",
    "кызмат",
    "кымбат",
    "күттүм",
    "күттүк",
    "муздак",
    "начар",
    "рахмат",
    "сонун",
    "тамак",
    "тез",
    "ыраазы",
}
RUSSIAN_MARKERS = {
    "без",
    "были",
    "вкусно",
    "вкусный",
    "все",
    "где",
    "долго",
    "дорого",
    "еда",
    "заказ",
    "клиент",
    "место",
    "медленно",
    "нет",
    "обслуживание",
    "отличный",
    "очень",
    "персонал",
    "плохо",
    "плохой",
    "понравилось",
    "почему",
    "пришли",
    "сервис",
    "так",
    "ужасно",
    "хорошо",
    "хороший",
    "цена",
}
KYRGYZ_SPECIFIC_LETTERS = frozenset("ңөүә")
CYRILLIC_PATTERN = re.compile(r"[а-яё]")


@dataclass(frozen=True)
class AnalysisResult:
    sentiment: str
    classifier: str
    language: str
    confidence: float | None = None
    warning: str | None = None


def detect_language(text: str) -> str:
    """Heuristic routing only; short, mixed, and unlisted text may be misidentified."""
    normalized = unicodedata.normalize("NFKC", text).casefold()
    tokens = set(re.findall(r"[^\W_]+", normalized, flags=re.UNICODE))
    has_cyrillic = bool(CYRILLIC_PATTERN.search(normalized))
    has_kyrgyz_signal = bool(tokens & KYRGYZ_MARKERS) or any(
        letter in normalized for letter in KYRGYZ_SPECIFIC_LETTERS
    )
    has_russian_signal = bool(tokens & RUSSIAN_MARKERS)

    if not has_cyrillic:
        return "unknown"
    if has_kyrgyz_signal and has_russian_signal:
        return "mixed"
    if has_kyrgyz_signal:
        return "ky"
    return "ru"


class LocalRussianNlpClassifier:
    """Lazy CPU-only wrapper. Inference only loads an explicitly downloaded local snapshot."""

    def __init__(self) -> None:
        self._pipeline = None
        self._error: str | None = None

    @property
    def status(self) -> dict[str, str]:
        if self._pipeline is not None:
            return {"state": "loaded", "label": "Загружена в память"}
        if self._error is not None:
            return {"state": "unavailable", "label": "Недоступна; используется базовый анализ"}
        if self._cached_model_path() is not None:
            return {"state": "downloaded", "label": "Скачана; будет загружена при анализе"}
        return {"state": "unavailable", "label": "Не скачана; доступен базовый анализ"}

    def _cached_model_path(self) -> Path | None:
        snapshots = CACHE_DIR / f"models--{MODEL_ID.replace('/', '--')}" / "snapshots"
        if not snapshots.is_dir():
            return None
        available = [path for path in snapshots.iterdir() if (path / "config.json").is_file()]
        return max(available, key=lambda path: path.stat().st_mtime) if available else None

    def predict(self, text: str) -> tuple[str, float]:
        if self._pipeline is None:
            model_path = self._cached_model_path()
            if model_path is None:
                raise RuntimeError("Модель не скачана. Выполните `python -m app.download_model`.")
            try:
                from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

                tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
                model = AutoModelForSequenceClassification.from_pretrained(model_path, local_files_only=True)
                self._pipeline = pipeline("text-classification", model=model, tokenizer=tokenizer, device=-1)
            except Exception as error:  # fallback keeps the web app available
                self._error = f"Локальная NLP-модель недоступна: {error.__class__.__name__}"
                raise RuntimeError(self._error) from error

        result = self._pipeline(text, truncation=True, max_length=256)[0]
        label = str(result["label"]).lower()
        if label not in {"positive", "negative", "neutral"}:
            raise RuntimeError(f"Неизвестная метка модели: {label}")
        return label, float(result["score"])


nlp_classifier = LocalRussianNlpClassifier()


def analyze_review(text: str, method: str = "auto") -> AnalysisResult:
    """Analyze text with baseline, NLP, or an automatic safe routing decision."""
    language = detect_language(text)
    if method not in {"auto", "baseline", "nlp"}:
        raise ValueError("method must be auto, baseline or nlp")

    if method == "baseline":
        return AnalysisResult(analyze_sentiment(text), "baseline", language)

    if language != "ru":
        message = "NLP-модель проверена только для русского языка; использован baseline."
        return AnalysisResult(analyze_sentiment(text), "baseline-fallback", language, warning=message)

    try:
        sentiment, confidence = nlp_classifier.predict(text)
        if has_mixed_signals(text):
            return AnalysisResult(
                "mixed",
                "nlp-rubert-tiny2+mixed-signals",
                language,
            )
        return AnalysisResult(sentiment, "nlp-rubert-tiny2", language, confidence)
    except RuntimeError as error:
        return AnalysisResult(analyze_sentiment(text), "baseline-fallback", language, warning=str(error))
