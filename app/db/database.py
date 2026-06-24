from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


connect_args = {}
if settings.database_url.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_startup_migrations() -> None:
    if not settings.database_url.startswith("sqlite"):
        return

    inspector = inspect(engine)
    if "stream_sessions" not in inspector.get_table_names():
        return

    existing_columns = {column["name"] for column in inspector.get_columns("stream_sessions")}
    with engine.begin() as connection:
        if "google_sheet_id" not in existing_columns:
            connection.execute(text("ALTER TABLE stream_sessions ADD COLUMN google_sheet_id VARCHAR(128)"))

    if "captures" not in inspector.get_table_names():
        return

    indexes = inspector.get_indexes("captures")
    event_id_unique_indexes = [
        index["name"]
        for index in indexes
        if index.get("unique") and index.get("column_names") == ["event_id"]
    ]
    with engine.begin() as connection:
        for index_name in event_id_unique_indexes:
            connection.execute(text(f'DROP INDEX "{index_name}"'))
