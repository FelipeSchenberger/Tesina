"""Schemas Pydantic para cálculo automático y auditoría del Factor K."""

from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.models import (
    CondicionFiscalEnum,
    ModalidadEjecucionEnum,
    ModalidadFinanciamientoEnum,
    TipoUbicacionEnum,
)


class ParametrosObraFactorK(BaseModel):
    modalidad_ejecucion: ModalidadEjecucionEnum = ModalidadEjecucionEnum.AUTOCONSTRUCCION
    tipo_ubicacion: TipoUbicacionEnum = TipoUbicacionEnum.URBANA_LOCAL
    modalidad_financiamiento: ModalidadFinanciamientoEnum = ModalidadFinanciamientoEnum.PROPIETARIO_ANTICIPO
    condicion_fiscal: CondicionFiscalEnum = CondicionFiscalEnum.CONSUMIDOR_FINAL
    plazo_meses_manual: int | None = Field(default=None, ge=1, le=60)


class FactorKManualOverride(BaseModel):
    cioc_porcentaje: float = Field(..., ge=0.0, le=50.0)
    ciop_porcentaje: float = Field(..., ge=0.0, le=50.0)
    contingencias_porcentaje: float = Field(..., ge=0.0, le=30.0)
    financiamiento_porcentaje: float = Field(..., ge=0.0, le=30.0)
    utilidad_porcentaje: float = Field(..., ge=0.0, le=50.0)
    impuestos_porcentaje: float = Field(..., ge=0.0, le=50.0)


class FactorKDirectUpdate(BaseModel):
    """Permite editar el Factor K desde el frontend (campos legacy en decimal o porcentajes)."""

    gastos_generales_pct: float | None = Field(default=None, ge=0.0, le=1.0)
    beneficio_pct: float | None = Field(default=None, ge=0.0, le=1.0)
    gastos_financieros_pct: float | None = Field(default=None, ge=0.0, le=1.0)
    gastos_impositivos_pct: float | None = Field(default=None, ge=0.0, le=1.0)
    cioc_porcentaje: float | None = Field(default=None, ge=0.0, le=50.0)
    ciop_porcentaje: float | None = Field(default=None, ge=0.0, le=50.0)
    contingencias_porcentaje: float | None = Field(default=None, ge=0.0, le=30.0)
    financiamiento_porcentaje: float | None = Field(default=None, ge=0.0, le=30.0)
    utilidad_porcentaje: float | None = Field(default=None, ge=0.0, le=50.0)
    impuestos_porcentaje: float | None = Field(default=None, ge=0.0, le=50.0)


class FactorKResponse(BaseModel):
    id: uuid.UUID
    proyecto_id: uuid.UUID
    cioc_porcentaje: float
    ciop_porcentaje: float
    contingencias_porcentaje: float
    financiamiento_porcentaje: float
    utilidad_porcentaje: float
    impuestos_porcentaje: float
    gastos_generales_pct: float
    beneficio_pct: float
    gastos_financieros_pct: float
    gastos_impositivos_pct: float
    factor_k_calculado: float
    plazo_meses_calculado: int
    es_automatico: bool
    desglose_justificacion: dict[str, Any] | None
    updated_at: datetime

    model_config = {"from_attributes": True}
