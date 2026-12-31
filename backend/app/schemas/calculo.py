"""Schemas Pydantic para cálculo estructural, advertencias, presupuesto y cierre."""

from datetime import date, datetime
from typing import Any
import uuid

from pydantic import BaseModel


class ComponenteAutomaticoResponse(BaseModel):
    id: uuid.UUID
    construccion_id: uuid.UUID
    tipo: str
    subtipo: str | None = None
    cantidad: float
    unidad: str = "u"
    dimensiones: dict[str, Any] | None = None
    posicion_canvas: dict[str, Any] | None = None


class AdvertenciaResponse(BaseModel):
    id: uuid.UUID
    proyecto_id: uuid.UUID
    tipo: str
    nivel: str
    mensaje: str
    created_at: datetime


class ResumenEstructuraResponse(BaseModel):
    total_columnas: int
    total_vigas: int
    total_dinteles: int
    total_cimientos: int
    total_capas_aisladoras: int = 0
    volumen_hormigon_m3: float
    longitud_vigas_ml: float
    longitud_cimientos_ml: float
    superficie_capa_aisladora_m2: float = 0.0
    componentes_manuales_actualizados: int


class RecalculoEstructuraResponse(BaseModel):
    proyecto_id: uuid.UUID
    construccion_id: uuid.UUID | None = None
    componentes_automaticos: list[ComponenteAutomaticoResponse]
    advertencias: list[AdvertenciaResponse]
    resumen: ResumenEstructuraResponse


class InsumoDespieceResponse(BaseModel):
    insumo_id: uuid.UUID
    tipo: str
    descripcion: str
    unidad: str
    rendimiento: float
    cantidad_calculada: float
    precio_unitario: float
    subtotal: float
    precio_congelado: bool = False


class DetalleComponentePresupuesto(BaseModel):
    componente_id: uuid.UUID
    construccion_id: uuid.UUID
    tipo_componente: str
    cantidad: float


class PresupuestoItemResponse(BaseModel):
    componente_id: uuid.UUID
    construccion_id: uuid.UUID
    es_automatico: bool
    tipo_componente: str
    item_id: uuid.UUID | None = None
    codigo_item: str | None = None
    descripcion: str
    unidad: str
    cantidad: float
    cantidad_elementos: int = 1
    costo_unitario_directo: float
    costo_directo: float
    costo_final_con_k: float
    origen_precio: str  # "despiece_insumos" | "precio_base_item" | "sin_precio"
    insumos_despiece: list[InsumoDespieceResponse] = []
    detalle_componentes: list[DetalleComponentePresupuesto] = []


class PresupuestoRubroResponse(BaseModel):
    rubro_id: uuid.UUID | None = None
    codigo: str
    nombre: str
    orden: int
    subtotal_directo: float
    subtotal_final: float
    items: list[PresupuestoItemResponse]


class DesgloseFactorKPresupuesto(BaseModel):
    factor_k_calculado: float
    es_automatico: bool
    cioc_porcentaje: float
    ciop_porcentaje: float
    contingencias_porcentaje: float
    financiamiento_porcentaje: float
    utilidad_porcentaje: float
    impuestos_porcentaje: float
    gastos_generales_pct: float
    gastos_financieros_pct: float
    beneficio_pct: float
    gastos_impositivos_pct: float
    plazo_meses_calculado: int
    desglose_justificacion: dict[str, Any] | None = None


class PresupuestoResponse(BaseModel):
    proyecto_id: uuid.UUID
    proyecto_nombre: str
    estado: str
    costo_directo_total: float
    factor_k_aplicado: float
    costo_total_final: float
    desglose_factor_k: DesgloseFactorKPresupuesto
    fecha_precios: date
    rubros: list[PresupuestoRubroResponse]
    advertencias: list[AdvertenciaResponse]


class CierreProyectoResponse(BaseModel):
    proyecto_id: uuid.UUID
    estado: str
    materiales_congelados: int
    factor_k_snapshot: float
    costo_directo_total: float
    costo_total_final: float
    fecha_cierre: datetime
