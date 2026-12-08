from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings


REQUIRED_TABLES = {
    "users",
    "refresh_tokens",
    "predictions",
    "recommendations",
    "chat_messages",
    "prediction_feedback",
    "recommendation_cache",
}


class Database:
    def __init__(self, settings: Settings):
        self.engine = create_engine(
            settings.database_url,
            pool_pre_ping=True,
            pool_recycle=1800,
            future=True,
        )
        self.sessions = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

    def verify_schema(self) -> None:
        present = set(inspect(self.engine).get_table_names(schema="public"))
        missing = REQUIRED_TABLES - present
        if missing:
            raise RuntimeError(
                "PostgreSQL schema is missing required tables: "
                + ", ".join(sorted(missing))
            )

    def session(self) -> Generator[Session, None, None]:
        session = self.sessions()
        try:
            yield session
        finally:
            session.close()

    def close(self) -> None:
        self.engine.dispose()