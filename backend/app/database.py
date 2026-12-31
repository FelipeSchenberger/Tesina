"""Configuración de SQLAlchemy: engine, sesión y Base declarativa."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()


def _normalize_database_url(url: str) -> str:
    """Usa psycopg (v3) por defecto cuando la URL PostgreSQL omite el driver."""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg://", 1)
    return url


engine = create_engine(
    _normalize_database_url(settings.DATABASE_URL),
    pool_pre_ping=True,       # verifica conexiones antes de usarlas
    pool_size=5,
    max_overflow=10,
    echo=settings.DEBUG,      # loguea queries SQL en modo debug
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Clase base para todos los modelos SQLAlchemy."""

    pass


def get_db() -> Generator[Session, None, None]:
    """Dependency de FastAPI que provee una sesión de BD."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
