from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class FactorKUpdate(BaseModel):
    gastos_generales_pct: float | None = None
    beneficio_pct: float | None = None
    gastos_financieros_pct: float | None = None
    gastos_impositivos_pct: float | None = None
    factor_k_calculado: float | None = None


class FactorKResponse(BaseModel):
    id: UUID
    proyecto_id: UUID
    gastos_generales_pct: float
    beneficio_pct: float
    gastos_financieros_pct: float
    gastos_impositivos_pct: float
    factor_k_calculado: float | None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
