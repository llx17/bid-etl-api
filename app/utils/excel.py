import os
from openpyxl import Workbook


EXPORT_DIR = "downloads"


def excel_gen(rows, filename: str):
    os.makedirs(EXPORT_DIR, exist_ok=True)

    filepath = os.path.join(EXPORT_DIR, filename)

    wb = Workbook()
    ws = wb.active
    ws.title = "Bids"

    ws.append(
        [
            "ID",
            "Source",
            "Title",
            "Starting Date",
            "Closing Date",
            "Bid Link",
            "Status",
            "Created At",
            "Updated At",
        ]
    )

    for row in rows:
        ws.append(
            [
                row.id,
                row.source,
                row.title,
                row.starting_date,
                row.closing_date,
                row.bid_link,
                row.status,
                row.created_at,
                row.updated_at,
            ]
        )

    wb.save(filepath)

    return filepath