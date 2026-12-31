"""Configuración centralizada de la aplicación.

Lee variables de entorno desde el archivo .env y las expone
como una instancia tipada de Settings.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación cargada desde variables de entorno."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
    )

    # ── Base de datos ──────────────────────────────────────────────
    DATABASE_URL: str

    # ── Seguridad / JWT ────────────────────────────────────────────
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── Aplicación ─────────────────────────────────────────────────
    APP_NAME: str = "Tesina - Computos y Presupuestos"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = True
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """Devuelve la instancia de settings cacheada."""
    return Settings()  # type: ignore[call-arg]
