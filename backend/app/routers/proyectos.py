"""Router de Proyectos: CRUD completo + compartir por link público."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.proyecto import Proyecto
from app.models.usuario import Usuario
from app.routers.deps import get_current_user
from app.schemas.proyecto import (
    ProyectoCreate,
    ProyectoListResponse,
    ProyectoResponse,
    ProyectoUpdate,
)

router = APIRouter(prefix="/api/proyectos", tags=["Proyectos"])


# ── Helpers ────────────────────────────────────────────────────────
def _get_proyecto_or_404(
    proyecto_id: int, usuario_id: int, db: Session
) -> Proyecto:
    """Busca un proyecto asegurando que pertenezca al usuario."""
    proyecto = (
        db.query(Proyecto)
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == usuario_id)
        .first()
    )
    if not proyecto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proyecto no encontrado",
        )
    return proyecto


# ── Endpoints ──────────────────────────────────────────────────────
@router.post(
    "",
    response_model=ProyectoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear proyecto",
)
def create_proyecto(
    data: ProyectoCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Crea un nuevo proyecto asociado al usuario autenticado."""
    proyecto = Proyecto(
        usuario_id=user.id,
        nombre=data.nombre,
        ubicacion=data.ubicacion,
    )
    db.add(proyecto)
    db.commit()
    db.refresh(proyecto)
    return proyecto


@router.get(
    "",
    response_model=list[ProyectoListResponse],
    summary="Listar mis proyectos",
)
def list_proyectos(
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Retorna todos los proyectos del usuario autenticado."""
    return (
        db.query(Proyecto)
        .filter(Proyecto.usuario_id == user.id)
        .order_by(Proyecto.updated_at.desc())
        .all()
    )


@router.get(
    "/{proyecto_id}",
    response_model=ProyectoResponse,
    summary="Detalle de proyecto",
)
def get_proyecto(
    proyecto_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Retorna el detalle de un proyecto del usuario."""
    return _get_proyecto_or_404(proyecto_id, user.id, db)


@router.put(
    "/{proyecto_id}",
    response_model=ProyectoResponse,
    summary="Editar proyecto",
)
def update_proyecto(
    proyecto_id: int,
    data: ProyectoUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Actualiza los campos de un proyecto existente."""
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(proyecto, field, value)

    db.commit()
    db.refresh(proyecto)
    return proyecto


@router.delete(
    "/{proyecto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar proyecto",
)
def delete_proyecto(
    proyecto_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Elimina un proyecto y todas sus construcciones/componentes en cascada."""
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    db.delete(proyecto)
    db.commit()


# ── Link público ──────────────────────────────────────────────────
@router.get(
    "/shared/{token}",
    response_model=ProyectoResponse,
    summary="Ver proyecto por link público",
    tags=["Compartir"],
)
def get_shared_proyecto(token: str, db: Session = Depends(get_db)):
    """Acceso público de solo lectura a un proyecto compartido."""
    proyecto = db.query(Proyecto).filter(Proyecto.share_token == token).first()
    if not proyecto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proyecto no encontrado o link inválido",
        )
    return proyecto
