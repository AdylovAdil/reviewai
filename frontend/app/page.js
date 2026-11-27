"use client";

import { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
const labels = { positive: "Положительный", negative: "Отрицательный", neutral: "Нейтральный" };
const descriptions = { positive: "Положительная оценка", negative: "Требует внимания", neutral: "Нейтральная оценка" };
const classifierLabels = { baseline: "Базовый метод", "baseline-fallback": "Базовый метод", "nlp-rubert-tiny2": "NLP-модель" };

export default function Home() {
  const [text, setText] = useState("");
  const [reviews, setReviews] = useState([]);
  const [stats, setStats] = useState({ total: 0, positive: 0, negative: 0, neutral: 0 });
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState("all");

  async function loadData(clearMessage = true) {
    try {
      const [reviewsResponse, statsResponse] = await Promise.all([
        fetch(`${API_URL}/reviews`), fetch(`${API_URL}/stats`),
      ]);
      if (!reviewsResponse.ok || !statsResponse.ok) throw new Error();
      setReviews(await reviewsResponse.json());
      setStats(await statsResponse.json());
      if (clearMessage) setMessage("");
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
      await loadData(false);
    } catch {
      setMessage("Не удалось сохранить отзыв. Проверьте, что сервер запущен.");
    } finally {
      setLoading(false);
    }
  }

  function share(value) {
    if (!stats.total) return "0%";
    return `${Math.round((value / stats.total) * 100)}%`;
  }

  const filteredReviews = filter === "all" ? reviews : reviews.filter((review) => review.sentiment === filter);

  return (
    <main className="dashboard">
      <header className="hero">
        <div className="brand"><span className="brand-mark">R</span><span>ReviewAI</span></div>
        <div className="hero-copy">
          <p className="eyebrow">Панель отзывов</p>
          <h1>Отзывы в одном месте</h1>
          <p className="subtitle">Добавляйте отзывы, отслеживайте тональность и замечайте изменения в оценках клиентов.</p>
        </div>
      </header>
      <section className="stats" aria-label="Статистика отзывов">
        <article className="stat-card total"><div><span>Всего отзывов</span><strong>{stats.total}</strong></div><i aria-hidden="true">⌁</i></article>
        {Object.entries(labels).map(([sentiment, label]) => <article className={`stat-card ${sentiment}`} key={sentiment}><div><span>{label}</span><strong>{stats[sentiment]}</strong><small>{share(stats[sentiment])} от общего числа</small></div><i aria-hidden="true" /></article>)}
      </section>
      <section className="distribution" aria-label="Распределение тональностей"><div className="distribution-heading"><span>Распределение тональности</span><small>{stats.total} отзывов</small></div><div className="distribution-bar"><i className="positive" style={{ width: share(stats.positive) }} /><i className="neutral" style={{ width: share(stats.neutral) }} /><i className="negative" style={{ width: share(stats.negative) }} /></div></section>
      <section className="content-grid">
        <section className="panel add-review">
          <div className="section-heading"><div><p className="kicker">Новый отзыв</p><h2>Добавить отзыв</h2></div></div>
        <form onSubmit={submit}>
          <label htmlFor="review-text">Текст отзыва</label>
          <textarea id="review-text" value={text} onChange={(event) => setText(event.target.value)} placeholder="Например: Отличный сервис, обязательно вернусь!" rows="7" />
          <div className="form-footer"><span>{text.trim().length}/2000</span><button disabled={loading}>{loading ? "Сохраняем…" : "Добавить отзыв"}</button></div>
        </form>
        {message && <p className="message" role="status">{message}</p>}
        </section>
        <section className="panel recent-reviews">
          <div className="heading"><div><p className="kicker">История</p><h2>Последние отзывы</h2></div><div className="review-actions"><select aria-label="Фильтр по тональности" value={filter} onChange={(event) => setFilter(event.target.value)}><option value="all">Все</option>{Object.entries(labels).map(([value, label]) => <option value={value} key={value}>{label}</option>)}</select><button className="secondary" onClick={loadData}>Обновить</button></div></div>
          {filteredReviews.length === 0 ? <p className="empty">Подходящих отзывов пока нет.</p> : <div className="reviews">{filteredReviews.map((review) => <article className="review" key={review.id}><div className="review-text"><p>{review.text}</p><time dateTime={review.created_at}>{new Date(`${review.created_at}Z`).toLocaleDateString("ru-RU", { day: "numeric", month: "short", year: "numeric" })} · {classifierLabels[review.classifier] || "Базовый метод"}</time></div><div className="review-status"><span className={`badge ${review.sentiment}`}>{labels[review.sentiment]}</span><small>{review.confidence ? `${Math.round(review.confidence * 100)}% уверенности` : descriptions[review.sentiment]}</small></div></article>)}</div>}
        </section>
      </section>
    </main>
  );
}
