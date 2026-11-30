"""Schemas Pydantic para Componente."""

from datetime import datetime
import uuid

from pydantic import BaseModel


class ComponenteCreate(BaseModel):
    item_id: uuid.UUID | None = None
    tipo: str
    sistema_constructivo: str = "mamposteria"
    ancho: float | None = None
    largo: float | None = None
    alto: float | None = None
    posicion_canvas: dict | None = None


class ComponenteUpdate(BaseModel):
    item_id: uuid.UUID | None = None
    tipo: str | None = None
    sistema_constructivo: str | None = None
    ancho: float | None = None
    largo: float | None = None
    alto: float | None = None
    posicion_canvas: dict | None = None


class ComponenteResponse(BaseModel):
    id: uuid.UUID
    construccion_id: uuid.UUID
    item_id: uuid.UUID | None
    tipo: str
    sistema_constructivo: str
    ancho: float | None
    largo: float | None
    alto: float | None
    total_calculado: float | None
    posicion_canvas: dict | None
    created_at: datetime

    model_config = {"from_attributes": True}
