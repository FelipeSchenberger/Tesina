"""Router de proyectos: CRUD, Factor K automático y acceso compartido."""

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Proyecto, Usuario
from app.routers.deps import get_current_user
from app.schemas.calculo import CierreProyectoResponse
from app.schemas.proyecto import (
    ProyectoCreate,
    ProyectoListResponse,
    ProyectoResponse,
    ProyectoUpdate,
)
from app.services.factor_k_calculator import FactorKCalculatorService
from app.services.presupuesto import cerrar_proyecto_con_snapshot

router = APIRouter(prefix="/api/proyectos", tags=["Proyectos"])


def _get_proyecto_or_404(
    proyecto_id: uuid.UUID, usuario_id: uuid.UUID, db: Session
) -> Proyecto:
    proyecto = (
        db.query(Proyecto)
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == usuario_id)
        .first()
    )
    if proyecto is None:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return proyecto


# La ruta estática debe registrarse antes de /{proyecto_id}.
@router.get(
    "/shared/{token}",
    response_model=ProyectoResponse,
    summary="Ver proyecto por link público",
    tags=["Compartir"],
)
def get_shared_proyecto(token: str, db: Session = Depends(get_db)):
    proyecto = db.query(Proyecto).filter(Proyecto.share_token == token).first()
    if proyecto is None:
        raise HTTPException(
            status_code=404, detail="Proyecto no encontrado o link inválido"
        )
    return proyecto


@router.post(
    "",
    response_model=ProyectoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear proyecto con cálculo automático de Factor K",
)
def create_proyecto(
    data: ProyectoCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = Proyecto(
        usuario_id=user.id,
        nombre=data.nombre,
        ubicacion=data.ubicacion,
        modalidad_ejecucion=data.modalidad_ejecucion.value,
        tipo_ubicacion=data.tipo_ubicacion.value,
        modalidad_financiamiento=data.modalidad_financiamiento.value,
        condicion_fiscal=data.condicion_fiscal.value,
        plazo_meses_manual=data.plazo_meses_manual,
        share_token=secrets.token_urlsafe(16),
    )
    db.add(proyecto)
    db.flush()
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    db.refresh(proyecto)
    return proyecto


@router.get("", response_model=list[ProyectoListResponse], summary="Listar mis proyectos")
def list_proyectos(
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return (
        db.query(Proyecto)
        .filter(Proyecto.usuario_id == user.id)
        .order_by(Proyecto.updated_at.desc())
        .all()
    )


@router.get("/{proyecto_id}", response_model=ProyectoResponse, summary="Detalle de proyecto")
def get_proyecto(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return _get_proyecto_or_404(proyecto_id, user.id, db)


@router.put("/{proyecto_id}", response_model=ProyectoResponse, summary="Editar proyecto")
def update_proyecto(
    proyecto_id: uuid.UUID,
    data: ProyectoUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(proyecto, field, value.value if hasattr(value, "value") else value)
    db.flush()
    FactorKCalculatorService.recalcular_desde_proyecto(db, proyecto)
    db.commit()
    db.refresh(proyecto)
    return proyecto


@router.put(
    "/{proyecto_id}/cerrar",
    response_model=CierreProyectoResponse,
    summary="Cerrar proyecto y congelar snapshot de precios de materiales",
)
def cerrar_proyecto(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    resultado = cerrar_proyecto_con_snapshot(db, proyecto)
    db.commit()
    return resultado


@router.delete("/{proyecto_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_proyecto(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    db.delete(proyecto)
    db.commit()
