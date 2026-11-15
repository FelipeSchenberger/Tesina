"""Schemas Pydantic para Proyecto."""

from datetime import datetime

from pydantic import BaseModel

from app.models.proyecto import EstadoProyecto


# ── Request ────────────────────────────────────────────────────────
class ProyectoCreate(BaseModel):
    """Datos requeridos para crear un proyecto."""

    nombre: str
    ubicacion: str | None = None


class ProyectoUpdate(BaseModel):
    """Datos editables de un proyecto."""

    nombre: str | None = None
    ubicacion: str | None = None
    estado: EstadoProyecto | None = None


# ── Response ───────────────────────────────────────────────────────
class ProyectoResponse(BaseModel):
    """Datos completos de un proyecto."""

    id: int
    usuario_id: int
    nombre: str
    ubicacion: str | None
    estado: EstadoProyecto
    share_token: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProyectoListResponse(BaseModel):
    """Versión resumida para listados."""

    id: int
    nombre: str
    ubicacion: str | None
    estado: EstadoProyecto
    updated_at: datetime

    model_config = {"from_attributes": True}
