"""Gestión, auditoría y recálculo del Factor K."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Proyecto, Usuario
from app.routers.deps import get_current_user
from app.schemas.factor_k import (
    FactorKDirectUpdate,
    FactorKManualOverride,
    FactorKResponse,
    ParametrosObraFactorK,
)
from app.services.factor_k_calculator import FactorKCalculatorService

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}/factor-k",
    tags=["Factor K"],
)


def _get_proyecto_usuario(
    proyecto_id: uuid.UUID, user: Usuario, db: Session
) -> Proyecto:
    proyecto = (
        db.query(Proyecto)
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == user.id)
        .first()
    )
    if proyecto is None:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return proyecto


def _ensure_abierto(proyecto: Proyecto) -> None:
    if proyecto.estado == "cerrado":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede modificar el Factor K de un proyecto cerrado",
        )


@router.get("", response_model=FactorKResponse, summary="Consultar Factor K y justificación")
def obtener_factor_k(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    factor_k = proyecto.factor_k or FactorKCalculatorService.recalcular_desde_proyecto(
        db, proyecto
    )
    db.commit()
    return factor_k


@router.put("/parametros", response_model=FactorKResponse)
def actualizar_parametros_obra(
    proyecto_id: uuid.UUID,
    datos: ParametrosObraFactorK,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    _ensure_abierto(proyecto)
    proyecto.modalidad_ejecucion = datos.modalidad_ejecucion.value
    proyecto.tipo_ubicacion = datos.tipo_ubicacion.value
    proyecto.modalidad_financiamiento = datos.modalidad_financiamiento.value
    proyecto.condicion_fiscal = datos.condicion_fiscal.value
    proyecto.plazo_meses_manual = datos.plazo_meses_manual
    if proyecto.factor_k is not None:
        proyecto.factor_k.es_automatico = True
    db.flush()
    factor_k = FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    return factor_k


@router.put("/manual", response_model=FactorKResponse)
def fijar_factor_k_manual(
    proyecto_id: uuid.UUID,
    datos: FactorKManualOverride,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    _ensure_abierto(proyecto)
    factor_k = proyecto.factor_k or FactorKCalculatorService.recalcular_desde_proyecto(
        db, proyecto
    )
    factor_k.es_automatico = False
    factor_k.cioc_porcentaje = datos.cioc_porcentaje
    factor_k.ciop_porcentaje = datos.ciop_porcentaje
    factor_k.contingencias_porcentaje = datos.contingencias_porcentaje
    factor_k.financiamiento_porcentaje = datos.financiamiento_porcentaje
    factor_k.utilidad_porcentaje = datos.utilidad_porcentaje
    factor_k.impuestos_porcentaje = datos.impuestos_porcentaje
    factor_k.desglose_justificacion = {
        "modo": "Porcentajes definidos manualmente por el profesional a cargo."
    }
    FactorKCalculatorService._sincronizar_y_calcular(factor_k)
    db.commit()
    return factor_k


@router.put("", response_model=FactorKResponse, summary="Editar Factor K directamente")
def actualizar_factor_k_directo(
    proyecto_id: uuid.UUID,
    datos: FactorKDirectUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    _ensure_abierto(proyecto)
    factor_k = proyecto.factor_k or FactorKCalculatorService.recalcular_desde_proyecto(
        db, proyecto
    )
    factor_k.es_automatico = False

    if datos.cioc_porcentaje is not None:
        factor_k.cioc_porcentaje = datos.cioc_porcentaje
    if datos.ciop_porcentaje is not None:
        factor_k.ciop_porcentaje = datos.ciop_porcentaje
    if datos.gastos_generales_pct is not None and datos.cioc_porcentaje is None and datos.ciop_porcentaje is None:
        factor_k.cioc_porcentaje = 0.0
        factor_k.ciop_porcentaje = round(datos.gastos_generales_pct * 100.0, 4)

    if datos.contingencias_porcentaje is not None:
        factor_k.contingencias_porcentaje = datos.contingencias_porcentaje
    if datos.financiamiento_porcentaje is not None:
        factor_k.financiamiento_porcentaje = datos.financiamiento_porcentaje
    if datos.gastos_financieros_pct is not None and datos.contingencias_porcentaje is None and datos.financiamiento_porcentaje is None:
        factor_k.contingencias_porcentaje = 0.0
        factor_k.financiamiento_porcentaje = round(datos.gastos_financieros_pct * 100.0, 4)

    if datos.utilidad_porcentaje is not None:
        factor_k.utilidad_porcentaje = datos.utilidad_porcentaje
    elif datos.beneficio_pct is not None:
        factor_k.utilidad_porcentaje = round(datos.beneficio_pct * 100.0, 4)

    if datos.impuestos_porcentaje is not None:
        factor_k.impuestos_porcentaje = datos.impuestos_porcentaje
    elif datos.gastos_impositivos_pct is not None:
        factor_k.impuestos_porcentaje = round(datos.gastos_impositivos_pct * 100.0, 4)

    factor_k.desglose_justificacion = {
        "modo": "Porcentajes editados manualmente desde el proyecto."
    }
    FactorKCalculatorService._sincronizar_y_calcular(factor_k)
    db.commit()
    db.refresh(factor_k)
    return factor_k
