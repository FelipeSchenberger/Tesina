"""Schemas Pydantic para Construcción."""

from pydantic import BaseModel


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

    id: int
    proyecto_id: int
    nombre: str
    tipo: str | None

    model_config = {"from_attributes": True}
