"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API_URL = "/api";
const sentimentLabels = {
  positive: "Положительная",
  neutral: "Нейтральная",
  mixed: "Смешанная",
  negative: "Отрицательная",
};
const sentimentColors = {
  positive: "#2b9a70",
  neutral: "#5b83d7",
  mixed: "#a16bc1",
  negative: "#d85d68",
};
const classifierLabels = {
  baseline: "Словарный baseline",
  "baseline-fallback": "Fallback на baseline",
  "nlp-rubert-tiny2": "RuBERT-tiny2",
  "nlp-rubert-tiny2+mixed-signals": "RuBERT + mixed-сигналы",
  "not-analyzed": "Оценка без текста",
};
const ratingTags = {
  1: ["Ужасная еда", "Грубый персонал", "Грязное помещение", "Очень медленное обслуживание", "Долгое ожидание"],
  2: ["Плохое обслуживание", "Невкусная еда", "Завышенные цены", "Медленное обслуживание"],
  3: ["Среднее обслуживание", "Обычная еда", "Есть замечания", "Приемлемые цены"],
  4: ["Вкусная еда", "Хорошее обслуживание", "Чистота", "Уютная атмосфера"],
  5: ["Отличная еда", "Быстрое обслуживание", "Вежливый персонал", "Приятная атмосфера", "Хорошее соотношение цены и качества"],
};
const navigation = [
  { href: "/", key: "overview", label: "Обзор", icon: "overview" },
  { href: "/analytics", key: "analytics", label: "Аналитика", icon: "analytics" },
  { href: "/reviews", key: "reviews", label: "Отзывы", icon: "reviews" },
  { href: "/add-review", key: "add-review", label: "Добавить отзыв", icon: "add" },
  { href: "/settings", key: "settings", label: "Настройки", icon: "settings" },
];
const pageMeta = {
  overview: { title: "Обзор", description: "Ключевые показатели и последние отзывы" },
  analytics: { title: "Аналитика", description: "Исследуйте оценки, тональность и динамику отзывов" },
  reviews: { title: "Отзывы", description: "Поиск и управление обратной связью клиентов" },
  "add-review": { title: "Добавить отзыв", description: "Сохраните отзыв и получите анализ тональности" },
  settings: { title: "Настройки", description: "Информация о проекте и текущей конфигурации" },
};

function Icon({ name }) {
  const paths = {
    overview: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
    analytics: <><path d="M4 19V5" /><path d="M4 19h17" /><path d="m7 15 4-4 3 2 6-7" /><path d="M17 6h3v3" /></>,
    reviews: <><path d="M7 3h10a3 3 0 0 1 3 3v10a3 3 0 0 1-3 3h-5l-5 2v-2a3 3 0 0 1-3-3V6a3 3 0 0 1 3-3Z" /><path d="M8 9h8M8 13h6" /></>,
    add: <><circle cx="12" cy="12" r="9" /><path d="M12 8v8M8 12h8" /></>,
    settings: <><circle cx="12" cy="12" r="3" /><path d="m19.4 15 .1.1 1.4 1.1-1.4 2.4-1.7-.6a8 8 0 0 1-1.7 1l-.3 1.8h-2.8l-.3-1.8a8 8 0 0 1-1.7-1l-1.7.6-1.4-2.4L7.3 15a8 8 0 0 1 0-2l-1.4-1.1 1.4-2.4 1.7.6a8 8 0 0 1 1.7-1l.3-1.8h2.8l.3 1.8a8 8 0 0 1 1.7 1l1.7-.6 1.4 2.4-1.4 1.1a8 8 0 0 1-.1 2Z" /></>,
  };
  return <svg aria-hidden="true" className="nav-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name]}</svg>;
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail || "Не удалось получить данные с сервера.");
  }
  return response.json();
}

function formatDate(value, options = { day: "numeric", month: "short", year: "numeric" }) {
  return new Date(`${value.replace(" ", "T")}Z`).toLocaleDateString("ru-RU", options);
}

