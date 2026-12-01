"""Schemas Pydantic para Componente."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# ── Request ────────────────────────────────────────────────────────
class ComponenteCreate(BaseModel):
    """Datos requeridos para crear un componente."""

    item_id: UUID | None = None
    tipo: str
    ancho: float | None = None
    largo: float | None = None
    alto: float | None = None
    posicion_canvas: dict[str, Any] | None = None


class ComponenteUpdate(BaseModel):
    """Datos editables de un componente."""

    item_id: UUID | None = None
    tipo: str | None = None
    ancho: float | None = None
    largo: float | None = None
    alto: float | None = None
    posicion_canvas: dict[str, Any] | None = None


# ── Response ───────────────────────────────────────────────────────
class ComponenteResponse(BaseModel):
    """Datos completos de un componente."""

    id: UUID
    construccion_id: UUID
    item_id: UUID | None
    tipo: str
    ancho: float | None
    largo: float | None
    alto: float | None
    total_calculado: float | None
    posicion_canvas: dict[str, Any] | None

    model_config = ConfigDict(from_attributes=True)
