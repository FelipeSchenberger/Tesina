from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ItemPresupuestoResponse(BaseModel):
    id: UUID
    rubro_id: UUID
    codigo: str
    descripcion: str
    unidad: str
    costo_unitario_referencia: float | None
    fecha_precio: date | None
    sistema_constructivo: str

    model_config = ConfigDict(from_attributes=True)


class RubroResponse(BaseModel):
    id: UUID
    codigo: str
    nombre: str
    orden: int
    porcentaje_referencia: float | None
    items: list[ItemPresupuestoResponse]

    model_config = ConfigDict(from_attributes=True)
