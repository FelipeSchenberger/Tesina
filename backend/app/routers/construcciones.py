"""CRUD de construcciones y actualización del Factor K del proyecto."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Construccion, Proyecto, Usuario
from app.routers.deps import get_current_user
from app.schemas.construccion import (
    ConstruccionCreate,
    ConstruccionResponse,
    ConstruccionUpdate,
)
from app.services.factor_k_calculator import FactorKCalculatorService

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}/construcciones",
    tags=["Construcciones"],
)


def _get_proyecto(proyecto_id: uuid.UUID, user: Usuario, db: Session) -> Proyecto:
    proyecto = (
        db.query(Proyecto)
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == user.id)
        .first()
    )
    if proyecto is None:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return proyecto


def _get_construccion(
    construccion_id: uuid.UUID, proyecto_id: uuid.UUID, db: Session
) -> Construccion:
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
    return construccion


@router.post("", response_model=ConstruccionResponse, status_code=status.HTTP_201_CREATED)
def create_construccion(
    proyecto_id: uuid.UUID,
    data: ConstruccionCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto(proyecto_id, user, db)
    construccion = Construccion(
        proyecto=proyecto, nombre=data.nombre, tipo=data.tipo
    )
    db.add(construccion)
    db.flush()
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    db.refresh(construccion)
    return construccion


@router.get("", response_model=list[ConstruccionResponse])
def list_construcciones(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    _get_proyecto(proyecto_id, user, db)
    return (
        db.query(Construccion)
        .filter(Construccion.proyecto_id == proyecto_id)
        .all()
    )


@router.put("/{construccion_id}", response_model=ConstruccionResponse)
def update_construccion(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID,
    data: ConstruccionUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto(proyecto_id, user, db)
    construccion = _get_construccion(construccion_id, proyecto_id, db)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(construccion, field, value)
    db.flush()
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    db.refresh(construccion)
    return construccion


@router.delete("/{construccion_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_construccion(
    proyecto_id: uuid.UUID,
    construccion_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto(proyecto_id, user, db)
    construccion = _get_construccion(construccion_id, proyecto_id, db)
    db.delete(construccion)
    db.flush()
    db.expire(proyecto, ["construcciones"])
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
