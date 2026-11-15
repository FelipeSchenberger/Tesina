"""Schemas Pydantic para Componente."""

from pydantic import BaseModel


# ── Request ────────────────────────────────────────────────────────
class ComponenteCreate(BaseModel):
    """Datos requeridos para crear un componente."""

    item_id: int | None = None
    tipo: str
    ancho: float | None = None
    largo: float | None = None
    alto: float | None = None
    posicion_canvas: dict | None = None


class ComponenteUpdate(BaseModel):
    """Datos editables de un componente."""

    item_id: int | None = None
    tipo: str | None = None
    ancho: float | None = None
    largo: float | None = None
    alto: float | None = None
    posicion_canvas: dict | None = None


# ── Response ───────────────────────────────────────────────────────
class ComponenteResponse(BaseModel):
    """Datos completos de un componente."""

    id: int
    construccion_id: int
    item_id: int | None
    tipo: str
    ancho: float | None
    largo: float | None
    alto: float | None
    total_calculado: float | None
    posicion_canvas: dict | None

    model_config = {"from_attributes": True}
