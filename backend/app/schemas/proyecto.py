"""Schemas Pydantic para Proyecto."""

from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, Field

from app.models import (
    CondicionFiscalEnum,
    ModalidadEjecucionEnum,
    ModalidadFinanciamientoEnum,
    TipoUbicacionEnum,
)
from app.schemas.factor_k import FactorKResponse

EstadoProyecto = Literal["activo", "cerrado"]


class ProyectoCreate(BaseModel):
    nombre: str
    ubicacion: str | None = None
    modalidad_ejecucion: ModalidadEjecucionEnum = ModalidadEjecucionEnum.AUTOCONSTRUCCION
    tipo_ubicacion: TipoUbicacionEnum = TipoUbicacionEnum.URBANA_LOCAL
    modalidad_financiamiento: ModalidadFinanciamientoEnum = ModalidadFinanciamientoEnum.PROPIETARIO_ANTICIPO
    condicion_fiscal: CondicionFiscalEnum = CondicionFiscalEnum.CONSUMIDOR_FINAL
    plazo_meses_manual: int | None = Field(default=None, ge=1, le=60)


class ProyectoUpdate(BaseModel):
    nombre: str | None = None
    ubicacion: str | None = None
    estado: EstadoProyecto | None = None
    modalidad_ejecucion: ModalidadEjecucionEnum | None = None
    tipo_ubicacion: TipoUbicacionEnum | None = None
    modalidad_financiamiento: ModalidadFinanciamientoEnum | None = None
    condicion_fiscal: CondicionFiscalEnum | None = None
    plazo_meses_manual: int | None = Field(default=None, ge=1, le=60)


class ProyectoResponse(BaseModel):
    id: uuid.UUID
    usuario_id: uuid.UUID
    nombre: str
    ubicacion: str | None
    estado: str
    share_token: str | None
    modalidad_ejecucion: str
    tipo_ubicacion: str
    modalidad_financiamiento: str
    condicion_fiscal: str
    plazo_meses_manual: int | None
    created_at: datetime
    updated_at: datetime
    factor_k: FactorKResponse | None = None

    model_config = {"from_attributes": True}


class ProyectoListResponse(BaseModel):
    id: uuid.UUID
    nombre: str
    ubicacion: str | None
    estado: str
    modalidad_ejecucion: str
    share_token: str | None
    updated_at: datetime
    factor_k: FactorKResponse | None = None

    model_config = {"from_attributes": True}
