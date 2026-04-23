import logging
from datetime import datetime
from playwright.sync_api import sync_playwright


BASE_URL = "https://app.buildingconnected.com"
URL = "https://app.buildingconnected.com/public/547fb31fc53dad04001543ac"


def parse_date(value: str):
    """
    Converts 5/8/2026 -> datetime
    Returns None if '--' or blank
    """
    if not value or value.strip() == "--":
        return None

    try:
        return datetime.strptime(value.strip(), "%m/%d/%Y")
    except Exception:
        return None


def andersen(logger: logging.Logger):
    results = []

    logger.info("Starting Andersen scrape...")

    with sync_playwright() as p:
        browser = None

        try:
            logger.info("Launching browser")
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()

            logger.info(f"Navigating to {URL}")
            page.goto(URL, wait_until="networkidle", timeout=60000)

            logger.info("Waiting for table")
            page.wait_for_selector(".fixedDataTableLayout_rowsContainer", timeout=30000)

            rows = page.query_selector_all(
                ".fixedDataTableRowLayout_rowWrapper"
            )

            logger.info(f"Found {len(rows)} rows")

            for idx, row in enumerate(rows):

                title_el = row.query_selector("[data-id='project-name']")
                if not title_el:
                    continue

                title = title_el.inner_text().strip()

                href = title_el.get_attribute("href")
                bid_link = f"{BASE_URL}{href}" if href else URL

                cells = row.query_selector_all(
                    ".date-time-card__PlanRoomDateText-sc-13cvz0m-1 span"
                )

                closing_date = None
                starting_date = None

                # Column order:
                # first date = Bids Due
                # second date = Published
                if len(cells) >= 1:
                    closing_date = parse_date(cells[0].inner_text())

                if len(cells) >= 2:
                    starting_date = parse_date(cells[1].inner_text())

                item = {
                    "source": "andersen",
                    "title": title,
                    "starting_date": starting_date,
                    "closing_date": closing_date,
                    "bid_link": bid_link,
                }

                results.append(item)

                logger.debug(
                    f"{idx+1}. {title} | start={starting_date} | close={closing_date}"
                )

            logger.info(f"Scrape complete — {len(results)} bids extracted")

        except Exception as e:
            logger.exception(f"Scrape failed: {e}")
            raise

        finally:
            if browser:
                browser.close()

    return results