"""Smoke test del contrato API sin depender de un servicio PostgreSQL local.

Ejecutar desde ``backend/`` con ``.venv/bin/python scripts/test_api_flow.py``.
Invoca las mismas funciones de ruta y valida los schemas Pydantic; la tabla se
crea en un archivo SQLite temporal.
"""

import os
import sys
import tempfile
from pathlib import Path

db_fd, db_path = tempfile.mkstemp(prefix="tesina-api-flow-", suffix=".db")
os.close(db_fd)
os.environ["DATABASE_URL"] = f"sqlite:///{db_path}"
os.environ["SECRET_KEY"] = "api-flow-smoke-test-secret"
os.environ["DEBUG"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base, SessionLocal, engine  # noqa: E402
import app.models  # noqa: E402,F401
from app.main import app, listar_items_catalogo, listar_rubros_api  # noqa: E402
from app.routers import auth, componentes, construcciones, deps, proyectos  # noqa: E402
from app.schemas.componente import ComponenteCreate, ComponenteResponse, ComponenteUpdate  # noqa: E402
from app.schemas.construccion import ConstruccionCreate, ConstruccionResponse  # noqa: E402
from app.schemas.factor_k import FactorKUpdate  # noqa: E402
from app.schemas.proyecto import ProyectoCreate, ProyectoListResponse, ProyectoResponse  # noqa: E402
from app.schemas.usuario import UsuarioCreate, UsuarioLogin, UsuarioResponse  # noqa: E402


def main() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        paths = app.openapi()["paths"]
        expected_paths = {
            "/api/health",
            "/api/register",
            "/api/login",
            "/api/me",
            "/api/proyectos",
            "/api/proyectos/{proyecto_id}",
            "/api/proyectos/{proyecto_id}/factor-k",
            "/api/proyectos/{proyecto_id}/construcciones",
            "/api/proyectos/{proyecto_id}/construcciones/{construccion_id}/componentes",
            "/api/proyectos/{proyecto_id}/construcciones/{construccion_id}/componentes/{componente_id}",
            "/api/rubros",
            "/api/catalogo/items",
        }
        assert expected_paths <= paths.keys()
        assert listar_rubros_api(db) == []
        assert listar_items_catalogo(db=db) == []

        user = auth.register(
            UsuarioCreate(nombre="Test User", email="api-flow@example.com", password="test-password-123"), db
        )
        UsuarioResponse.model_validate(user)
        token = auth.login(UsuarioLogin(email="api-flow@example.com", password="test-password-123"), db)
        current_user = deps.get_current_user(token=token.access_token, db=db)
        assert auth.me(current_user).id == user.id

        project = proyectos.create_proyecto(ProyectoCreate(nombre="Casa prueba", ubicacion="Entre Ríos"), db, user)
        project_response = ProyectoResponse.model_validate(project)
        assert project_response.factor_k is not None
        assert project_response.factor_k.factor_k_calculado == 1.54132
        assert ProyectoListResponse.model_validate(proyectos.list_proyectos(db, user)[0]).factor_k is not None
        assert proyectos.get_proyecto(project.id, db, user).id == project.id
        assert proyectos.get_factor_k(project.id, db, user).factor_k_calculado == 1.54132
        assert proyectos.update_factor_k(project.id, FactorKUpdate(beneficio_pct=0.12), db, user).beneficio_pct == 0.12

        construction = construcciones.create_construccion(
            project.id, ConstruccionCreate(nombre="Casa principal", tipo="vivienda"), db, user
        )
        ConstruccionResponse.model_validate(construction)
        assert construcciones.list_construcciones(project.id, db, user)[0].id == construction.id

        component = componentes.create_componente(
            project.id,
            construction.id,
            ComponenteCreate(
                tipo="pared",
                largo=3,
                posicion_canvas={"x1": 0, "y1": 0, "x2": 3, "y2": 0},
            ),
            db,
            user,
        )
        assert ComponenteResponse.model_validate(component).posicion_canvas["x2"] == 3
        assert componentes.list_componentes(project.id, construction.id, db, user)[0].id == component.id
        updated = componentes.update_componente(
            project.id, construction.id, component.id, ComponenteUpdate(ancho=0.15), db, user
        )
        assert ComponenteResponse.model_validate(updated).ancho == 0.15
        componentes.delete_componente(project.id, construction.id, component.id, db, user)
        assert componentes.list_componentes(project.id, construction.id, db, user) == []
        print("API flow OK: auth, projects + Factor K, constructions, components, catalog schemas")
    finally:
        db.close()
        engine.dispose()
        Path(db_path).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
