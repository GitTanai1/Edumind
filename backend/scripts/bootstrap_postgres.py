"""Create the initial EduMind schema on a new PostgreSQL/Supabase database.

Use once for a fresh environment before applying incremental SQL migrations. It is
deliberately not called by the Render web process.
"""
from sqlalchemy import text

from app.db import Base, engine
import app.models  # noqa: F401 - register all mapped models


if not engine.url.drivername.startswith("postgresql"):
    raise SystemExit("DATABASE_URL must point to PostgreSQL for this bootstrap script.")

with engine.begin() as connection:
    connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
Base.metadata.create_all(bind=engine)
print("EduMind PostgreSQL schema is ready.")
