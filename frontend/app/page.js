"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const labels = { positive: "Положительный", negative: "Отрицательный", neutral: "Нейтральный" };

export default function Home() {
  const [text, setText] = useState("");
  const [reviews, setReviews] = useState([]);
  const [stats, setStats] = useState({ total: 0, positive: 0, negative: 0, neutral: 0 });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  async function loadData() {
    try {
      const [reviewsResponse, statsResponse] = await Promise.all([
        fetch(`${API_URL}/reviews`), fetch(`${API_URL}/stats`),
      ]);
      if (!reviewsResponse.ok || !statsResponse.ok) throw new Error();
      setReviews(await reviewsResponse.json());
      setStats(await statsResponse.json());
      setMessage("");
    } catch {
      setMessage("Не удалось подключиться к серверу. Запустите backend на порту 8000.");
    }
  }

  useEffect(() => { loadData(); }, []);

  async function submit(event) {
    event.preventDefault();
    if (text.trim().length < 3) {
      setMessage("Напишите минимум 3 символа.");
      return;
    }
    setLoading(true);
    try {
      const response = await fetch(`${API_URL}/reviews`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text }),
      });
      if (!response.ok) throw new Error();
      const review = await response.json();
      setText("");
      setMessage(`Готово: тональность — ${labels[review.sentiment]}.`);
      await loadData();
    } catch {
      setMessage("Не удалось сохранить отзыв. Проверьте, что сервер запущен.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main>
      <section className="hero">
        <p className="eyebrow">ДЕМОНСТРАЦИОННЫЙ MVP</p>
        <h1>ReviewAI</h1>
        <p className="subtitle">Сбор отзывов и базовый анализ тональности</p>
      </section>
      <section className="grid" aria-label="Статистика отзывов">
        <article><span>Всего</span><strong>{stats.total}</strong></article>
        <article className="positive"><span>Положительных</span><strong>{stats.positive}</strong></article>
        <article className="negative"><span>Отрицательных</span><strong>{stats.negative}</strong></article>
        <article className="neutral"><span>Нейтральных</span><strong>{stats.neutral}</strong></article>
      </section>
      <section className="panel">
        <h2>Оставить отзыв</h2>
        <form onSubmit={submit}>
          <textarea value={text} onChange={(event) => setText(event.target.value)} placeholder="Например: Отличный сервис, обязательно вернусь!" rows="5" />
          <button disabled={loading}>{loading ? "Анализируем…" : "Отправить на анализ"}</button>
        </form>
        {message && <p className="message" role="status">{message}</p>}
      </section>
      <section className="panel">
        <div className="heading"><h2>Последние отзывы</h2><button className="secondary" onClick={loadData}>Обновить</button></div>
        {reviews.length === 0 ? <p className="empty">Отзывов пока нет — добавьте первый.</p> : <div className="reviews">{reviews.map((review) => <article className="review" key={review.id}><p>{review.text}</p><span className={`badge ${review.sentiment}`}>{labels[review.sentiment]}</span></article>)}</div>}
      </section>
      <p className="note">Текущая версия использует словарный baseline. Она не является обученной AI-моделью и нужна как начальная точка для дальнейшего сравнения моделей.</p>
    </main>
  );
}
