"""CRUD de componentes con cálculo geométrico y recálculo del Factor K."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Componente, Construccion, Proyecto, Usuario
from app.routers.deps import get_current_user
from app.schemas.componente import (
    ComponenteCreate,
    ComponenteResponse,
    ComponenteUpdate,
)
from app.services.factor_k_calculator import FactorKCalculatorService
from app.services.motor_calculo import (
    WALL_TYPES,
    actualizar_total_componente_y_relacionados,
    sincronizar_largo_muro,
)

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}/construcciones/{construccion_id}/componentes",
    tags=["Componentes"],
)


def _validate_ownership(
    proyecto_id: uuid.UUID, construccion_id: uuid.UUID, user: Usuario, db: Session
) -> tuple[Proyecto, Construccion]:
    proyecto = (
        db.query(Proyecto)
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == user.id)
        .first()
    )
    if proyecto is None:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    construccion = (
        db.query(Construccion)
        .filter(
            Construccion.id == construccion_id,
            Construccion.proyecto_id == proyecto_id,
        )
        .first()
    )
    if construccion is None:
        raise HTTPException(status_code=404, detail="Construcción no encontrada")
    return proyecto, construccion


def _get_componente(
    componente_id: uuid.UUID, construccion_id: uuid.UUID, db: Session
) -> Componente:
    componente = (
        db.query(Componente)
        .filter(
            Componente.id == componente_id,
            Componente.construccion_id == construccion_id,
        )
        .first()
    )
    if componente is None:
        raise HTTPException(status_code=404, detail="Componente no encontrado")
    return componente


def _ensure_abierto(proyecto: Proyecto) -> None:
    if proyecto.estado == "cerrado":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se pueden modificar componentes de un proyecto cerrado",
        )


def _extract_muro_id(posicion_canvas: dict | None) -> str | None:
    if isinstance(posicion_canvas, dict) and posicion_canvas.get("muro_id"):
        return str(posicion_canvas["muro_id"])
    return None


@router.post("", response_model=ComponenteResponse, status_code=status.HTTP_201_CREATED)
def create_componente(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID,
    data: ComponenteCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto, construccion = _validate_ownership(
        proyecto_id, construccion_id, user, db
    )
    _ensure_abierto(proyecto)

    largo = data.largo
    if (data.tipo or "").strip().lower() in WALL_TYPES:
        largo = sincronizar_largo_muro(data.posicion_canvas, data.largo)

    componente = Componente(
        construccion=construccion,
        item_id=data.item_id,
        tipo=data.tipo,
        sistema_constructivo=data.sistema_constructivo,
        ancho=data.ancho,
        largo=largo,
        alto=data.alto,
        posicion_canvas=data.posicion_canvas,
    )
    db.add(componente)
    db.flush()
    actualizar_total_componente_y_relacionados(db, construccion, componente)
    db.flush()
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    db.refresh(componente)
    return componente


@router.get("", response_model=list[ComponenteResponse])
def list_componentes(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    _validate_ownership(proyecto_id, construccion_id, user, db)
    return (
        db.query(Componente)
        .filter(Componente.construccion_id == construccion_id)
        .all()
    )


@router.put("/{componente_id}", response_model=ComponenteResponse)
def update_componente(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID,
    componente_id: uuid.UUID,
    data: ComponenteUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto, construccion = _validate_ownership(proyecto_id, construccion_id, user, db)
    _ensure_abierto(proyecto)
    componente = _get_componente(componente_id, construccion_id, db)
    muro_anterior = _extract_muro_id(componente.posicion_canvas)

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(componente, field, value)

    if (componente.tipo or "").strip().lower() in WALL_TYPES:
        componente.largo = sincronizar_largo_muro(
            componente.posicion_canvas, componente.largo
        )

    muros_afectados = {m for m in (muro_anterior, _extract_muro_id(componente.posicion_canvas)) if m}
    db.flush()
    actualizar_total_componente_y_relacionados(
        db, construccion, componente, muro_ids_afectados=muros_afectados
    )
    db.flush()
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    db.refresh(componente)
    return componente


@router.delete("/{componente_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_componente(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID,
    componente_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto, construccion = _validate_ownership(
        proyecto_id, construccion_id, user, db
    )
    _ensure_abierto(proyecto)
    componente = _get_componente(componente_id, construccion_id, db)
    muro_afectado = _extract_muro_id(componente.posicion_canvas)

    db.delete(componente)
    db.flush()
    if muro_afectado:
        actualizar_total_componente_y_relacionados(
            db, construccion, None, muro_ids_afectados={muro_afectado}
        )
        db.flush()
    db.expire(construccion, ["componentes"])
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
