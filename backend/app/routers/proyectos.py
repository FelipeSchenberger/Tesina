"""Router de proyectos: CRUD, Factor K automático y acceso compartido."""

import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Componente, Construccion, Proyecto, Usuario
from app.routers.deps import get_current_user
from app.schemas.calculo import CierreProyectoResponse
from app.schemas.exportacion import (
    SharedComputoItemResponse,
    SharedConstruccionSummary,
    SharedProyectoResponse,
    ShareTokenResponse,
)
from app.schemas.proyecto import (
    ProyectoCreate,
    ProyectoListResponse,
    ProyectoResponse,
    ProyectoUpdate,
)
from app.services.factor_k_calculator import FactorKCalculatorService
from app.services.presupuesto import (
    calcular_lista_materiales_proyecto,
    calcular_presupuesto_proyecto,
    cerrar_proyecto_con_snapshot,
)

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
    response_model=SharedProyectoResponse,
    summary="Ver proyecto completo por link público de solo lectura (sin JWT)",
    tags=["Compartir"],
)
def get_shared_proyecto(token: str, db: Session = Depends(get_db)):
    proyecto = (
        db.query(Proyecto)
        .options(
            selectinload(Proyecto.factor_k),
            selectinload(Proyecto.advertencias),
            selectinload(Proyecto.construcciones)
            .selectinload(Construccion.componentes)
            .selectinload(Componente.item),
            selectinload(Proyecto.construcciones)
            .selectinload(Construccion.componentes)
            .selectinload(Componente.materiales),
            selectinload(Proyecto.construcciones).selectinload(
                Construccion.componentes_automaticos
            ),
        )
        .filter(Proyecto.share_token == token)
        .first()
    )
    if proyecto is None:
        raise HTTPException(
            status_code=404, detail="Proyecto no encontrado o link inválido"
        )

    presupuesto = calcular_presupuesto_proyecto(
        db=db,
        proyecto=proyecto,
        sincronizar_materiales=False,
    )
    lista_materiales = calcular_lista_materiales_proyecto(db=db, proyecto=proyecto)

    computo: list[SharedComputoItemResponse] = []
    for cons in proyecto.construcciones:
        for comp in cons.componentes:
            item = comp.item
            computo.append(
                SharedComputoItemResponse(
                    construccion_nombre=cons.nombre,
                    es_automatico=False,
                    tipo=comp.tipo,
                    subtipo=comp.sistema_constructivo,
                    largo=comp.largo,
                    ancho=comp.ancho,
                    alto=comp.alto,
                    cantidad=round(float(comp.total_calculado or 0.0), 4),
                    unidad=item.unidad if item is not None else "m2",
                    codigo_item=item.codigo if item is not None else None,
                    descripcion_item=item.descripcion if item is not None else f"{comp.tipo.capitalize()} — sin ítem",
                )
            )
        for auto in cons.componentes_automaticos:
            dims = auto.dimensiones or {}
            subtipo = str(dims.get("subtipo") or "inferido")
            alto_val = dims.get("alto_m") if dims.get("alto_m") is not None else dims.get("profundidad_m")
            computo.append(
                SharedComputoItemResponse(
                    construccion_nombre=cons.nombre,
                    es_automatico=True,
                    tipo=auto.tipo,
                    subtipo=subtipo,
                    largo=float(dims["largo_m"]) if dims.get("largo_m") is not None else None,
                    ancho=float(dims["ancho_m"]) if dims.get("ancho_m") is not None else None,
                    alto=float(alto_val) if alto_val is not None else None,
                    cantidad=round(float(auto.cantidad or 0.0), 4),
                    unidad=str(dims.get("unidad") or "u"),
                    codigo_item=str(dims["item_codigo_referencia"]) if dims.get("item_codigo_referencia") else None,
                    descripcion_item=f"Estructura derivada ({auto.tipo}/{subtipo})",
                )
            )

    return SharedProyectoResponse(
        nombre=proyecto.nombre,
        ubicacion=proyecto.ubicacion,
        estado=proyecto.estado,
        modalidad_ejecucion=proyecto.modalidad_ejecucion,
        fecha_precios=presupuesto.fecha_precios,
        updated_at=proyecto.updated_at,
        construcciones=[
            SharedConstruccionSummary(id=c.id, nombre=c.nombre, tipo=c.tipo)
            for c in proyecto.construcciones
        ],
        presupuesto=presupuesto,
        computo=computo,
        lista_materiales=lista_materiales,
        advertencias=presupuesto.advertencias,
    )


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


@router.post(
    "/{proyecto_id}/share-token",
    response_model=ShareTokenResponse,
    summary="Obtener o regenerar el token público de solo lectura del proyecto",
    tags=["Compartir"],
)
def generar_o_obtener_share_token(
    proyecto_id: uuid.UUID,
    regenerar: bool = Query(default=False),
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    proyecto = _get_proyecto_or_404(proyecto_id, user.id, db)
    if regenerar or not proyecto.share_token:
        proyecto.share_token = secrets.token_urlsafe(16)
        db.commit()
        db.refresh(proyecto)
    return ShareTokenResponse(proyecto_id=proyecto.id, share_token=proyecto.share_token)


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
