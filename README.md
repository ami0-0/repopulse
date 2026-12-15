# RepoPulse

Сервис мониторинга активности GitHub-репозиториев: сбор метрик, хранение снимков и визуализация «пульса» проекта.

## Команда

| Участник | Роль | GitHub | Email |
|---|---|---|---|
| Мясоутов Амирхан Рафаэлович | Тимлид / Архитектура и Документация | [@ami0-0](https://github.com/ami0-0) | amirhanmyasoutov@yandex.ru |
| Бутаковский Егор Владимирович | Backend-разработчик | [@tntkatz](https://github.com/tntkatz) | mrtntkatz@gmail.com |
| Назимова Екатерина Ивановна | Frontend-разработчик | [@UwUshkin](https://github.com/UwUshkin) | ekaterinanazimova07@gmail.com |
| Демешкина Ксения Андреевна | QA / DevOps-инженер | [@ksuah](https://github.com/ksuah) | demeshkinakseniaa@gmail.com |

- **Группа:** 5130904/40107
- **Институт:** Институт компьютерных наук и кибербезопасности (ИКНК), Высшая школа программной инженерии
- **Преподаватель:** ст. преп. Юркин В. А.
- **Год:** 2026

## Описание проекта

RepoPulse — веб-приложение для отслеживания активности GitHub-репозитория. Пользователь указывает `owner/repo`, сервис запрашивает данные через GitHub REST API, рассчитывает ключевые метрики (коммиты, issues, pull requests, звёзды, форки, контрибьюторы), сохраняет снимок в БД и отображает историю на дашборде.

Ключевые свойства:
- интеграция с внешним API (GitHub) с защитой Circuit Breaker и fallback на кэш;
- хранение исторических снимков метрик в PostgreSQL;
- REST API на FastAPI;
- клиентский SPA на React + TypeScript;
- запуск одной командой через Docker Compose.

## Архитектура (кратко)

- **Frontend (React + TS, Nginx)** — UI дашборда, запросы к `/api/*`.
- **Backend (FastAPI)** — REST API, бизнес-логика, расчёт метрик.
- **GitHub Client + Circuit Breaker** — обращение к GitHub API, отказоустойчивость.
- **PostgreSQL** — хранение репозиториев и снимков метрик.

Подробности: C4-диаграммы, ER-диаграмма и расчёты — в `docs/report.pdf` и `docs/diagrams/`.

## Структура репозитория

```text
.
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── db.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── routers/pulse.py
│   │   └── services/        # GitHub client + Circuit Breaker
│   ├── tests/
│   ├── pytest.ini
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                # React + TypeScript SPA
│   ├── src/
│   ├── package.json
│   ├── nginx.conf
│   └── Dockerfile
├── docs/
│   ├── report.tex
│   ├── report.pdf
│   └── diagrams/
├── .github/workflows/ci.yml
├── docker-compose.yml
├── run.sh
└── README.md
```

## Быстрый старт

Требования: Docker и Docker Compose.

```bash
./run.sh
```

Или вручную:

```bash
docker compose up --build
```

После запуска:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs

Опционально можно задать токен GitHub (повышает лимиты API):

```bash
export GITHUB_TOKEN=ghp_xxx
docker compose up --build
```

## Запуск тестов локально

Backend (unit-тесты):

```bash
cd backend
python -m venv .venv
. .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -v
```

Frontend (сборка):

```bash
cd frontend
npm ci
npm run build
```

## API (основные эндпоинты)

- `GET /api/health` — проверка состояния сервиса.
- `POST /api/pulse` — запрос метрик репозитория (тело: `{ "owner": "...", "repo": "..." }`), сохранение снимка.
- `GET /api/pulse/{owner}/{repo}` — получить последний снимок и историю.
- `GET /api/snapshots` — список последних снимков.

## CI

GitHub Actions (`.github/workflows/ci.yml`) запускает backend-тесты и сборку frontend на push/PR в `main`.

## Лицензия

Учебный проект (СПбПУ, 2026).
