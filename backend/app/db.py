from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import get_settings

settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, pool_pre_ping=True, connect_args=connect_args)
if settings.database_url.startswith("postgresql"):
    @event.listens_for(engine, "connect")
    def register_pgvector(dbapi_connection, _connection_record):
        # Needed by psycopg so Python lists bind cleanly to vector columns.
        from pgvector.psycopg import register_vector
        register_vector(dbapi_connection)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
