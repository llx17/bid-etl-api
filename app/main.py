from fastapi import FastAPI
from app.core.config import settings
from app.api.export import router
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
)


os.makedirs("downloads", exist_ok=True)

app.mount("/downloads", StaticFiles(directory="downloads"), name="downloads")

app.include_router(router)


@app.get("/health")
def health():
    return {"message": "Scraper API is running"}