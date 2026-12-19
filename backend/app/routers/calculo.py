"""Endpoints de recálculo estructural, advertencias y presupuesto con Factor K."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import (
    Advertencia,
    Componente,
    ComponenteAutomatico,
    Construccion,
    Proyecto,
    Usuario,
)
from app.routers.deps import get_current_user
from app.schemas.calculo import (
    AdvertenciaResponse,
    ComponenteAutomaticoResponse,
    PresupuestoResponse,
    RecalculoEstructuraResponse,
    ResumenEstructuraResponse,
)
from app.schemas.corralon import ListaMaterialesResponse
from app.services.motor_calculo import (
    nivel_advertencia,
    recalcular_estructura_proyecto,
)
from app.services.presupuesto import (
    calcular_lista_materiales_proyecto,
    calcular_presupuesto_proyecto,
)

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}",
    tags=["Cálculo y Presupuesto"],
)


def _get_proyecto_usuario(
    proyecto_id: uuid.UUID, user: Usuario, db: Session
) -> Proyecto:
    proyecto = (
        db.query(Proyecto)
        .options(
            selectinload(Proyecto.factor_k),
            selectinload(Proyecto.advertencias),
            selectinload(Proyecto.construcciones)
            .selectinload(Construccion.componentes)
            .selectinload(Componente.materiales),
            selectinload(Proyecto.construcciones).selectinload(
                Construccion.componentes_automaticos
            ),
        )
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == user.id)
        .first()
    )
    if proyecto is None:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return proyecto


def _serialize_auto(auto: ComponenteAutomatico) -> ComponenteAutomaticoResponse:
    dims = auto.dimensiones or {}
    return ComponenteAutomaticoResponse(
        id=auto.id,
        construccion_id=auto.construccion_id,
        tipo=auto.tipo,
        subtipo=dims.get("subtipo"),
        cantidad=float(auto.cantidad),
        unidad=str(dims.get("unidad") or "u"),
        dimensiones=dims,
        posicion_canvas=dims.get("posicion_canvas"),
    )


def _serialize_advertencia(adv: Advertencia) -> AdvertenciaResponse:
    return AdvertenciaResponse(
        id=adv.id,
        proyecto_id=adv.proyecto_id,
        tipo=adv.tipo,
        nivel=nivel_advertencia(adv.tipo),
        mensaje=adv.mensaje,
        created_at=adv.created_at,
    )


@router.post(
    "/componentes-automaticos/recalcular",
    response_model=RecalculoEstructuraResponse,
    summary="Recalcular cómputos, estructura derivada (columnas, vigas, cimientos) y advertencias",
)
def recalcular_componentes_automaticos(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    if proyecto.estado == "cerrado":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede recalcular la estructura de un proyecto cerrado",
        )
    if construccion_id is not None:
        existe = (
            db.query(Construccion)
            .filter(
                Construccion.id == construccion_id,
                Construccion.proyecto_id == proyecto.id,
            )
            .first()
        )
        if existe is None:
            raise HTTPException(status_code=404, detail="Construcción no encontrada")

    autos, advertencias, resumen = recalcular_estructura_proyecto(
        db=db,
        proyecto=proyecto,
        construccion_id=construccion_id,
    )
    db.commit()
    for auto in autos:
        db.refresh(auto)
    for adv in advertencias:
        db.refresh(adv)

    return RecalculoEstructuraResponse(
        proyecto_id=proyecto.id,
        construccion_id=construccion_id,
        componentes_automaticos=[_serialize_auto(a) for a in autos],
        advertencias=[_serialize_advertencia(a) for a in advertencias],
        resumen=ResumenEstructuraResponse(**resumen),
    )


@router.get(
    "/componentes-automaticos",
    response_model=list[ComponenteAutomaticoResponse],
    summary="Listar componentes estructurales automáticos inferidos",
)
def listar_componentes_automaticos(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    query = (
        db.query(ComponenteAutomatico)
        .join(Construccion, ComponenteAutomatico.construccion_id == Construccion.id)
        .filter(Construccion.proyecto_id == proyecto.id)
    )
    if construccion_id is not None:
        query = query.filter(ComponenteAutomatico.construccion_id == construccion_id)
    return [_serialize_auto(a) for a in query.all()]


@router.get(
    "/advertencias",
    response_model=list[AdvertenciaResponse],
    summary="Listar advertencias técnicas y económicas del proyecto",
)
def listar_advertencias(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    advertencias = (
        db.query(Advertencia)
        .filter(Advertencia.proyecto_id == proyecto.id)
        .order_by(Advertencia.created_at.desc())
        .all()
    )
    return [_serialize_advertencia(a) for a in advertencias]


@router.get(
    "/presupuesto",
    response_model=PresupuestoResponse,
    summary="Obtener presupuesto completo agrupado por rubro con Factor K",
)
def obtener_presupuesto(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    presupuesto = calcular_presupuesto_proyecto(
        db=db,
        proyecto=proyecto,
        sincronizar_materiales=(proyecto.estado != "cerrado"),
    )
    db.commit()
    return presupuesto


@router.get(
    "/lista-materiales",
    response_model=ListaMaterialesResponse,
    summary="Obtener lista verificable de materiales a comprar en corralón y mano de obra",
)
def obtener_lista_materiales(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_usuario(proyecto_id, user, db)
    return calcular_lista_materiales_proyecto(db=db, proyecto=proyecto)
