"""Tests de exportación Excel (4 hojas), PDF (A4) y vista pública compartida (/share/:token)."""

from datetime import date
from io import BytesIO
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://test:test@localhost:5432/test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-export-tests")

from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlalchemy import create_engine
from sqlalchemy.dialects.postgresql import UUID as pgUUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool


@compiles(pgUUID, "sqlite")
def _compile_pg_uuid_sqlite(element, compiler, **kw):  # pragma: no cover
    return "CHAR(36)"


from app.database import Base, get_db
from app.main import app
from app.models import (
    Exportacion,
    InsumoItem,
    ItemPresupuesto,
    ProductoCorralon,
    Rubro,
    Usuario,
)
from app.routers.deps import get_current_user


class ExportacionYShareTests(unittest.TestCase):
    """Valida generación real de Excel (.xlsx), PDF (%PDF-) y flujo público /shared/{token}."""

    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=self.engine)
        self.SessionTesting = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )
        self.db = self.SessionTesting()

        self.user = Usuario(
            nombre="Arquitecta Test",
            email="arq@example.com",
            password_hash="secret-hash-must-not-leak",
        )
        self.db.add(self.user)

        rubro_est = Rubro(codigo="3", nombre="Estructuras H°A°", orden=3)
        rubro_mamp = Rubro(codigo="4", nombre="Mamposterías", orden=4)
        rubro_capa = Rubro(codigo="5", nombre="Capas Aisladoras", orden=5)
        self.db.add_all([rubro_est, rubro_mamp, rubro_capa])
        self.db.flush()

        prod_lad = ProductoCorralon(
            codigo="LAD-HUECO-12",
            nombre="Ladrillo hueco 12x18x33",
            categoria="material",
            unidad_calculo="u",
            presentacion_comercial="Unidad",
            cantidad_por_presentacion=1.0,
            precio_presentacion=850.0,
            proveedor="Corralón Norte",
            fecha_actualizacion=date(2026, 2, 1),
        )
        prod_cem = ProductoCorralon(
            codigo="CEM-PORT-25",
            nombre="Cemento Portland",
            categoria="material",
            unidad_calculo="kg",
            presentacion_comercial="Bolsa 25 kg",
            cantidad_por_presentacion=25.0,
            precio_presentacion=8000.0,
            proveedor="Corralón Norte",
            fecha_actualizacion=date(2026, 2, 1),
        )
        prod_mo = ProductoCorralon(
            codigo="MO-OFICIAL",
            nombre="Oficial albañil",
            categoria="mano_de_obra",
            unidad_calculo="h",
            presentacion_comercial="Hora",
            cantidad_por_presentacion=1.0,
            precio_presentacion=7400.0,
            proveedor="UOCRA",
            fecha_actualizacion=date(2026, 2, 1),
        )
        self.db.add_all([prod_lad, prod_cem, prod_mo])
        self.db.flush()

        self.item_muro = ItemPresupuesto(
            rubro_id=rubro_mamp.id,
            codigo="4.05",
            descripcion="Ladrillos cerámicos huecos; e=12cm",
            unidad="m2",
            costo_unitario_referencia=38000.0,
            fecha_precio=date(2026, 2, 1),
        )
        item_col = ItemPresupuesto(
            rubro_id=rubro_est.id,
            codigo="3.08",
            descripcion="Columna de H°A°",
            unidad="m3",
            costo_unitario_referencia=810000.0,
            fecha_precio=date(2026, 1, 1),
        )
        item_viga = ItemPresupuesto(
            rubro_id=rubro_est.id,
            codigo="3.16",
            descripcion="Encadenado de H°A°",
            unidad="m3",
            costo_unitario_referencia=790000.0,
            fecha_precio=date(2026, 1, 1),
        )
        item_cim = ItemPresupuesto(
            rubro_id=rubro_est.id,
            codigo="3.01",
            descripcion="Zapata corrida",
            unidad="m3",
            costo_unitario_referencia=195000.0,
            fecha_precio=date(2026, 1, 1),
        )
        item_dintel = ItemPresupuesto(
            rubro_id=rubro_mamp.id,
            codigo="4.08",
            descripcion="Dintel armado",
            unidad="m",
            costo_unitario_referencia=8200.0,
            fecha_precio=date(2026, 1, 1),
        )
        item_capa = ItemPresupuesto(
            rubro_id=rubro_capa.id,
            codigo="5.01",
            descripcion="Horizontal en muros",
            unidad="m2",
            costo_unitario_referencia=19600.0,
            fecha_precio=date(2026, 1, 1),
        )
        self.db.add_all(
            [self.item_muro, item_col, item_viga, item_cim, item_dintel, item_capa]
        )
        self.db.flush()

        self.db.add_all(
            [
                InsumoItem(
                    item_id=self.item_muro.id,
                    producto_id=prod_lad.id,
                    tipo="material",
                    descripcion=prod_lad.nombre,
                    unidad="u",
                    rendimiento=15.61,
                    precio_unitario=prod_lad.precio_unitario_calculo,
                ),
                InsumoItem(
                    item_id=self.item_muro.id,
                    producto_id=prod_cem.id,
                    tipo="material",
                    descripcion=prod_cem.nombre,
                    unidad="kg",
                    rendimiento=2.5,
                    precio_unitario=prod_cem.precio_unitario_calculo,
                ),
                InsumoItem(
                    item_id=self.item_muro.id,
                    producto_id=prod_mo.id,
                    tipo="mano_de_obra",
                    descripcion=prod_mo.nombre,
                    unidad="h",
                    rendimiento=0.75,
                    precio_unitario=prod_mo.precio_unitario_calculo,
                ),
            ]
        )
        self.db.commit()

        def _override_get_db():
            try:
                yield self.db
            finally:
                pass

        app.dependency_overrides[get_db] = _override_get_db
        app.dependency_overrides[get_current_user] = lambda: self.user
        self.client = TestClient(app)

        # Crear proyecto base con 1 construcción, muro portante y ventana ancha (> 5m para probar XML escape en PDF)
        r_proj = self.client.post(
            "/api/proyectos",
            json={"nombre": "Vivienda López & Hijos", "ubicacion": "Santa Fe Capital"},
        )
        self.assertEqual(r_proj.status_code, 201, r_proj.text)
        self.proyecto_id = r_proj.json()["id"]
        self.share_token = r_proj.json()["share_token"]
        self.assertTrue(bool(self.share_token))

        r_cons = self.client.post(
            f"/api/proyectos/{self.proyecto_id}/construcciones",
            json={"nombre": "Planta Baja", "tipo": "vivienda"},
        )
        self.cons_id = r_cons.json()["id"]

        r_wall = self.client.post(
            f"/api/proyectos/{self.proyecto_id}/construcciones/{self.cons_id}/componentes",
            json={
                "tipo": "pared",
                "item_id": str(self.item_muro.id),
                "ancho": 0.15,
                "largo": 6.0,
                "alto": 2.8,
                "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 6.0, "y2": 0.0},
            },
        )
        wall_id = r_wall.json()["id"]

        # Abertura > 5m para asegurar generación de advertencia con '>' y '<'
        self.client.post(
            f"/api/proyectos/{self.proyecto_id}/construcciones/{self.cons_id}/componentes",
            json={
                "tipo": "ventana",
                "ancho": 5.2,
                "alto": 1.2,
                "posicion_canvas": {"muro_id": wall_id, "offset": 3.0},
            },
        )
        self.client.post(
            f"/api/proyectos/{self.proyecto_id}/componentes-automaticos/recalcular"
        )

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)

    def test_exportar_excel_genera_workbook_4_hojas_y_totales_exactos(self):
        presupuesto = self.client.get(
            f"/api/proyectos/{self.proyecto_id}/presupuesto"
        ).json()

        r_xlsx = self.client.get(f"/api/proyectos/{self.proyecto_id}/exportar/excel")
        self.assertEqual(r_xlsx.status_code, 200)
        self.assertIn(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            r_xlsx.headers["content-type"],
        )
        self.assertIn(".xlsx", r_xlsx.headers["content-disposition"])

        wb = load_workbook(BytesIO(r_xlsx.content))
        self.assertEqual(
            wb.sheetnames,
            [
                "Resumen y Presupuesto",
                "Cómputo Detallado",
                "Materiales (Corralón)",
                "Advertencias y Supuestos",
            ],
        )

        # Buscar Costo Directo Total y PRESUPUESTO FINAL en la hoja 1 y verificar coincidencia exacta
        ws_resumen = wb["Resumen y Presupuesto"]
        valores_por_etiqueta = {}
        for row in ws_resumen.iter_rows(values_only=True):
            if row and isinstance(row[0], str):
                valores_por_etiqueta[row[0]] = row

        self.assertIn("Costo Directo Total", valores_por_etiqueta)
        self.assertIn("PRESUPUESTO FINAL (CON K)", valores_por_etiqueta)
        self.assertAlmostEqual(
            float(valores_por_etiqueta["Costo Directo Total"][2]),
            presupuesto["costo_directo_total"],
            places=2,
        )
        self.assertAlmostEqual(
            float(valores_por_etiqueta["PRESUPUESTO FINAL (CON K)"][2]),
            presupuesto["costo_total_final"],
            places=2,
        )

        # Alias POST también funciona y registra Exportacion en BD
        r_post = self.client.post(f"/api/proyectos/{self.proyecto_id}/exportar/excel")
        self.assertEqual(r_post.status_code, 200)
        exports = self.db.query(Exportacion).filter(Exportacion.tipo == "excel").all()
        self.assertEqual(len(exports), 2)

    def test_exportar_pdf_devuelve_pdf_valido(self):
        r_pdf = self.client.get(f"/api/proyectos/{self.proyecto_id}/exportar/pdf")
        self.assertEqual(r_pdf.status_code, 200, r_pdf.text)
        self.assertIn("application/pdf", r_pdf.headers["content-type"])
        self.assertIn(".pdf", r_pdf.headers["content-disposition"])
        self.assertTrue(r_pdf.content.startswith(b"%PDF-"))
        self.assertGreater(len(r_pdf.content), 1500)

        exports = self.db.query(Exportacion).filter(Exportacion.tipo == "pdf").all()
        self.assertEqual(len(exports), 1)

    def test_vista_publica_shared_sin_jwt_y_regenerar_token(self):
        # Remover override de auth para simular cliente público no autenticado
        app.dependency_overrides.pop(get_current_user, None)

        r_shared = self.client.get(f"/api/proyectos/shared/{self.share_token}")
        self.assertEqual(r_shared.status_code, 200, r_shared.text)
        payload = r_shared.json()
        self.assertEqual(payload["nombre"], "Vivienda López & Hijos")
        self.assertEqual(payload["ubicacion"], "Santa Fe Capital")
        self.assertIn("presupuesto", payload)
        self.assertIn("computo", payload)
        self.assertIn("lista_materiales", payload)
        self.assertIn("advertencias", payload)
        self.assertGreater(payload["presupuesto"]["costo_total_final"], 0)
        self.assertGreater(len(payload["computo"]), 0)

        # No expone datos sensibles del usuario
        self.assertNotIn("usuario_id", payload)
        self.assertNotIn("email", payload)
        self.assertNotIn("password_hash", payload)

        # Token inválido -> 404
        r_404 = self.client.get("/api/proyectos/shared/token-que-no-existe")
        self.assertEqual(r_404.status_code, 404)

        # Regenerar token autenticado invalida el anterior
        app.dependency_overrides[get_current_user] = lambda: self.user
        r_regen = self.client.post(
            f"/api/proyectos/{self.proyecto_id}/share-token?regenerar=true"
        )
        self.assertEqual(r_regen.status_code, 200, r_regen.text)
        nuevo_token = r_regen.json()["share_token"]
        self.assertNotEqual(nuevo_token, self.share_token)

        app.dependency_overrides.pop(get_current_user, None)
        self.assertEqual(
            self.client.get(f"/api/proyectos/shared/{self.share_token}").status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/proyectos/shared/{nuevo_token}").status_code,
            200,
        )

    def test_ownership_en_exportacion_y_share_token(self):
        otro = Usuario(nombre="Ajeno", email="ajeno@example.com", password_hash="x")
        self.db.add(otro)
        self.db.commit()
        app.dependency_overrides[get_current_user] = lambda: otro

        self.assertEqual(
            self.client.get(f"/api/proyectos/{self.proyecto_id}/exportar/excel").status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/proyectos/{self.proyecto_id}/exportar/pdf").status_code,
            404,
        )
        self.assertEqual(
            self.client.post(f"/api/proyectos/{self.proyecto_id}/share-token").status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
