"""Router de Proyectos: CRUD y configuración del Factor K."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FactorKProyecto, Proyecto, Usuario
from app.routers.deps import get_current_user
from app.schemas.factor_k import FactorKResponse, FactorKUpdate
from app.schemas.proyecto import ProyectoCreate, ProyectoListResponse, ProyectoResponse, ProyectoUpdate

router = APIRouter(prefix="/api/proyectos", tags=["Proyectos"])


def _get_proyecto_or_404(proyecto_id: UUID, usuario_id: UUID, db: Session) -> Proyecto:
    proyecto = db.query(Proyecto).filter(
        Proyecto.id == proyecto_id,
        Proyecto.usuario_id == usuario_id,
    ).first()
    if not proyecto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado")
    return proyecto


@router.post("", response_model=ProyectoResponse, status_code=status.HTTP_201_CREATED, summary="Crear proyecto")
def create_proyecto(
    data: ProyectoCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Crea el proyecto y su Factor K inicial dentro de la misma transacción."""
    proyecto = Proyecto(usuario_id=user.id, nombre=data.nombre, ubicacion=data.ubicacion)
    try:
        db.add(proyecto)
        db.flush()
        db.add(FactorKProyecto(proyecto_id=proyecto.id, factor_k_calculado=1.54132))
        db.commit()
        db.refresh(proyecto)
    except Exception:
        db.rollback()
        raise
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


@router.get("/shared/{token}", response_model=ProyectoResponse, summary="Ver proyecto por link público", tags=["Compartir"])
def get_shared_proyecto(token: str, db: Session = Depends(get_db)):
    proyecto = db.query(Proyecto).filter(Proyecto.share_token == token).first()
    if not proyecto:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Proyecto no encontrado o link inválido")
    return proyecto


@router.get("/{proyecto_id}", response_model=ProyectoResponse, summary="Detalle de proyecto")
def get_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return _get_proyecto_or_404(proyecto_id, user.id, db)


@router.put("/{proyecto_id}", response_model=ProyectoResponse, summary="Editar proyecto")
def update_proyecto(
    proyecto_id: UUID,
    data: ProyectoUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(proyecto, field, value)
    db.commit()
    db.refresh(proyecto)
    return proyecto


@router.delete("/{proyecto_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar proyecto")
def delete_proyecto(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    db.delete(proyecto)
    db.commit()


@router.get("/{proyecto_id}/factor-k", response_model=FactorKResponse, summary="Consultar Factor K")
def get_factor_k(
    proyecto_id: UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    if not proyecto.factor_k:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Factor K no encontrado")
    return proyecto.factor_k


@router.put("/{proyecto_id}/factor-k", response_model=FactorKResponse, summary="Actualizar Factor K")
def update_factor_k(
    proyecto_id: UUID,
    data: FactorKUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    factor_k = proyecto.factor_k
    if not factor_k:
        factor_k = FactorKProyecto(proyecto_id=proyecto.id, factor_k_calculado=1.54132)
        db.add(factor_k)
    for field, value in data.model_dump(exclude_unset=True, exclude_none=True).items():
        setattr(factor_k, field, value)
    db.commit()
    db.refresh(factor_k)
    return factor_k
