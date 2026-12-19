"""Schemas Pydantic para catálogo de corralón y lista de compras verificable."""

from datetime import date
import uuid

from pydantic import BaseModel, Field


class ProductoCorralonResponse(BaseModel):
    id: uuid.UUID
    codigo: str
    nombre: str
    categoria: str
    unidad_calculo: str
    presentacion_comercial: str
    cantidad_por_presentacion: float
    precio_presentacion: float
    precio_unitario_calculo: float
    proveedor: str | None = None
    fecha_actualizacion: date | None = None

    model_config = {"from_attributes": True}


class ProductoCorralonUpdate(BaseModel):
    nombre: str | None = None
    categoria: str | None = None
    unidad_calculo: str | None = None
    presentacion_comercial: str | None = None
    cantidad_por_presentacion: float | None = Field(default=None, gt=0.0)
    precio_presentacion: float | None = Field(default=None, ge=0.0)
    proveedor: str | None = None
    fecha_actualizacion: date | None = None


class DesgloseOrigenMaterial(BaseModel):
    rubro: str
    item_codigo: str | None = None
    descripcion_item: str
    es_automatico: bool
    cantidad_tecnica: float
    unidad_calculo: str


class ListaMaterialItemResponse(BaseModel):
    producto_id: uuid.UUID | None = None
    codigo: str | None = None
    nombre: str
    categoria: str
    unidad_calculo: str
    cantidad_tecnica_neta: float
    presentacion_comercial: str
    cantidad_por_presentacion: float
    cantidad_a_comprar: float
    precio_presentacion: float
    precio_unitario_calculo: float
    subtotal_compra: float
    proveedor: str | None = None
    desglose_origen: list[DesgloseOrigenMaterial] = []


class ListaMaterialesResponse(BaseModel):
    proyecto_id: uuid.UUID
    proyecto_nombre: str
    estado: str
    fecha_precios: date
    materiales: list[ListaMaterialItemResponse]
    mano_de_obra: list[ListaMaterialItemResponse]
    equipos: list[ListaMaterialItemResponse] = []
    total_materiales: float
    total_mano_de_obra: float
    total_equipos: float = 0.0
    total_general_compra: float
