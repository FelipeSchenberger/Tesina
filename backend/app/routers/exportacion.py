"""Endpoints de exportación a Excel (.xlsx) y PDF (A4)."""

from datetime import date
import re
import unicodedata
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import (
    Componente,
    Construccion,
    Exportacion,
    Proyecto,
    Usuario,
)
from app.routers.deps import get_current_user
from app.services.export_excel import generar_excel_presupuesto
from app.services.export_pdf import generar_pdf_presupuesto
from app.services.presupuesto import (
    calcular_lista_materiales_proyecto,
    calcular_presupuesto_proyecto,
)

router = APIRouter(
    prefix="/api/proyectos/{proyecto_id}/exportar",
    tags=["Exportación"],
)

EXCEL_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
PDF_MEDIA_TYPE = "application/pdf"


def _slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", normalized).strip("_").lower()
    return cleaned[:48] or "proyecto"


def _get_proyecto_completo(
    proyecto_id: uuid.UUID, user: Usuario, db: Session
) -> Proyecto:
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
        .filter(Proyecto.id == proyecto_id, Proyecto.usuario_id == user.id)
        .first()
    )
    if proyecto is None:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return proyecto


def _exportar_excel_impl(
    proyecto_id: uuid.UUID, db: Session, user: Usuario
) -> Response:
    proyecto = _get_proyecto_completo(proyecto_id, user, db)
    presupuesto = calcular_presupuesto_proyecto(
        db=db,
        proyecto=proyecto,
        sincronizar_materiales=(proyecto.estado != "cerrado"),
    )
    lista = calcular_lista_materiales_proyecto(db=db, proyecto=proyecto)

    hoy = date.today()
    contenido = generar_excel_presupuesto(
        proyecto=proyecto,
        presupuesto=presupuesto,
        lista_materiales=lista,
        fecha_emision=hoy,
    )

    db.add(
        Exportacion(
            proyecto_id=proyecto.id,
            tipo="excel",
            factor_k_snapshot=presupuesto.factor_k_aplicado,
            precios_snapshot={
                "fecha_precios": presupuesto.fecha_precios.isoformat(),
                "costo_directo_total": presupuesto.costo_directo_total,
                "costo_total_final": presupuesto.costo_total_final,
            },
        )
    )
    db.commit()

    filename = f"presupuesto_{_slugify(proyecto.nombre)}_{hoy.isoformat()}.xlsx"
    return Response(
        content=contenido,
        media_type=EXCEL_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _exportar_pdf_impl(
    proyecto_id: uuid.UUID, db: Session, user: Usuario
) -> Response:
    proyecto = _get_proyecto_completo(proyecto_id, user, db)
    presupuesto = calcular_presupuesto_proyecto(
        db=db,
        proyecto=proyecto,
        sincronizar_materiales=(proyecto.estado != "cerrado"),
    )
    lista = calcular_lista_materiales_proyecto(db=db, proyecto=proyecto)

    hoy = date.today()
    contenido = generar_pdf_presupuesto(
        proyecto=proyecto,
        presupuesto=presupuesto,
        lista_materiales=lista,
        fecha_emision=hoy,
    )

    db.add(
        Exportacion(
            proyecto_id=proyecto.id,
            tipo="pdf",
            factor_k_snapshot=presupuesto.factor_k_aplicado,
            precios_snapshot={
                "fecha_precios": presupuesto.fecha_precios.isoformat(),
                "costo_directo_total": presupuesto.costo_directo_total,
                "costo_total_final": presupuesto.costo_total_final,
            },
        )
    )
    db.commit()

    filename = f"presupuesto_{_slugify(proyecto.nombre)}_{hoy.isoformat()}.pdf"
    return Response(
        content=contenido,
        media_type=PDF_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/excel", summary="Descargar presupuesto completo en Excel (.xlsx de 4 hojas)")
def exportar_excel_get(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return _exportar_excel_impl(proyecto_id, db, user)


@router.post("/excel", summary="Descargar presupuesto completo en Excel (alias POST)")
def exportar_excel_post(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return _exportar_excel_impl(proyecto_id, db, user)


@router.get("/pdf", summary="Descargar presupuesto profesional en PDF (A4)")
def exportar_pdf_get(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return _exportar_pdf_impl(proyecto_id, db, user)


@router.post("/pdf", summary="Descargar presupuesto profesional en PDF (alias POST)")
def exportar_pdf_post(
    proyecto_id: uuid.UUID,
    db: Session = Depends(get_db),
    user: Usuario = Depends(get_current_user),
):
    return _exportar_pdf_impl(proyecto_id, db, user)
