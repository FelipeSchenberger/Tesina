"""Router de Construcciones: CRUD dentro de un proyecto."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.construccion import Construccion
from app.models.proyecto import Proyecto
from app.models.usuario import Usuario
from app.routers.deps import get_current_user
from app.schemas.construccion import (
    ConstruccionCreate,
    ConstruccionResponse,
    ConstruccionUpdate,
)

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}/construcciones",
    tags=["Construcciones"],
)


# ── Helpers ────────────────────────────────────────────────────────
def _get_proyecto_del_usuario(
    proyecto_id: int, user: Usuario, db: Session
) -> Proyecto:
    """Verifica que el proyecto exista y pertenezca al usuario."""
    proyecto = (
        db.query(Proyecto)
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == user.id)
        .first()
    )
    if not proyecto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Proyecto no encontrado",
        )
    return proyecto


def _get_construccion_or_404(
    construccion_id: int, proyecto_id: int, db: Session
) -> Construccion:
    """Busca una construcción dentro del proyecto."""
    construccion = (
        db.query(Construccion)
        .filter(
            Construccion.id == construccion_id,
            Construccion.proyecto_id == proyecto_id,
        )
        .first()
    )
    if not construccion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Construcción no encontrada",
        )
    return construccion


# ── Endpoints ──────────────────────────────────────────────────────
@router.post(
    "",
    response_model=ConstruccionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear construcción",
)
def create_construccion(
    proyecto_id: int,
    data: ConstruccionCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Agrega una nueva construcción al proyecto (ej: casa, garaje, quincho)."""
    _get_proyecto_del_usuario(proyecto_id, user, db)

    construccion = Construccion(
        proyecto_id=proyecto_id,
        nombre=data.nombre,
        tipo=data.tipo,
    )
    db.add(construccion)
    db.commit()
    db.refresh(construccion)
    return construccion


@router.get(
    "",
    response_model=list[ConstruccionResponse],
    summary="Listar construcciones",
)
def list_construcciones(
    proyecto_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Retorna las construcciones del proyecto."""
    _get_proyecto_del_usuario(proyecto_id, user, db)
    return (
        db.query(Construccion)
        .filter(Construccion.proyecto_id == proyecto_id)
        .all()
    )


@router.put(
    "/{construccion_id}",
    response_model=ConstruccionResponse,
    summary="Editar construcción",
)
def update_construccion(
    proyecto_id: int,
    construccion_id: int,
    data: ConstruccionUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Actualiza una construcción existente."""
    _get_proyecto_del_usuario(proyecto_id, user, db)
    construccion = _get_construccion_or_404(construccion_id, proyecto_id, db)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(construccion, field, value)

    db.commit()
    db.refresh(construccion)
    return construccion


@router.delete(
    "/{construccion_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar construcción",
)
def delete_construccion(
    proyecto_id: int,
    construccion_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Elimina una construcción y sus componentes en cascada."""
    _get_proyecto_del_usuario(proyecto_id, user, db)
    construccion = _get_construccion_or_404(construccion_id, proyecto_id, db)
    db.delete(construccion)
    db.commit()
