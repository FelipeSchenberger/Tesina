"""Schemas Pydantic para Construcción."""

from pydantic import BaseModel
from pydantic import ConfigDict
from uuid import UUID


# ── Request ────────────────────────────────────────────────────────
class ConstruccionCreate(BaseModel):
    """Datos requeridos para crear una construcción."""

    nombre: str
    tipo: str | None = None


class ConstruccionUpdate(BaseModel):
    """Datos editables de una construcción."""

    nombre: str | None = None
    tipo: str | None = None


# ── Response ───────────────────────────────────────────────────────
class ConstruccionResponse(BaseModel):
    """Datos completos de una construcción."""

    id: UUID
    proyecto_id: UUID
    nombre: str
    tipo: str | None

    model_config = ConfigDict(from_attributes=True)
