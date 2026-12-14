# ⚡ MediaTracker — Кроссплатформенный трекер просмотра Аниме, Сериалов и Фильмов

Полноценная клиент-серверная платформа с геймификацией, автоматическим парсингом просмотров через браузерное расширение и сквозным покрытием автотестами.

## 🏗 Архитектура и возможности
* **Backend (`Python` + `FastAPI` + `Pydantic`):** REST API с автодокументацией Swagger (`/docs`), интеллектуальный парсер заголовков страниц (определение категории, сезона и серии) и автоматическая загрузка постеров и метаданных через **Shikimori API**.
* **База данных (`Supabase PostgreSQL`):** нормализованная схема из 6 таблиц (`profiles`, `media_items`, `history`, `reviews`, `achievements`, `user_achievements`), защита от дублей просмотров через уникальные индексы и SQL-триггеры для начисления XP, расчёта уровней и открытия **18 ачивок**.
* **Браузерное расширение (`Chrome MV3`):** отслеживание реального времени воспроизведения `<video>` с защитой от накрутки перемоткой (Anti-Cheat: засчитывается при ≥75% живого просмотра без прыжков таймкода) и всплывающие уведомления о получении XP.
* **PWA-дашборд (`HTML/CSS/JS` + `Web Audio API`):** прогресс-бар уровня, фильтрация по категориям, система оценок и заметок, витрина достижений и синтезированные звуковые эффекты при получении наград.
* **QA и DevOps (`pytest` + `Playwright` + `Docker` + `GitHub Actions`):** 16 автотестов (проверка парсера, API и сквозной E2E-прогон интерфейса в headless Chromium), упаковка в Docker-контейнер и CI-пайплайн.

## 📸 Интерфейс

<p align="center">
  <img src="screenshots/1.png" width="420" />
  <img src="screenshots/2.png" width="420" />
</p>

## 🛠 Технологический стек
* **Backend:** Python 3.12, FastAPI, Uvicorn, HTTPX, Pydantic
* **Database:** PostgreSQL (Supabase, PL/pgSQL Triggers)
* **Frontend & Extension:** Vanilla JS (ES6+), HTML5/CSS3, Chrome Extensions API (Manifest V3), Web Audio API
* **Testing & CI/CD:** Pytest, Playwright, Docker, GitHub Actions

## 🚀 Быстрый запуск
### Локально
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```
Откройте `http://127.0.0.1:8000` в браузере.

### В Docker
```bash
docker build -f backend/Dockerfile -t media-tracker .
docker run -p 8000:8000 --env-file backend/.env media-tracker
```
