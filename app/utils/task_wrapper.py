import logging
import functools
from datetime import datetime, timezone

from app.db.session import SessionLocal
from app.models.scraper import TaskLog
from app.models.scraper import Bid
from app.utils.logging import StringLogHandler


def scraper_task(site: str):
    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(self, *args, **kwargs):
            task_id = self.request.id
            started = datetime.now(timezone.utc)

            string_handler = StringLogHandler()
            string_handler.setFormatter(
                logging.Formatter(
                    "%(asctime)s [%(levelname)s] %(name)s — %(message)s"
                )
            )

            task_logger = logging.getLogger(f"task.{site}.{task_id}")
            task_logger.setLevel(logging.DEBUG)
            task_logger.handlers.clear()
            task_logger.addHandler(string_handler)

            db = SessionLocal()

            log_entry = TaskLog(
                task_id=task_id,
                site=site,
                status="running",
                started=started,
                retry_count=getattr(self.request, "retries", 0),
            )

            db.add(log_entry)
            db.commit()
            db.refresh(log_entry)

            status = "success"
            records_count = 0
            error_message = None

            try:
                result = fn(task_logger, *args, **kwargs)

                if isinstance(result, list):
                    records_count = len(result)

                    for item in result:
                        existing = (
                            db.query(Bid)
                            .filter(
                                Bid.source == item["source"],
                                Bid.bid_link == item["bid_link"],
                            )
                            .first()
                        )

                        if existing:
                            existing.title = item["title"]
                            existing.starting_date = item["starting_date"]
                            existing.closing_date = item["closing_date"]
                            existing.status = True

                        else:
                            db.add(
                                Bid(
                                    source=item["source"],
                                    title=item["title"],
                                    starting_date=item["starting_date"],
                                    closing_date=item["closing_date"],
                                    bid_link=item["bid_link"],
                                    status=True,
                                )
                            )

                    db.commit()

                task_logger.info(f"Inserted/Updated {records_count} rows")

            except Exception as e:
                db.rollback()
                status = "failed"
                error_message = str(e)
                task_logger.exception("Task failed")
                raise

            finally:
                ended = datetime.now(timezone.utc)

                log_entry.status = status
                log_entry.ended = ended
                log_entry.duration = round(
                    (ended - started).total_seconds(), 2
                )
                log_entry.log = string_handler.get_log()
                log_entry.error_message = error_message
                log_entry.records_count = records_count

                db.commit()
                db.close()

                task_logger.removeHandler(string_handler)
                string_handler.close()

        return wrapper

    return decorator