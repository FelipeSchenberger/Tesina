"""Schemas Pydantic para Proyecto."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict
from app.schemas.factor_k import FactorKResponse


# ── Request ────────────────────────────────────────────────────────
class ProyectoCreate(BaseModel):
    """Datos requeridos para crear un proyecto."""

    nombre: str
    ubicacion: str | None = None


class ProyectoUpdate(BaseModel):
    """Datos editables de un proyecto."""

    nombre: str | None = None
    ubicacion: str | None = None
    estado: str | None = None


# ── Response ───────────────────────────────────────────────────────
class ProyectoResponse(BaseModel):
    """Datos completos de un proyecto."""

    id: UUID
    usuario_id: UUID
    nombre: str
    ubicacion: str | None
    estado: str
    share_token: str | None
    created_at: datetime
    updated_at: datetime
    factor_k: FactorKResponse | None = None

    model_config = ConfigDict(from_attributes=True)


class ProyectoListResponse(BaseModel):
    """Versión resumida para listados."""

    id: UUID
    nombre: str
    ubicacion: str | None
    estado: str
    updated_at: datetime
    factor_k: FactorKResponse | None = None

    model_config = ConfigDict(from_attributes=True)
