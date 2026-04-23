# Bid Data Ingestion API

A FastAPI-based backend service for automated bid data extraction, storage, and export. The system scrapes procurement bid opportunities from external sources using Playwright, stores them in MySQL, and provides RESTful endpoints for data access and Excel export.

## What It Does

- **Automated Scraping**: Extracts bid data from external procurement websites (e.g., BuildingConnected) using Playwright for browser automation
- **Scheduled Execution**: Runs scraper tasks on a configurable schedule via Celery Beat
- **Data Persistence**: Stores scraped bids in MySQL with SQLAlchemy ORM
- **Task Logging**: Tracks execution status, duration, errors, and record counts for each scrape run
- **Excel Export**: Generates downloadable Excel reports filtered by source via REST API
- **REST API**: Provides endpoints for health checks and bid data export

## How It Works

1. **Scheduler** (Celery Beat) triggers scrape tasks based on configured schedule
2. **Worker** (Celery Worker) picks up task, creates TaskLog entry, launches Playwright browser
3. **Scraper** navigates to target URL, extracts bid data from dynamic table elements
4. **Results** are upserted into the `bids` table (update if link exists, insert otherwise)
5. **TaskLog** is updated with status, duration, record count, and any error messages
6. **API** serves health checks and generates Excel exports from stored bid data

## Architecture

| Component | Technology | Role |
|-----------|------------|------|
| API Server | FastAPI + Uvicorn | REST endpoints, static file serving |
| Task Queue | Celery | Async task execution |
| Scheduler | Celery Beat | Periodic task scheduling |
| Broker/Backend | Redis | Message queue and result storage |
| Database | MySQL | Persistent bid and task log storage |
| ORM | SQLAlchemy | Database abstraction |
| Migrations | Alembic | Schema version control |
| Scraping | Playwright | Headless browser automation |
| Excel Export | openpyxl | Spreadsheet generation |
| Container | Docker Compose | Local dev environment |

## Tech Stack

- **Python 3.11**
- **FastAPI** — Web framework
- **Celery** — Distributed task queue
- **Redis** — Message broker
- **MySQL** — Relational database
- **SQLAlchemy** — ORM
- **Alembic** — Database migrations
- **Playwright** — Browser automation
- **openpyxl** — Excel file generation
- **Docker Compose** — Container orchestration

## Project Structure

```
.
├── alembic.ini              # Alembic configuration
├── requirements.txt         # Python dependencies
├── docker-compose.yml       # Local dev environment
├── Dockerfile               # Container image definition
├── .env.example             # Environment variable template
├── downloads/               # Generated Excel exports (gitignored)
├── alembic/
│   └── versions/            # Database migration scripts
└── app/
    ├── main.py              # FastAPI application entrypoint
    ├── core/
    │   └── config.py        # Settings via pydantic-settings
    ├── db/
    │   ├── base.py          # SQLAlchemy declarative base
    │   └── session.py       # Database engine and session factory
    ├── models/
    │   └── scraper.py       # TaskLog and Bid SQLAlchemy models
    ├── api/
    │   └── export.py        # /get-excel endpoint
    ├── celery/
    │   ├── app.py           # Celery app and beat schedule config
    │   └── tasks.py         # Shared task definitions
    ├── services/
    │   ├── andersen.py      # Andersen scraper implementation
    │   ├── howard.py        # Howard scraper (placeholder)
    │   └── james.py         # James scraper (placeholder)
    └── utils/
        ├── task_wrapper.py  # TaskLog wrapper for scrapers
        ├── excel.py         # Excel generation utility
        └── logging.py       # Custom log handler
```

## Setup

### Prerequisites

- Python 3.11+
- MySQL 8.0+
- Redis 7+
- Docker & Docker Compose (optional)

### Local Development

1. **Clone and create virtual environment**
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # Unix/Mac
   source venv/bin/activate
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Edit .env with your database and Redis credentials
   ```

4. **Run database migrations**
   ```bash
   alembic upgrade head
   ```

5. **Start services**

   Option A — Docker Compose (recommended):
   ```bash
   docker-compose up --build
   ```

   Option B — Manual:
   ```bash
   # Terminal 1: Redis
   docker run --name my-redis -p 6379:6379 -v redis_data:/data redis redis-server --appendonly yes

   # Terminal 2: API
   uvicorn app.main:app --reload

   # Terminal 3: Celery Worker
   celery -A app.celery.app worker --loglevel=info

   # Terminal 4: Celery Beat (scheduler)
   celery -A app.celery.app beat --loglevel=info
   ```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `APP_NAME` | Application name | — |
| `APP_VERSION` | Version string | — |
| `DB_USER` | MySQL username | — |
| `DB_PASSWORD` | MySQL password | — |
| `DB_HOST` | MySQL host | `localhost` |
| `DB_PORT` | MySQL port | `3306` |
| `DB_NAME` | Database name | — |
| `CELERY_BROKER_URL` | Redis broker URL | `redis://localhost:6379/0` |
| `CELERY_RESULT_BACKEND` | Redis result backend | `redis://localhost:6379/0` |

## Database Migrations

Create a new migration after model changes:
```bash
alembic revision --autogenerate -m "description"
alembic upgrade head
```

## Background Jobs / Scheduler

Celery Beat is configured in `app/celery/app.py` with a default 60-second schedule for the `scrape_andersen` task:

```python
celery.conf.beat_schedule = {
    "scrape_andersen_daily": {
        "task": "scrape_andersen",
        "schedule": 60.0,
    }
}
```

To trigger a scrape manually:
```python
from app.celery.tasks import scrape_andersen
scrape_andersen.delay()
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Health check |
| `GET` | `/get-excel?source={source}` | Generate and download Excel report for a source |

### Example: Export Bids to Excel

```bash
curl "http://localhost:8000/get-excel?source=andersen"
```

Response:
```json
{
  "success": true,
  "message": "andersen excel generated successfully.",
  "data": {
    "source": "andersen",
    "records": 42,
    "file_name": "andersen_a1b2c3d4.xlsx",
    "download_url": "http://localhost:8000/downloads/andersen_a1b2c3d4.xlsx"
  }
}
```

## Operational Notes

- **Retry Logic**: Celery tasks can be retried via Celery's built-in retry mechanism. Task logs track retry count.
- **Concurrency**: Scale workers horizontally by running multiple worker processes or containers.
- **Logging**: Task wrapper captures logs to `TaskLog.log` field for debugging failed runs.
- **Upsert**: Bids are upserted based on `source` + `bid_link` uniqueness — existing records are updated, new ones inserted.
- **Headless Scraping**: Playwright runs in headless Chromium mode. Browser dependencies are installed in the Dockerfile.
- **Static Files**: Excel exports are served from the `/downloads` static mount.

## Future Improvements

- Add remaining scraper implementations (howard, james)
- Implement authentication on API endpoints
- Add notification/alerts on scrape errors
- Support multiple export formats (CSV, JSON)
- Add API for CRUD operations on bids
- Implement rate limiting and request throttling
- Add Prometheus metrics endpoint