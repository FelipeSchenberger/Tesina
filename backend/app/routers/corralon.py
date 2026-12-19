"""Router de catálogo unificado de Productos de Corralón."""

from datetime import date
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import InsumoItem, ProductoCorralon, Usuario
from app.routers.deps import get_current_user
from app.schemas.corralon import ProductoCorralonResponse, ProductoCorralonUpdate

router = APIRouter(prefix="/api/corralon", tags=["Corralón"])


@router.get(
    "/productos",
    response_model=list[ProductoCorralonResponse],
    summary="Listar productos y precios de corralón",
)
def listar_productos_corralon(
    categoria: str | None = Query(default=None),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(ProductoCorralon)
    if categoria:
        query = query.filter(ProductoCorralon.categoria == categoria.strip().lower())
    if q:
        patron = f"%{q.strip()}%"
        query = query.filter(
            ProductoCorralon.nombre.ilike(patron)
            | ProductoCorralon.codigo.ilike(patron)
            | ProductoCorralon.proveedor.ilike(patron)
        )
    return query.order_by(ProductoCorralon.categoria, ProductoCorralon.nombre).all()


@router.put(
    "/productos/{producto_id}",
    response_model=ProductoCorralonResponse,
    summary="Actualizar precio, presentación o proveedor de un producto de corralón",
)
def actualizar_producto_corralon(
    producto_id: uuid.UUID,
    data: ProductoCorralonUpdate,
    db: Session = Depends(get_db),
    _user: Usuario = Depends(get_current_user),
):
    """Actualiza el catálogo de precios de referencia del corralón.

    Nota de alcance (Tesina): el catálogo es compartido a nivel de instancia;
    los proyectos cerrados conservan su presupuesto_snapshot inmutable.
    """
    producto = (
        db.query(ProductoCorralon)
        .filter(ProductoCorralon.id == producto_id)
        .first()
    )
    if producto is None:
        raise HTTPException(status_code=404, detail="Producto de corralón no encontrado")

    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is None and field not in {"proveedor", "fecha_actualizacion"}:
            continue
        setattr(producto, field, value.strip() if isinstance(value, str) else value)

    if "fecha_actualizacion" not in updates and (
        "precio_presentacion" in updates or "cantidad_por_presentacion" in updates
    ):
        producto.fecha_actualizacion = date.today()

    # Mantener sincronizado precio_unitario en los InsumoItem vinculados
    nuevo_precio_unit = producto.precio_unitario_calculo
    db.query(InsumoItem).filter(InsumoItem.producto_id == producto.id).update(
        {InsumoItem.precio_unitario: nuevo_precio_unit},
        synchronize_session="fetch",
    )

    db.commit()
    db.refresh(producto)
    return producto