function PageFrame({ page, children }) {
  const meta = pageMeta[page];
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Link className="brand" href="/" aria-label="ReviewAI — обзор">
          <span className="brand-mark">R</span><span>ReviewAI</span>
        </Link>
        <p className="nav-caption">РАБОЧЕЕ ПРОСТРАНСТВО</p>
        <nav className="primary-nav" aria-label="Основная навигация">
          {navigation.map((item) => (
            <Link className={`nav-link ${page === item.key ? "active" : ""}`} href={item.href} key={item.key} aria-current={page === item.key ? "page" : undefined}>
              <Icon name={item.icon} /><span>{item.label}</span>
              {page === item.key && <i className="active-mark" />}
            </Link>
          ))}
        </nav>
        <div className="sidebar-footer">
          <span className="sidebar-status"><i /> SQLite · локальная база</span>
          <small>Платформа аналитики отзывов</small>
        </div>
      </aside>
      <main className="main-content">
        <header className="page-header">
          <div>
            <p className="breadcrumb">ReviewAI <span>/</span> {meta.title}</p>
            <h1>{meta.title}</h1>
            <p>{meta.description}</p>
          </div>
          <Link className="header-action" href="/add-review"><Icon name="add" />Новый отзыв</Link>
        </header>
        {children}
      </main>
    </div>
  );
}

function StatCard({ title, value, note, icon, tone = "blue" }) {
  return (
    <article className="stat-card">
      <div className="stat-top"><span>{title}</span><i className={`stat-icon ${tone}`}>{icon}</i></div>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
  );
}

function ErrorState({ message, onRetry }) {
  return (
    <div className="error-state" role="alert">
      <span>{message}</span>
      {onRetry && <button className="button button-light" onClick={onRetry}>Повторить</button>}
    </div>
  );
}

function EmptyState({ children = "Для выбранных условий пока нет данных." }) {
  return <div className="empty-state"><span className="empty-mark">⌁</span><p>{children}</p></div>;
}

function ReviewCard({ review, compact = false }) {
  const isRatingOnly = !review.text.trim();
  return (
    <article className={`review-card ${compact ? "compact" : ""}`}>
      <div className="review-main">
        <div className="review-meta">
          <time dateTime={review.created_at}>{formatDate(review.created_at)}</time>
          <span className="meta-dot">·</span>
          <span>{review.language === "ru" ? "Русский" : review.language === "ky" ? "Кыргызский" : "Язык не определён"}</span>
        </div>
        <p className={isRatingOnly ? "rating-only-label" : "review-copy"}>
          {isRatingOnly ? "Оценка без текста" : review.text}
        </p>
        <div className="review-details">
          {review.rating ? (
            <span className="review-stars" aria-label={`Оценка ${review.rating} из 5`}>
              {"★".repeat(review.rating)}<i>{"★".repeat(5 - review.rating)}</i>
            </span>
          ) : <span className="review-no-rating">Без оценки</span>}
          {review.tags?.length > 0 && <div className="review-tags">{review.tags.map((tag) => <span className="review-tag" key={tag}>{tag}</span>)}</div>}
        </div>
      </div>
      <div className="review-classification">
        {isRatingOnly
          ? <span className="badge badge-rating-only">Оценка без текста</span>
          : <span className={`badge badge-${review.sentiment}`}>{sentimentLabels[review.sentiment]}</span>}
        <small>{isRatingOnly ? "Тональность не анализировалась" : classifierLabels[review.classifier] || "Анализ текста"}</small>
        {!isRatingOnly && review.confidence != null && <small>{Math.round(review.confidence * 100)}% уверенности</small>}
      </div>
    </article>
  );
}

function LoadingPanel({ children = "Загружаем данные…" }) {
  return <div className="loading-panel" role="status"><span className="spinner" />{children}</div>;
}

