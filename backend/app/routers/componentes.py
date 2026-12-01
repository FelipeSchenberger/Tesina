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


def _calcular_magnitud(
    tipo: str, ancho: float | None, largo: float | None, alto: float | None
) -> float | None:
    if tipo in {"pared", "abertura"} and largo is not None and alto is not None:
        return round(largo * alto, 3)
    if tipo in {"piso", "losa", "contrapiso", "techo"} and ancho is not None and largo is not None:
        return round(ancho * largo, 3)
    if ancho is not None and largo is not None and alto is not None:
        return round(ancho * largo * alto, 3)
    if largo is not None and ancho is None and alto is None:
        return round(largo, 3)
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
    componente = Componente(
        construccion=construccion,
        item_id=data.item_id,
        tipo=data.tipo,
        sistema_constructivo=data.sistema_constructivo,
        ancho=data.ancho,
        largo=data.largo,
        alto=data.alto,
        total_calculado=_calcular_magnitud(
            data.tipo, data.ancho, data.largo, data.alto
        ),
        posicion_canvas=data.posicion_canvas,
    )
    db.add(componente)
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
    proyecto, _ = _validate_ownership(proyecto_id, construccion_id, user, db)
    componente = _get_componente(componente_id, construccion_id, db)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(componente, field, value)
    componente.total_calculado = _calcular_magnitud(
        componente.tipo, componente.ancho, componente.largo, componente.alto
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
    componente = _get_componente(componente_id, construccion_id, db)
    db.delete(componente)
    db.flush()
    db.expire(construccion, ["componentes"])
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
