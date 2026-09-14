import logging, time, uuid
from sqlalchemy import text
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.config import get_settings
from app.api import router
from app.db import Base, engine
import app.models  # Registers metadata before local SQLite schema initialization.

settings=get_settings(); logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
app=FastAPI(title="EduMind API", version="2.0.0")

@app.on_event("startup")
def initialize_local_development_database():
    """Keep first-run local development simple without mutating production schemas."""
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
        with engine.begin() as connection:
            columns = {row[1] for row in connection.execute(text("PRAGMA table_info(courses)"))}
            if "source_type" not in columns:
                connection.execute(text("ALTER TABLE courses ADD COLUMN source_type VARCHAR(40) NOT NULL DEFAULT 'ROADMAP'"))

app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True, allow_methods=["*"], allow_headers=["Authorization","Content-Type"])
@app.middleware("http")
async def observe(request:Request, call_next):
    request_id=str(uuid.uuid4())[:8]; started=time.perf_counter()
    try: response=await call_next(request)
    except Exception:
        logging.exception("request_id=%s route=%s failed",request_id,request.url.path); return JSONResponse(status_code=500,content={"error":{"code":"INTERNAL_ERROR","message":"Something went wrong."}})
    response.headers["X-Request-ID"]=request_id; logging.info("request_id=%s route=%s duration_ms=%d",request_id,request.url.path,(time.perf_counter()-started)*1000); return response
app.include_router(router)
