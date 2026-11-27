from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .analysis import analyze_review
from .database import add_review, get_stats, initialize_database, list_reviews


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
    text: str = Field(min_length=3, max_length=2000, examples=["Очень вкусно, спасибо!"])
    method: str = Field(default="auto", pattern="^(auto|baseline|nlp)$")


class Review(BaseModel):
    id: int
    text: str
    sentiment: str
    language: str
    classifier: str
    confidence: float | None = None
    created_at: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/reviews", response_model=list[Review])
def get_reviews(sentiment: str | None = None) -> list[dict]:
    if sentiment and sentiment not in {"positive", "negative", "neutral"}:
        raise HTTPException(status_code=422, detail="Неизвестная тональность для фильтра.")
    return list_reviews(sentiment)


@app.post("/reviews", response_model=Review, status_code=201)
def create_review(review: ReviewCreate) -> dict:
    text = review.text.strip()
    if len(text) < 3:
        raise HTTPException(status_code=422, detail="Отзыв должен содержать минимум 3 символа.")
    analysis = analyze_review(text, review.method)
    return add_review(text, analysis.sentiment, analysis.language, analysis.classifier, analysis.confidence)


@app.get("/stats")
def stats() -> dict:
    return get_stats()
