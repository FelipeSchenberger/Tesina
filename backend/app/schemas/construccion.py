"""Schemas Pydantic para Construcción."""

import uuid

from pydantic import BaseModel


class ConstruccionCreate(BaseModel):
    nombre: str
    tipo: str = "vivienda"


class ConstruccionUpdate(BaseModel):
    nombre: str | None = None
    tipo: str | None = None


class ConstruccionResponse(BaseModel):
    id: uuid.UUID
    proyecto_id: uuid.UUID
    nombre: str
    tipo: str

    model_config = {"from_attributes": True}
