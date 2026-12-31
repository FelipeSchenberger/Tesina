"""Schemas Pydantic para exportación y vista pública compartida (/share/:token)."""

from datetime import date, datetime
import uuid

from pydantic import BaseModel

from app.schemas.calculo import AdvertenciaResponse, PresupuestoResponse
from app.schemas.corralon import ListaMaterialesResponse


class ShareTokenResponse(BaseModel):
    proyecto_id: uuid.UUID
    share_token: str


class SharedConstruccionSummary(BaseModel):
    id: uuid.UUID
    nombre: str
    tipo: str | None = None


class SharedComputoItemResponse(BaseModel):
    construccion_nombre: str
    es_automatico: bool
    tipo: str
    subtipo: str | None = None
    largo: float | None = None
    ancho: float | None = None
    alto: float | None = None
    cantidad: float
    unidad: str
    codigo_item: str | None = None
    descripcion_item: str


class SharedProyectoResponse(BaseModel):
    nombre: str
    ubicacion: str | None = None
    estado: str
    modalidad_ejecucion: str
    fecha_precios: date
    updated_at: datetime
    construcciones: list[SharedConstruccionSummary]
    presupuesto: PresupuestoResponse
    computo: list[SharedComputoItemResponse]
    lista_materiales: ListaMaterialesResponse
    advertencias: list[AdvertenciaResponse]
