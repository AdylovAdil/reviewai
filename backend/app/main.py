from contextlib import asynccontextmanager
from datetime import date
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .analysis import MODEL_ID, analyze_review, nlp_classifier
from .database import add_review, get_database_info, get_stats, initialize_database, list_reviews

RATING_TAGS = {
    1: ["Ужасная еда", "Грубый персонал", "Грязное помещение", "Очень медленное обслуживание", "Долгое ожидание"],
    2: ["Плохое обслуживание", "Невкусная еда", "Завышенные цены", "Медленное обслуживание"],
    3: ["Среднее обслуживание", "Обычная еда", "Есть замечания", "Приемлемые цены"],
    4: ["Вкусная еда", "Хорошее обслуживание", "Чистота", "Уютная атмосфера"],
    5: ["Отличная еда", "Быстрое обслуживание", "Вежливый персонал", "Приятная атмосфера", "Хорошее соотношение цены и качества"],
}
Sentiment = Literal["positive", "negative", "neutral", "mixed"]


@asynccontextmanager
async def lifespan(_: FastAPI):
    initialize_database()
    yield


app = FastAPI(title="ReviewAI API", version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ReviewCreate(BaseModel):
    text: str = Field(default="", max_length=2000, examples=["Очень вкусно, спасибо!"])
    method: str = Field(default="auto", pattern="^(auto|baseline|nlp)$")
    rating: int | None = Field(default=None, ge=1, le=5, strict=True)
    tags: list[str] = Field(default_factory=list)


class Review(BaseModel):
    id: int
    text: str
    sentiment: Sentiment
    language: str
    classifier: str
    confidence: float | None = None
    rating: int | None = None
    tags: list[str]
    created_at: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/reviews", response_model=list[Review])
def get_reviews(
    sentiment: str | None = None,
    language: str | None = None,
    rating: int | None = Query(default=None, ge=1, le=5),
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = Query(default=None, max_length=200),
) -> list[dict]:
    if sentiment and sentiment not in {"positive", "negative", "neutral", "mixed"}:
        raise HTTPException(status_code=422, detail="Неизвестная тональность для фильтра.")
    if language and language not in {"ru", "ky"}:
        raise HTTPException(status_code=422, detail="Неизвестный язык для фильтра.")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="Начало периода не может быть позже его окончания.")
    return list_reviews(
        sentiment,
        language,
        rating,
        date_from.isoformat() if date_from else None,
        date_to.isoformat() if date_to else None,
        search.strip() if search else None,
    )


@app.post("/reviews", response_model=Review, status_code=201)
def create_review(review: ReviewCreate) -> dict:
    text = review.text.strip()
    if not text and review.rating is None:
        raise HTTPException(status_code=422, detail="Добавьте текст отзыва или выберите оценку.")
    if text and len(text) < 3 and review.rating is None:
        raise HTTPException(status_code=422, detail="Отзыв должен содержать минимум 3 символа.")
    if review.rating is None and review.tags:
        raise HTTPException(status_code=422, detail="Для выбора тегов сначала укажите оценку.")
    if review.rating is not None:
        available_tags = RATING_TAGS[review.rating]
        if any(tag not in available_tags for tag in review.tags):
            raise HTTPException(status_code=422, detail="Выбранный тег не подходит для этой оценки.")
    if text:
        analysis = analyze_review(text, review.method)
        sentiment = analysis.sentiment
        language = analysis.language
        classifier = analysis.classifier
        confidence = analysis.confidence
    else:
        sentiment = "neutral"
        language = "unknown"
        classifier = "not-analyzed"
        confidence = None
    return add_review(
        text,
        sentiment,
        language,
        classifier,
        confidence,
        review.rating,
        review.tags,
    )


@app.get("/stats")
def stats(
    period: str = "all",
    language: str | None = None,
    sentiment: str | None = None,
    rating: int | None = Query(default=None, ge=1, le=5),
    date_from: date | None = None,
    date_to: date | None = None,
    group_by: str = "daily",
) -> dict:
    if period not in {"7d", "30d", "90d", "all"}:
        raise HTTPException(status_code=422, detail="Неизвестный период статистики.")
    if language and language not in {"ru", "ky"}:
        raise HTTPException(status_code=422, detail="Неизвестный язык для фильтра.")
    if sentiment and sentiment not in {"positive", "negative", "neutral", "mixed"}:
        raise HTTPException(status_code=422, detail="Неизвестная тональность для фильтра.")
    if group_by not in {"daily", "weekly", "monthly"}:
        raise HTTPException(status_code=422, detail="Неизвестный интервал группировки.")
    if date_from and date_to and date_from > date_to:
        raise HTTPException(status_code=422, detail="Начало периода не может быть позже его окончания.")
    return get_stats(
        period,
        language,
        sentiment,
        rating,
        date_from.isoformat() if date_from else None,
        date_to.isoformat() if date_to else None,
        group_by,
    )


@app.get("/settings")
def settings() -> dict:
    return {
        "project_name": app.title,
        "version": app.version,
        "supported_languages": [
            {"code": "ru", "name": "Русский"},
            {"code": "ky", "name": "Кыргызский"},
        ],
        "database": get_database_info(),
        "nlp_model": {"id": MODEL_ID, **nlp_classifier.status},
    }
