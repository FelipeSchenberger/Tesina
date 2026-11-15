"""Router de Componentes: CRUD dentro de una construcción."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.componente import Componente
from app.models.construccion import Construccion
from app.models.proyecto import Proyecto
from app.models.usuario import Usuario
from app.routers.deps import get_current_user
from app.schemas.componente import ComponenteCreate, ComponenteResponse, ComponenteUpdate

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}/construcciones/{construccion_id}/componentes",
    tags=["Componentes"],
)


# ── Helpers ────────────────────────────────────────────────────────
def _validate_ownership(
    proyecto_id: int, construccion_id: int, user: Usuario, db: Session
) -> Construccion:
    """Valida que el proyecto y la construcción pertenezcan al usuario."""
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


def _get_componente_or_404(
    componente_id: int, construccion_id: int, db: Session
) -> Componente:
    """Busca un componente dentro de la construcción."""
    componente = (
        db.query(Componente)
        .filter(
            Componente.id == componente_id,
            Componente.construccion_id == construccion_id,
        )
        .first()
    )
    if not componente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Componente no encontrado",
        )
    return componente


# ── Endpoints ──────────────────────────────────────────────────────
@router.post(
    "",
    response_model=ComponenteResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear componente",
)
def create_componente(
    proyecto_id: int,
    construccion_id: int,
    data: ComponenteCreate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Agrega un componente a la construcción (pared, piso, abertura…)."""
    _validate_ownership(proyecto_id, construccion_id, user, db)

    componente = Componente(
        construccion_id=construccion_id,
        item_id=data.item_id,
        tipo=data.tipo,
        ancho=data.ancho,
        largo=data.largo,
        alto=data.alto,
        posicion_canvas=data.posicion_canvas,
    )
    db.add(componente)
    db.commit()
    db.refresh(componente)
    return componente


@router.get(
    "",
    response_model=list[ComponenteResponse],
    summary="Listar componentes",
)
def list_componentes(
    proyecto_id: int,
    construccion_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Retorna los componentes de la construcción."""
    _validate_ownership(proyecto_id, construccion_id, user, db)
    return (
        db.query(Componente)
        .filter(Componente.construccion_id == construccion_id)
        .all()
    )


@router.put(
    "/{componente_id}",
    response_model=ComponenteResponse,
    summary="Editar componente",
)
def update_componente(
    proyecto_id: int,
    construccion_id: int,
    componente_id: int,
    data: ComponenteUpdate,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Actualiza un componente existente."""
    _validate_ownership(proyecto_id, construccion_id, user, db)
    componente = _get_componente_or_404(componente_id, construccion_id, db)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(componente, field, value)

    db.commit()
    db.refresh(componente)
    return componente


@router.delete(
    "/{componente_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar componente",
)
def delete_componente(
    proyecto_id: int,
    construccion_id: int,
    componente_id: int,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    """Elimina un componente y sus materiales asociados en cascada."""
    _validate_ownership(proyecto_id, construccion_id, user, db)
    componente = _get_componente_or_404(componente_id, construccion_id, db)
    db.delete(componente)
    db.commit()
