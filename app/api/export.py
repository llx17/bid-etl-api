import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.scraper import Bid
from app.utils.excel import excel_gen

router = APIRouter()

@router.get("/get-excel")
def get_excel(request: Request, source: str = Query(...), db: Session = Depends(get_db),):
    rows = (
        db.query(Bid)
        .filter(Bid.source == source)
        .order_by(Bid.created_at.desc())
        .all()
    )

    if not rows:
        raise HTTPException(
            status_code=404,
            detail=f"No bids found for source: {source}"
        )

    filename = f"{source}_{uuid.uuid4().hex[:8]}.xlsx"

    filepath = excel_gen(rows, filename)

    base_url = str(request.base_url).rstrip("/")

    download_url = f"{base_url}/downloads/{filename}"

    return {
        "success": True,
        "message": f"{source} excel generated successfully.",
        "data": {
            "source": source,
            "records": len(rows),
            "file_name": filename,
            "download_url": download_url
        }
    }