"""Punto de entrada de la aplicación FastAPI."""

import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import Base, engine, get_db
import app.models as models
from app.routers import (
    auth,
    calculo,
    componentes,
    construcciones,
    corralon,
    exportacion,
    factor_k,
    proyectos,
)
from app.schemas.catalogo import ItemPresupuestoResponse, RubroResponse

settings = get_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _ensure_postgres_incremental_columns() -> None:
    """Agrega columnas nuevas compatibles en bases PostgreSQL existentes sin perder datos."""
    if engine.dialect.name != "postgresql":
        return
    statements = [
        "ALTER TABLE proyecto ADD COLUMN IF NOT EXISTS presupuesto_snapshot JSON",
        "ALTER TABLE insumo_item ADD COLUMN IF NOT EXISTS producto_id UUID REFERENCES producto_corralon(id)",
        "CREATE INDEX IF NOT EXISTS ix_insumo_item_producto_id ON insumo_item (producto_id)",
    ]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Creando/verificando tablas en la base de datos...")
    Base.metadata.create_all(bind=engine)
    _ensure_postgres_incremental_columns()
    yield
    logger.info("Cerrando la aplicación...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API para cómputos métricos y presupuestos de construcción residencial.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)

app.include_router(auth.router)
app.include_router(proyectos.router)
app.include_router(factor_k.router)
app.include_router(construcciones.router)
app.include_router(componentes.router)
app.include_router(calculo.router)
app.include_router(corralon.router)
app.include_router(exportacion.router)


@app.get("/api/health", tags=["Sistema"])
def health_check():
    return {"status": "ok", "version": settings.APP_VERSION}


@app.get("/api/rubros", response_model=list[RubroResponse], tags=["Catálogo"])
def listar_rubros(db: Session = Depends(get_db)):
    """Devuelve rubros con sus ítems para los selectores del frontend."""
    return (
        db.query(models.Rubro)
        .options(selectinload(models.Rubro.items))
        .order_by(models.Rubro.orden)
        .all()
    )


@app.get("/api/catalogo/items", response_model=list[ItemPresupuestoResponse], tags=["Catálogo"])
@app.get("/api/items", response_model=list[ItemPresupuestoResponse], tags=["Catálogo"])
def listar_items(
    rubro_id: uuid.UUID | None = None,
    db: Session = Depends(get_db),
):
    query = db.query(models.ItemPresupuesto)
    if rubro_id is not None:
        query = query.filter(models.ItemPresupuesto.rubro_id == rubro_id)
    return query.order_by(models.ItemPresupuesto.codigo).all()
