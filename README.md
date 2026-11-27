# ReviewAI — MVP

Небольшое веб-приложение для сбора отзывов и базового определения их тональности.

## Что уже умеет

- добавлять отзыв через веб-форму;
- относить его к `positive`, `negative` или `neutral`;
- сохранять отзывы в локальную SQLite-базу;
- показывать историю и краткую статистику.

> Классификатор сейчас построен на небольшом словаре слов-маркеров. Это прозрачный baseline для демонстрации, но он не понимает контекст, сарказм, ошибки и кыргызский язык. В дипломной версии его нужно сравнить с NLP-моделями на размеченном наборе данных.

## Быстрый запуск

Нужны Python 3.11+ и Node.js 20+.

### 1. Сервер

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Сервер будет на `http://localhost:8000`, документация API — на `http://localhost:8000/docs`.

### 2. Сайт

В новом окне PowerShell:

```powershell
cd frontend
npm install
npm run dev
```

Откройте `http://localhost:3000`.

## Проверка сервера

```powershell
cd backend
python -m unittest discover -s tests
```

## API

- `GET /health` — проверка работы;
- `GET /reviews` — список отзывов;
- `POST /reviews` — добавить отзыв: `{ "text": "Отличный сервис" }`;
- `GET /stats` — количество отзывов по тональностям.

Данные хранятся локально в `backend/reviewai.db`; этот файл создаётся при первом запуске и намеренно не добавлен в Git.
