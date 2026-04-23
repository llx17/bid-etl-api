from celery import shared_task
from app.services.andersen import andersen
from app.utils.task_wrapper import scraper_task


@shared_task(bind=True, name="scrape_andersen")
@scraper_task(site="andersen")
def scrape_andersen(logger):
    return andersen(logger)