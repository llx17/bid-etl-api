from celery import Celery
from app.core.config import settings

celery = Celery(
    "bid_scraper",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.celery.tasks"]
)

celery.conf.beat_schedule = {
    "scrape_andersen_daily": {
        "task": "scrape_andersen",
        "schedule": 60.0,
    }
}

celery.conf.timezone = "Asia/Kolkata"