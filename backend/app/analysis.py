"""Unified analysis service with an explainable baseline and local NLP model."""

from dataclasses import dataclass
from pathlib import Path
import re

from .sentiment import analyze_sentiment

MODEL_ID = "seara/rubert-tiny2-russian-sentiment"
CACHE_DIR = Path(__file__).resolve().parent.parent / ".hf_cache" / "hub"
KYRGYZ_MARKERS = {"жакшы", "даамдуу", "рахмат", "кызмат", "тамак", "болду", "начар", "күттүк", "муздак"}


@dataclass(frozen=True)
class AnalysisResult:
    sentiment: str
    classifier: str
    language: str
    confidence: float | None = None
    warning: str | None = None


def detect_language(text: str) -> str:
    """Small transparent detector used only to route the classifier, not as a language-ID claim."""
    tokens = set(re.findall(r"[\w-]+", text.lower(), flags=re.UNICODE))
    if tokens & KYRGYZ_MARKERS or any(letter in text.lower() for letter in "ңөү"):
        return "ky"
    if re.search(r"[а-яё]", text.lower()):
        return "ru"
    return "unknown"


class LocalRussianNlpClassifier:
    """Lazy CPU-only wrapper. It never downloads a model while serving an API request."""

    def __init__(self) -> None:
        self._pipeline = None
        self._error: str | None = None

    @property
    def status(self) -> str:
        if self._pipeline is not None:
            return "Загружена"
        if self._error is not None:
            return "Недоступна; используется базовый анализ"
        return "Не загружена; загрузка при первом запросе"

    def predict(self, text: str) -> tuple[str, float]:
        if self._pipeline is None:
            try:
                from huggingface_hub import snapshot_download
                from transformers import pipeline

                model_path = snapshot_download(MODEL_ID, cache_dir=CACHE_DIR, local_files_only=True)
                self._pipeline = pipeline("text-classification", model=model_path, tokenizer=model_path, device=-1)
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
        return AnalysisResult(sentiment, "nlp-rubert-tiny2", language, confidence)
    except RuntimeError as error:
        return AnalysisResult(analyze_sentiment(text), "baseline-fallback", language, warning=str(error))
