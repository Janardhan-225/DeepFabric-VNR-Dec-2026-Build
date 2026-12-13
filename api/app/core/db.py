from collections.abc import Iterator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

options = {}
if settings.sqlalchemy_url.startswith("mysql"):
    options = dict(isolation_level="READ COMMITTED", pool_size=10, max_overflow=40)
engine = create_engine(settings.sqlalchemy_url, pool_pre_ping=True, **options)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Declarative base for all models."""


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def wipe_all_tables() -> None:
    """Empties every table registered on Base. Used by POST /_test/reset."""
    with engine.begin() as conn:
        if engine.dialect.name == "mysql":
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))
            for table in Base.metadata.sorted_tables:
                conn.execute(text(f"TRUNCATE TABLE `{table.name}`"))
            conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
        else:
            for table in reversed(Base.metadata.sorted_tables):
                conn.execute(table.delete())
