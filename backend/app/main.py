"""Punto de entrada de la aplicación FastAPI."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.config import get_settings
from app.database import Base, engine, get_db

# Importamos todos los modelos desde el nuevo archivo unificado para que se creen las tablas
import app.models as models

settings = get_settings()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Eventos de vida de la aplicación."""
    logger.info("Creando/verificando tablas en la base de datos...")
    
    # En desarrollo a menudo queremos asegurarnos de que la BD se cree correctamente
    # NOTA: Al modificar los modelos de Integer a UUID, las tablas existentes producirían 
    # un conflicto de esquema. El seed.py se encargará de dropear el esquema si es necesario.
    Base.metadata.create_all(bind=engine)
    
    yield
    
    logger.info("Cerrando la aplicación...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API para calculo de computos metricos y presupuestos de construccion residencial.",
    lifespan=lifespan,
)

# ── CORS ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",   # Vite dev server (React)
        "http://localhost:3000",   # alternativo
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Routers deshabilitados temporalmente ───────────────────────────
# app.include_router(auth.router)
# app.include_router(proyectos.router)
# app.include_router(construcciones.router)
# app.include_router(componentes.router)


# ── Health check ───────────────────────────────────────────────────
@app.get("/api/health", tags=["Sistema"])
def health_check():
    """Verifica que la API esté funcionando."""
    return {"status": "ok", "version": settings.APP_VERSION}

# ── Endpoints temporales / Fase 2 ───────────────────────────────────
@app.get("/rubros", tags=["Dev"])
def listar_rubros(db: Session = Depends(get_db)):
    """Devuelve la lista de rubros cargados, útil para verificar el seed."""
    from app.models import Rubro
    rubros = db.query(Rubro).order_by(Rubro.orden).all()
    
    # Prevenimos el error por objetos circulares armando un diccionario rápido
    resultado = [
        {
            "id": str(r.id),
            "codigo": r.codigo,
            "nombre": r.nombre,
            "orden": r.orden,
            "porcentaje_referencia": r.porcentaje_referencia
        }
        for r in rubros
    ]
    return {"total": len(resultado), "rubros": resultado}