function OverviewPage() {
  const [stats, setStats] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setLoading(true);
    setError("");
    try {
      const [nextStats, nextReviews] = await Promise.all([
        fetchJson(`${API_URL}/stats?period=all`),
        fetchJson(`${API_URL}/reviews`),
      ]);
      setStats(nextStats);
      setReviews(nextReviews.slice(0, 5));
    } catch (reason) {
      setError(reason.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => { load(); }, []);

  if (loading && !stats) return <LoadingPanel />;
  if (error && !stats) return <ErrorState message={error} onRetry={load} />;

  return (
    <div className="page-stack">
      {error && <ErrorState message={error} onRetry={load} />}
      <section className="stats-grid" aria-label="Ключевые показатели">
        <StatCard title="Всего отзывов" value={stats?.total ?? 0} note="Все записи в базе" icon="↗" tone="blue" />
        <StatCard title="Средняя оценка" value={stats?.average_rating == null ? "—" : `${stats.average_rating.toFixed(1)} / 5`} note={`${stats?.rated_reviews ?? 0} оценок`} icon="★" tone="amber" />
        <StatCard title="Положительная тональность" value={`${stats?.sentiment_percentages?.positive ?? 0}%`} note={`${stats?.positive ?? 0} из ${stats?.analyzed_reviews ?? 0} текстов`} icon="↗" tone="green" />
        <StatCard title="Смешанная тональность" value={stats?.mixed ?? 0} note={`${stats?.sentiment_percentages?.mixed ?? 0}% текстовых отзывов`} icon="↔" tone="purple" />
        <StatCard title="Текстовых отзывов" value={stats?.total_text_reviews ?? 0} note="Содержат текст" icon="◎" tone="blue" />
        <StatCard title="Словарный baseline" value={stats?.baseline_reviews ?? 0} note="Прямой baseline-анализ" icon="B" tone="slate" />
        <StatCard title="Fallback на baseline" value={stats?.baseline_fallback_reviews ?? 0} note="NLP не применялась" icon="↩" tone="amber" />
        <StatCard title="RuBERT-tiny2" value={stats?.nlp_model_reviews ?? 0} note="Фактические NLP-анализы" icon="N" tone="blue" />
        <StatCard title="Отрицательные" value={stats?.negative ?? 0} note={`${stats?.sentiment_percentages?.negative ?? 0}% текстовых отзывов`} icon="↓" tone="red" />
        <StatCard title="Оценка без текста" value={stats?.rating_only_reviews ?? 0} note="Тональность не анализировалась" icon="★" tone="slate" />
      </section>
      <section className="panel">
        <div className="section-heading">
          <div><p className="eyebrow">Последняя активность</p><h2>Недавние отзывы</h2></div>
          <Link className="text-link" href="/reviews">Все отзывы <span aria-hidden="true">→</span></Link>
        </div>
        {reviews.length ? <div className="review-list">{reviews.map((review) => <ReviewCard key={review.id} review={review} compact />)}</div> : <EmptyState>Пока нет отзывов — добавьте первый, чтобы начать анализ.</EmptyState>}
      </section>
    </div>
  );
}

function ChartPanel({ title, description, children, className = "" }) {
  return (
    <section className={`panel chart-panel ${className}`}>
      <div className="section-heading">
        <div><h2>{title}</h2>{description && <p className="panel-description">{description}</p>}</div>
      </div>
      {children}
    </section>
  );
}

function ChartEmpty({ empty }) {
  return empty ? <EmptyState>{empty}</EmptyState> : null;
}

function AnalyticsPage() {
  const [filters, setFilters] = useState({
    period: "all",
    language: "",
    sentiment: "",
    rating: "",
    date_from: "",
    date_to: "",
    group_by: "daily",
  });
  const [stats, setStats] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const query = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => { if (value) query.set(key, value); });

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await fetchJson(`${API_URL}/stats?${query.toString()}`);
        if (active) setStats(data);
      } catch (reason) {
        if (active) setError(reason.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, [filters]);

  function updateFilter(event) {
    const { name, value } = event.target;
    setFilters((current) => ({ ...current, [name]: value }));
  }

  const sentimentData = stats?.sentiment_distribution || [];
  const ratingData = [...(stats?.rating_distribution || [])].sort((a, b) => a.rating - b.rating);
  const sentimentByRating = stats?.sentiment_by_rating || [];
  const hasSentimentByRating = sentimentByRating.some((item) => item.positive + item.neutral + item.negative + item.mixed > 0);
  const hasRatingData = (stats?.rated_reviews || 0) > 0;
  const tagData = stats?.popular_tags || [];
  const tagChartHeight = Math.max(220, Math.min(420, tagData.slice(0, 10).length * 34 + 48));
  const dateTick = (value) => formatDate(value, { day: "numeric", month: "short" });

  return (
    <div className="page-stack">
      <section className="panel filter-panel">
        <div className="filter-heading"><div><p className="eyebrow">Настройка выборки</p><h2>Фильтры аналитики</h2></div><span className="filter-hint">{loading ? "Обновление…" : "Данные обновлены"}</span></div>
        <div className="filter-grid analytics-filters">
          <label>Период данных<select name="period" value={filters.period} onChange={updateFilter}><option value="all">За всё время</option><option value="7d">Последние 7 дней</option><option value="30d">Последние 30 дней</option><option value="90d">Последние 90 дней</option></select></label>
          <label>Язык<select name="language" value={filters.language} onChange={updateFilter}><option value="">Все языки</option><option value="ru">Русский</option><option value="ky">Кыргызский</option></select></label>
          <label>Тональность<select name="sentiment" value={filters.sentiment} onChange={updateFilter}><option value="">Любая тональность</option><option value="positive">Положительная</option><option value="neutral">Нейтральная</option><option value="mixed">Смешанная</option><option value="negative">Отрицательная</option></select></label>
          <label>Оценка<select name="rating" value={filters.rating} onChange={updateFilter}><option value="">Любая оценка</option>{[5, 4, 3, 2, 1].map((rating) => <option value={rating} key={rating}>{rating} звёзд</option>)}</select></label>
          <label>С даты<input name="date_from" type="date" value={filters.date_from} onChange={updateFilter} /></label>
          <label>По дату<input name="date_to" type="date" value={filters.date_to} onChange={updateFilter} /></label>
          <label>Группировка<select name="group_by" value={filters.group_by} onChange={updateFilter}><option value="daily">По дням</option><option value="weekly">По неделям</option><option value="monthly">По месяцам</option></select></label>
        </div>
      </section>

      {error && <ErrorState message={error} />}
      {loading && !stats ? <LoadingPanel /> : stats && (
        <>
          <section className="stats-grid analytics-summary" aria-label="Итоговые показатели">
            <StatCard title="Отзывов в выборке" value={stats.total} note="С учётом фильтров" icon="↗" tone="blue" />
            <StatCard title="Средняя оценка" value={stats.average_rating == null ? "—" : `${stats.average_rating.toFixed(1)} / 5`} note={`${stats.rated_reviews} оценок`} icon="★" tone="amber" />
            <StatCard title="Текстовых отзывов" value={stats.total_text_reviews} note="Содержат текст" icon="◎" tone="green" />
            <StatCard title="Словарный baseline" value={stats.baseline_reviews} note="Прямой baseline-анализ" icon="B" tone="slate" />
            <StatCard title="Fallback на baseline" value={stats.baseline_fallback_reviews} note="Без NLP-модели" icon="↩" tone="amber" />
            <StatCard title="RuBERT-tiny2" value={stats.nlp_model_reviews} note="Фактические NLP-анализы" icon="N" tone="blue" />
            <StatCard title="Отрицательные отзывы" value={stats.negative} note={`${stats.sentiment_percentages.negative}% проанализированных`} icon="↓" tone="red" />
            <StatCard title="Смешанные отзывы" value={stats.mixed} note={`${stats.sentiment_percentages.mixed}% проанализированных`} icon="↔" tone="purple" />
          </section>
          <section className="charts-grid">
            <ChartPanel title="Распределение тональности" description="Только отзывы с проанализированным текстом">
              <ChartEmpty empty={stats.analyzed_reviews === 0 ? "Нет текстовых отзывов для анализа тональности." : null} />
              {stats.analyzed_reviews > 0 && <div className="chart-body donut-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={sentimentData} dataKey="count" nameKey="sentiment" innerRadius={66} outerRadius={94} paddingAngle={3} stroke="none">
                      {sentimentData.map((item) => <Cell key={item.sentiment} fill={sentimentColors[item.sentiment]} />)}
                    </Pie>
                    <Tooltip formatter={(value, name, item) => [`${value} (${item.payload.percentage}%)`, sentimentLabels[item.payload.sentiment]]} />
                    <Legend formatter={(value) => sentimentLabels[value]} />
                  </PieChart>
                </ResponsiveContainer>
              </div>}
            </ChartPanel>
            <ChartPanel title="Распределение оценок" description="Количество и доля среди отзывов с оценкой">
              <ChartEmpty empty={!hasRatingData ? "Нет оценок для выбранных условий." : null} />
              {hasRatingData && <div className="chart-body">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={ratingData} margin={{ top: 8, right: 12, bottom: 4, left: -14 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="rating" tickFormatter={(value) => `${value} ★`} />
                    <YAxis allowDecimals={false} />
                    <Tooltip formatter={(value, name, item) => [`${value} (${item.payload.percentage}%)`, "Отзывов"]} labelFormatter={(value) => `${value} звёзд`} />
                    <Bar dataKey="count" name="Отзывы" fill="#e2a72d" radius={[6, 6, 0, 0]} maxBarSize={46} />
                  </BarChart>
                </ResponsiveContainer>
              </div>}
            </ChartPanel>
            <ChartPanel title="Активность отзывов" description="Число отзывов за период">
              <ChartEmpty empty={stats.activity.length === 0 ? "За выбранный период отзывов нет." : null} />
              {stats.activity.length > 0 && <div className="chart-body">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={stats.activity} margin={{ top: 8, right: 14, bottom: 4, left: -14 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="date" tickFormatter={dateTick} minTickGap={24} />
                    <YAxis allowDecimals={false} />
                    <Tooltip labelFormatter={(value) => dateTick(value)} formatter={(value) => [value, "Отзывов"]} />
                    <Line type="monotone" dataKey="reviews" name="Отзывы" stroke="#6078d5" strokeWidth={2.5} dot={{ r: 3 }} activeDot={{ r: 5 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>}
            </ChartPanel>
            <ChartPanel title="Средняя оценка во времени" description="Только периоды, в которых есть оценки">
              <ChartEmpty empty={!stats.activity.some((item) => item.average_rating != null) ? "Нет оценок для построения динамики." : null} />
              {stats.activity.some((item) => item.average_rating != null) && <div className="chart-body">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={stats.activity} margin={{ top: 8, right: 14, bottom: 4, left: -14 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="date" tickFormatter={dateTick} minTickGap={24} />
                    <YAxis domain={[0, 5]} ticks={[0, 1, 2, 3, 4, 5]} />
                    <Tooltip labelFormatter={(value) => dateTick(value)} formatter={(value) => [value == null ? "Нет оценок" : `${Number(value).toFixed(1)} / 5`, "Средняя оценка"]} />
                    <Line type="monotone" dataKey="average_rating" name="Средняя оценка" stroke="#e2a72d" strokeWidth={2.5} connectNulls={false} dot={{ r: 3 }} activeDot={{ r: 5 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>}
            </ChartPanel>
            <ChartPanel title="Популярные теги" description="Число отзывов, в которых встречается тег" className="tags-chart-panel">
              <ChartEmpty empty={tagData.length === 0 ? "Теги пока не сохранены." : null} />
              {tagData.length > 0 && <div className="chart-body tags-chart" style={{ height: tagChartHeight }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={tagData.slice(0, 10)} layout="vertical" margin={{ top: 4, right: 28, bottom: 4, left: 4 }}>
                    <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                    <XAxis type="number" allowDecimals={false} />
                    <YAxis type="category" dataKey="tag" width={150} tick={{ fontSize: 11 }} />
                    <Tooltip formatter={(value, name, item) => [`${value} (${item.payload.percentage}%)`, "Отзывы"]} />
                    <Bar dataKey="count" name="Отзывы" fill="#7182dc" radius={[0, 6, 6, 0]} maxBarSize={22} />
                  </BarChart>
                </ResponsiveContainer>
              </div>}
            </ChartPanel>
            <ChartPanel title="Сравнение тональности" description="Распределение текстовых отзывов по оценке">
              <ChartEmpty empty={!hasSentimentByRating ? "Нет текстовых отзывов с оценкой для сравнения." : null} />
              {hasSentimentByRating && <div className="chart-body">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={sentimentByRating} margin={{ top: 8, right: 10, bottom: 4, left: -14 }}>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="rating" tickFormatter={(value) => `${value} ★`} />
                    <YAxis allowDecimals={false} />
                    <Tooltip labelFormatter={(value) => `${value} звёзд`} />
                    <Legend formatter={(value) => sentimentLabels[value]} />
                    <Bar dataKey="positive" name="positive" fill={sentimentColors.positive} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="neutral" name="neutral" fill={sentimentColors.neutral} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="mixed" name="mixed" fill={sentimentColors.mixed} radius={[4, 4, 0, 0]} />
                    <Bar dataKey="negative" name="negative" fill={sentimentColors.negative} radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>}
            </ChartPanel>
          </section>
        </>
      )}
    </div>
  );
}

function ReviewsPage() {
  const [filters, setFilters] = useState({
    search: "",
    sentiment: "",
    language: "",
    rating: "",
    date_from: "",
    date_to: "",
  });
  const [reviews, setReviews] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const pageSize = 10;

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError("");
      const query = new URLSearchParams();
      Object.entries(filters).forEach(([key, value]) => { if (value) query.set(key, value); });
      try {
        const data = await fetchJson(`${API_URL}/reviews?${query.toString()}`);
        if (active) setReviews(data);
      } catch (reason) {
        if (active) setError(reason.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => { active = false; };
  }, [filters]);

  function updateFilter(event) {
    setPage(1);
    const { name, value } = event.target;
    setFilters((current) => ({ ...current, [name]: value }));
  }

  const pageCount = Math.max(1, Math.ceil(reviews.length / pageSize));
  const pageReviews = reviews.slice((page - 1) * pageSize, page * pageSize);

  return (
    <div className="page-stack">
      <section className="panel filter-panel">
        <div className="filter-heading"><div><p className="eyebrow">Каталог</p><h2>Найти отзыв</h2></div><span className="filter-hint">{reviews.length} найдено</span></div>
        <div className="filter-grid review-filters">
          <label className="search-field">Поиск по тексту<input type="search" name="search" value={filters.search} onChange={updateFilter} placeholder="Введите слово или фразу" /></label>
          <label>Оценка<select name="rating" value={filters.rating} onChange={updateFilter}><option value="">Любая оценка</option>{[5, 4, 3, 2, 1].map((rating) => <option value={rating} key={rating}>{rating} звёзд</option>)}</select></label>
          <label>Тональность<select name="sentiment" value={filters.sentiment} onChange={updateFilter}><option value="">Любая</option><option value="positive">Положительная</option><option value="neutral">Нейтральная</option><option value="mixed">Смешанная</option><option value="negative">Отрицательная</option></select></label>
          <label>Язык<select name="language" value={filters.language} onChange={updateFilter}><option value="">Все языки</option><option value="ru">Русский</option><option value="ky">Кыргызский</option></select></label>
          <label>С даты<input type="date" name="date_from" value={filters.date_from} onChange={updateFilter} /></label>
          <label>По дату<input type="date" name="date_to" value={filters.date_to} onChange={updateFilter} /></label>
        </div>
      </section>
      {error && <ErrorState message={error} />}
      <section className="panel">
        <div className="section-heading">
          <div><p className="eyebrow">Обратная связь</p><h2>Все отзывы</h2></div>
          <span className="filter-hint">{loading ? "Обновление…" : `${reviews.length} записей`}</span>
        </div>
        {loading && reviews.length === 0 ? <LoadingPanel /> : pageReviews.length ? (
          <>
            <div className="review-list">{pageReviews.map((review) => <ReviewCard key={review.id} review={review} />)}</div>
            <div className="pagination">
              <span>Страница {page} из {pageCount}</span>
              <div><button className="button button-light" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>Назад</button><button className="button button-light" disabled={page >= pageCount} onClick={() => setPage((current) => current + 1)}>Далее</button></div>
            </div>
          </>
        ) : <EmptyState>{loading ? "Загружаем отзывы…" : "Подходящих отзывов не найдено."}</EmptyState>}
      </section>
    </div>
  );
}

function AddReviewPage() {
  const [text, setText] = useState("");
  const [rating, setRating] = useState(null);
  const [selectedTags, setSelectedTags] = useState([]);
  const [message, setMessage] = useState("");
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(false);

  async function submit(event) {
    event.preventDefault();
    const trimmedText = text.trim();
    if (!trimmedText && rating === null) {
      setMessage("Добавьте текст отзыва или выберите оценку.");
      setError(true);
      return;
    }
    if (trimmedText.length > 0 && trimmedText.length < 3 && rating === null) {
      setMessage("Напишите минимум 3 символа.");
      setError(true);
      return;
    }
    setLoading(true);
    setMessage("");
    setError(false);
    try {
      const review = await fetchJson(`${API_URL}/reviews`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text, rating, tags: selectedTags }),
      });
      setText("");
      setRating(null);
      setSelectedTags([]);
      setMessage(review.classifier === "not-analyzed"
        ? "Оценка сохранена без анализа текста."
        : `Отзыв сохранён. Тональность: ${sentimentLabels[review.sentiment]}.`);
    } catch (reason) {
      setMessage(reason.message);
      setError(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="form-page">
      <section className="panel form-panel">
        <div className="section-heading"><div><p className="eyebrow">Новая запись</p><h2>Поделитесь впечатлением</h2><p className="panel-description">Можно оставить только оценку, только текст или добавить оба варианта.</p></div></div>
        <form onSubmit={submit}>
          <fieldset className="rating-field">
            <legend>Оценка <span>необязательно</span></legend>
            <div className="rating-picker" role="group" aria-label="Оценка от 1 до 5 звёзд">
              {[1, 2, 3, 4, 5].map((value) => <button
                type="button"
                className={rating >= value ? "selected" : ""}
                aria-label={`${value} ${value === 1 ? "звезда" : value < 5 ? "звезды" : "звёзд"}`}
                aria-pressed={rating === value}
                key={value}
                onClick={() => {
                  setRating(rating === value ? null : value);
                  setSelectedTags([]);
                }}
              >★</button>)}
              {rating && <span className="selected-rating">{rating} из 5</span>}
            </div>
          </fieldset>
          {rating && <fieldset className="tag-field">
            <legend>Характеристики <span>можно выбрать несколько</span></legend>
            <div className="tag-options">
              {ratingTags[rating].map((tag) => <button
                type="button"
                className={`tag-option ${selectedTags.includes(tag) ? "selected" : ""}`}
                aria-pressed={selectedTags.includes(tag)}
                key={tag}
                onClick={() => setSelectedTags((current) => (
                  current.includes(tag) ? current.filter((item) => item !== tag) : [...current, tag]
                ))}
              >{tag}</button>)}
            </div>
          </fieldset>}
          <label className="review-input-label" htmlFor="review-text">Текст отзыва <span>необязательно</span></label>
          <textarea id="review-text" value={text} onChange={(event) => setText(event.target.value)} placeholder="Расскажите о своём опыте…" rows={7} maxLength={2000} />
          <div className="form-footer"><span>{text.length}/2000</span><button className="button button-primary" disabled={loading}>{loading ? "Сохраняем…" : "Сохранить отзыв"}</button></div>
        </form>
        {message && <p className={`form-message ${error ? "error" : "success"}`} role={error ? "alert" : "status"}>{message}</p>}
      </section>
      <aside className="form-side-note">
        <span className="note-icon">✦</span>
        <h3>Как это работает</h3>
        <p>Текстовый отзыв автоматически анализируется на тональность и язык. Оценка и выбранные характеристики сохраняются отдельно.</p>
        <div className="note-divider" />
        <small>Поддерживаемые языки анализа</small>
        <strong>Русский и кыргызский</strong>
      </aside>
    </div>
  );
}

function SettingsPage() {
  const [settings, setSettings] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchJson(`${API_URL}/settings`)
      .then(setSettings)
      .catch((reason) => setError(reason.message));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!settings) return <LoadingPanel />;
  const size = settings.database.size_bytes < 1024 * 1024
    ? `${(settings.database.size_bytes / 1024).toFixed(1)} KB`
    : `${(settings.database.size_bytes / (1024 * 1024)).toFixed(1)} MB`;

  return (
    <div className="settings-grid">
      <section className="panel settings-card">
        <div className="section-heading"><div><p className="eyebrow">Проект</p><h2>Общая информация</h2></div><span className="settings-icon">R</span></div>
        <dl className="settings-list">
          <div><dt>Название проекта</dt><dd>{settings.project_name}</dd></div>
          <div><dt>Версия API</dt><dd>{settings.version}</dd></div>
          <div><dt>Интерфейс</dt><dd>ReviewAI Analytics</dd></div>
        </dl>
      </section>
      <section className="panel settings-card">
        <div className="section-heading"><div><p className="eyebrow">Хранилище</p><h2>База данных</h2></div><span className="settings-icon database">▤</span></div>
        <dl className="settings-list">
          <div><dt>Движок</dt><dd>{settings.database.engine}</dd></div>
          <div><dt>Файл</dt><dd>{settings.database.filename}</dd></div>
          <div><dt>Размер</dt><dd>{size}</dd></div>
          <div><dt>Сохранено отзывов</dt><dd>{settings.database.review_count}</dd></div>
        </dl>
      </section>
      <section className="panel settings-card">
        <div className="section-heading"><div><p className="eyebrow">Обработка текста</p><h2>Анализ тональности</h2></div><span className="settings-icon model">◎</span></div>
        <dl className="settings-list">
          <div><dt>Модель</dt><dd>{settings.nlp_model.id}</dd></div>
          <div><dt>Статус</dt><dd><span className={`status-pill ${settings.nlp_model.state === "loaded" ? "ready" : ""}`}><i />{settings.nlp_model.label}</span></dd></div>
        </dl>
      </section>
      <section className="panel settings-card">
        <div className="section-heading"><div><p className="eyebrow">Языки</p><h2>Поддерживаемые языки</h2></div><span className="settings-icon language">文</span></div>
        <div className="language-list">{settings.supported_languages.map((language) => <div className="language-item" key={language.code}><span>{language.code.toUpperCase()}</span><strong>{language.name}</strong><i>Доступен</i></div>)}</div>
      </section>
    </div>
  );
}

export default function ReviewAIPage({ page }) {
  const content = {
    overview: <OverviewPage />,
    analytics: <AnalyticsPage />,
    reviews: <ReviewsPage />,
    "add-review": <AddReviewPage />,
    settings: <SettingsPage />,
  }[page];

  return <PageFrame page={page}>{content}</PageFrame>;
}
