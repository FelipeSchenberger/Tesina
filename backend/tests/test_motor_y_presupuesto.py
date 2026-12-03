"""Tests unitarios y de integración para el motor de cálculo, estructura automática y presupuesto."""

from datetime import date
import os
import sys
import unittest
import uuid

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Configuración mínima para importar app sin requerir PostgreSQL real en tests unitarios
os.environ.setdefault("DATABASE_URL", "postgresql://test:test@localhost:5432/test")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-tests")

from fastapi.testclient import TestClient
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
    ComponenteMaterial,
    InsumoItem,
    ItemPresupuesto,
    ManoDeObra,
    Rubro,
    Usuario,
)
from app.routers.deps import get_current_user
from app.services.motor_calculo import (
    OpeningInput,
    WallInput,
    calcular_total_componente,
    inferir_estructura_desde_geometria,
    sincronizar_largo_muro,
)


class MotorCalculoPureTests(unittest.TestCase):
    """Pruebas puras de geometría, descuentos de aberturas e inferencia estructural."""

    def test_sincronizar_largo_muro_y_descuento_aberturas(self):
        pos = {"x1": 0.0, "y1": 0.0, "x2": 3.0, "y2": 4.0}
        self.assertEqual(sincronizar_largo_muro(pos, 1.0), 5.0)

        # Muro 5m x 2.8m = 14.0 m2 menos puerta 0.9x2.1 (1.89) y ventana 1.5x1.2 (1.80) = 10.31 m2
        neto = calcular_total_componente(
            tipo="pared",
            ancho=0.15,
            largo=1.0,
            alto=2.8,
            posicion_canvas=pos,
            aberturas_en_muro=[(0.9, 2.1), (1.5, 1.2)],
            unidad_item="m2",
        )
        self.assertAlmostEqual(neto, 10.31, places=2)

        # No permite valores negativos cuando las aberturas exceden el área bruta
        neto_clamp = calcular_total_componente(
            tipo="pared",
            ancho=0.15,
            largo=1.0,
            alto=2.0,
            aberturas_en_muro=[(3.0, 3.0)],
            unidad_item="m2",
        )
        self.assertEqual(neto_clamp, 0.0)

    def test_superficies_aberturas_y_escaleras_segun_unidad(self):
        # Piso en m2 vs contrapiso en m3
        self.assertEqual(
            calcular_total_componente("piso", 4.0, 3.5, 0.12, unidad_item="m2"), 14.0
        )
        self.assertEqual(
            calcular_total_componente("contrapiso", 4.0, 3.5, 0.12, unidad_item="m3"),
            1.68,
        )
        # Puerta en m2 vs unidad
        self.assertEqual(
            calcular_total_componente("puerta", 0.9, None, 2.1, unidad_item="m2"), 1.89
        )
        self.assertEqual(
            calcular_total_componente("puerta", 0.9, None, 2.1, unidad_item="u"), 1.0
        )
        # Escalera en m3 y m2
        self.assertEqual(
            calcular_total_componente("escalera", 1.0, 3.0, 0.2, unidad_item="m3"), 0.6
        )
        self.assertEqual(
            calcular_total_componente("escalera", 1.0, 3.0, None, unidad_item="m2"), 3.0
        )

    def test_inferencia_grafo_planar_habitacion_con_columnas_intermedias_y_dintel(self):
        # Habitación rectangular de 6.0m x 3.0m (muros largos de 6m requieren 1 columna intermedia cada uno)
        walls = [
            WallInput("w1", 0.0, 0.0, 6.0, 0.0, 6.0, 2.8, 0.15),
            WallInput("w2", 6.0, 0.0, 6.0, 3.0, 3.0, 2.8, 0.15),
            WallInput("w3", 6.0, 3.0, 0.0, 3.0, 6.0, 2.8, 0.15),
            WallInput("w4", 0.0, 3.0, 0.05, 0.02, 3.0, 2.8, 0.15),  # dentro de tolerancia 0.15m en esquina
        ]
        openings = [
            OpeningInput("op1", "puerta", "w1", 3.0, 0.9, 2.1),
        ]

        estructura = inferir_estructura_desde_geometria(walls, openings)
        columnas = [c for c in estructura.componentes if c.tipo == "columna"]
        vigas_enc = [c for c in estructura.componentes if c.tipo == "viga" and c.subtipo == "encadenado"]
        dinteles = [c for c in estructura.componentes if c.tipo == "viga" and c.subtipo == "dintel"]
        cimientos = [c for c in estructura.componentes if c.tipo == "cimiento"]

        # 4 esquinas fusionadas + 2 columnas intermedias (en los dos muros de 6.0m > 3.0m) = 6 columnas
        self.assertEqual(len(columnas), 6)
        self.assertEqual(len(vigas_enc), 4)
        self.assertEqual(len(dinteles), 1)
        self.assertEqual(len(cimientos), 4)

        # Dintel = 0.90 + 0.40 = 1.30 m centrado en offset=3.0 sobre w1 -> x1=2.35, x2=3.65
        dintel = dinteles[0]
        self.assertAlmostEqual(dintel.cantidad, 1.30, places=2)
        self.assertAlmostEqual(dintel.dimensiones["posicion_canvas"]["x1"], 2.35, places=2)
        self.assertAlmostEqual(dintel.dimensiones["posicion_canvas"]["x2"], 3.65, places=2)

        # Dos tramos de 6.0m superan los 5.0m de advertencia
        self.assertEqual(len(estructura.tramos_largos), 2)

        # Cada columna expone posicion_canvas {x, y}
        for col in columnas:
            self.assertIn("x", col.dimensiones["posicion_canvas"])
            self.assertIn("y", col.dimensiones["posicion_canvas"])

    def test_inferencia_encuentro_en_t(self):
        # Muro horizontal de 0..4 y muro divisorio vertical que llega al medio (2,0)-(2,3)
        walls = [
            WallInput("w_base", 0.0, 0.0, 4.0, 0.0, 4.0, 2.8, 0.15),
            WallInput("w_div", 2.0, 0.0, 2.0, 3.0, 3.0, 2.8, 0.15),
        ]
        estructura = inferir_estructura_desde_geometria(walls, [])
        columnas = [c for c in estructura.componentes if c.tipo == "columna"]
        # Vértices esperados: (0,0), (2,0) [encuentro T], (4,0), (2,3) -> 4 columnas, sin intermedias (tramos <= 3m)
        self.assertEqual(len(columnas), 4)


class ApiPresupuestoIntegrationTests(unittest.TestCase):
    """Pruebas de integración end-to-end contra los routers FastAPI con SQLite en memoria."""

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

        # Usuario autenticado de prueba
        self.user = Usuario(
            nombre="Tester",
            email="tester@example.com",
            password_hash="fake-hash",
        )
        self.db.add(self.user)

        # Catálogo mínimo (Rubros + Ítems + InsumoItem)
        self.rubro_est = Rubro(codigo="3", nombre="Estructuras H°A°", orden=3)
        self.rubro_mamp = Rubro(codigo="4", nombre="Mamposterías", orden=4)
        self.db.add_all([self.rubro_est, self.rubro_mamp])
        self.db.flush()

        self.item_columna = ItemPresupuesto(
            rubro_id=self.rubro_est.id,
            codigo="3.08",
            descripcion="Columna de H°A°",
            unidad="m3",
            costo_unitario_referencia=800000.0,
            fecha_precio=date(2026, 1, 1),
        )
        self.item_encadenado = ItemPresupuesto(
            rubro_id=self.rubro_est.id,
            codigo="3.16",
            descripcion="Encadenado de H°A°",
            unidad="m3",
            costo_unitario_referencia=750000.0,
            fecha_precio=date(2026, 1, 1),
        )
        self.item_cimiento = ItemPresupuesto(
            rubro_id=self.rubro_est.id,
            codigo="3.01",
            descripcion="Zapata corrida",
            unidad="m3",
            costo_unitario_referencia=200000.0,
            fecha_precio=date(2026, 1, 1),
        )
        self.item_dintel = ItemPresupuesto(
            rubro_id=self.rubro_mamp.id,
            codigo="4.08",
            descripcion="Dintel armado",
            unidad="m",
            costo_unitario_referencia=8000.0,
            fecha_precio=date(2026, 1, 1),
        )
        self.item_muro = ItemPresupuesto(
            rubro_id=self.rubro_mamp.id,
            codigo="4.02",
            descripcion="Muro ladrillo cerámico 18cm",
            unidad="m2",
            costo_unitario_referencia=None,
            fecha_precio=date(2026, 2, 1),
        )
        self.db.add_all(
            [
                self.item_columna,
                self.item_encadenado,
                self.item_cimiento,
                self.item_dintel,
                self.item_muro,
            ]
        )
        self.db.flush()

        # Despiece de insumos para item_muro: 15 ladrillos * $400 + 1.5 hs MO * $6000 = $15,000 / m2
        self.insumo_lad = InsumoItem(
            item_id=self.item_muro.id,
            tipo="material",
            descripcion="Ladrillo hueco 18",
            unidad="u",
            rendimiento=15.0,
            precio_unitario=400.0,
        )
        self.insumo_mo = InsumoItem(
            item_id=self.item_muro.id,
            tipo="mano_de_obra",
            descripcion="Oficial albañil",
            unidad="hs",
            rendimiento=1.5,
            precio_unitario=6000.0,
        )
        self.db.add_all([self.insumo_lad, self.insumo_mo])
        self.db.add(
            ManoDeObra(
                categoria="Oficial",
                precio_hora=7436.55,
                fecha_actualizacion=date(2026, 3, 1),
            )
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

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(bind=self.engine)

    def test_flujo_completo_recalculo_presupuesto_factor_k_y_cierre(self):
        # 1. Crear proyecto y construcción
        r_proj = self.client.post("/api/proyectos", json={"nombre": "Casa Test"})
        self.assertEqual(r_proj.status_code, 201, r_proj.text)
        proyecto_id = r_proj.json()["id"]

        r_cons = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones",
            json={"nombre": "Planta Baja", "tipo": "vivienda"},
        )
        self.assertEqual(r_cons.status_code, 201, r_cons.text)
        cons_id = r_cons.json()["id"]

        # 2. Crear muro de 6m x 2.8m con item de despiece + puerta de 0.9x2.1 sin item + piso sin item
        r_wall = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "pared",
                "item_id": str(self.item_muro.id),
                "ancho": 0.15,
                "largo": 6.0,
                "alto": 2.8,
                "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 6.0, "y2": 0.0},
            },
        )
        self.assertEqual(r_wall.status_code, 201, r_wall.text)
        wall_id = r_wall.json()["id"]
        self.assertAlmostEqual(r_wall.json()["total_calculado"], 16.8, places=2)

        r_door = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "puerta",
                "ancho": 0.9,
                "alto": 2.1,
                "posicion_canvas": {"muro_id": wall_id, "offset": 3.0},
            },
        )
        self.assertEqual(r_door.status_code, 201, r_door.text)

        # Al crear la puerta, el muro debe haber descontado 1.89 m2 -> 14.91 m2
        r_list = self.client.get(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes"
        )
        wall_updated = next(c for c in r_list.json() if c["id"] == wall_id)
        self.assertAlmostEqual(wall_updated["total_calculado"], 14.91, places=2)

        # 3. Editar Factor K directamente con contingencias = 0% para disparar advertencia de imprevistos
        r_fk = self.client.put(
            f"/api/proyectos/{proyecto_id}/factor-k",
            json={
                "cioc_porcentaje": 2.0,
                "ciop_porcentaje": 8.0,
                "contingencias_porcentaje": 0.0,
                "financiamiento_porcentaje": 0.0,
                "utilidad_porcentaje": 10.0,
                "impuestos_porcentaje": 0.0,
            },
        )
        self.assertEqual(r_fk.status_code, 200, r_fk.text)
        # (1 + 0.10) * (1 + 0) * (1 + 0.10) * (1 + 0) = 1.21
        self.assertAlmostEqual(r_fk.json()["factor_k_calculado"], 1.21, places=5)

        # 4. Recalcular estructura dos veces y verificar idempotencia
        r_rec1 = self.client.post(
            f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular"
        )
        self.assertEqual(r_rec1.status_code, 200, r_rec1.text)
        data1 = r_rec1.json()
        # 1 muro de 6m -> 3 columnas (0m, 3m, 6m), 1 viga encadenado, 1 dintel, 1 cimiento = 6 autos
        self.assertEqual(data1["resumen"]["total_columnas"], 3)
        self.assertEqual(data1["resumen"]["total_vigas"], 1)
        self.assertEqual(data1["resumen"]["total_dinteles"], 1)
        self.assertEqual(data1["resumen"]["total_cimientos"], 1)

        r_rec2 = self.client.post(
            f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular?construccion_id={cons_id}"
        )
        self.assertEqual(r_rec2.status_code, 200)
        self.assertEqual(len(r_rec2.json()["componentes_automaticos"]), 6)

        # Verificar advertencias generadas (vano_largo por 6m, sin_item por puerta, imprevistos por 0%)
        r_adv = self.client.get(f"/api/proyectos/{proyecto_id}/advertencias")
        self.assertEqual(r_adv.status_code, 200)
        tipos_adv = {a["tipo"] for a in r_adv.json()}
        self.assertIn("vano_largo", tipos_adv)
        self.assertIn("sin_item", tipos_adv)
        self.assertIn("imprevistos", tipos_adv)

        # 5. Consultar presupuesto y verificar origen_precio + Factor K + ComponenteMaterial
        r_pres = self.client.get(f"/api/proyectos/{proyecto_id}/presupuesto")
        self.assertEqual(r_pres.status_code, 200, r_pres.text)
        pres = r_pres.json()
        self.assertAlmostEqual(pres["factor_k_aplicado"], 1.21, places=5)
        self.assertEqual(pres["fecha_precios"], "2026-03-01")
        self.assertAlmostEqual(
            pres["costo_total_final"],
            round(pres["costo_directo_total"] * 1.21, 2),
            places=2,
        )

        # Verificar que el muro usó "despiece_insumos" ($15,000/m2 * 14.91 = $223,650)
        all_lines = [it for rub in pres["rubros"] for it in rub["items"]]
        muro_line = next(it for it in all_lines if it["componente_id"] == wall_id)
        self.assertEqual(muro_line["origen_precio"], "despiece_insumos")
        self.assertAlmostEqual(muro_line["costo_unitario_directo"], 15000.0, places=2)
        self.assertAlmostEqual(muro_line["costo_directo"], 223650.0, places=2)

        # Verificar que los automáticos usaron "precio_base_item"
        auto_lines = [it for it in all_lines if it["es_automatico"]]
        self.assertEqual(len(auto_lines), 6)
        self.assertTrue(all(it["origen_precio"] == "precio_base_item" for it in auto_lines))

        # Verificar que ComponenteMaterial se pobló en BD
        mats = self.db.query(ComponenteMaterial).all()
        self.assertEqual(len(mats), 2)
        self.assertTrue(all(m.precio_snapshot is None for m in mats))

        # 6. Cerrar proyecto y comprobar congelamiento de precio_snapshot
        r_close = self.client.put(f"/api/proyectos/{proyecto_id}/cerrar")
        self.assertEqual(r_close.status_code, 200, r_close.text)
        self.assertEqual(r_close.json()["estado"], "cerrado")
        self.assertEqual(r_close.json()["materiales_congelados"], 2)

        # Modificar el precio del insumo en catálogo: el presupuesto cerrado debe mantener el precio congelado
        self.insumo_lad.precio_unitario = 9999.0
        self.db.commit()

        r_pres_closed = self.client.get(f"/api/proyectos/{proyecto_id}/presupuesto")
        self.assertEqual(r_pres_closed.status_code, 200)
        all_lines_closed = [
            it for rub in r_pres_closed.json()["rubros"] for it in rub["items"]
        ]
        muro_closed = next(
            it for it in all_lines_closed if it["componente_id"] == wall_id
        )
        self.assertAlmostEqual(muro_closed["costo_unitario_directo"], 15000.0, places=2)
        self.assertTrue(all(i["precio_congelado"] for i in muro_closed["insumos_despiece"]))

        # Intentar modificar componente o recalcular en proyecto cerrado -> 400
        r_blocked = self.client.post(
            f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular"
        )
        self.assertEqual(r_blocked.status_code, 400)

        # GET componentes-automaticos devuelve los registros persistidos con posicion_canvas
        r_autos = self.client.get(
            f"/api/proyectos/{proyecto_id}/componentes-automaticos"
        )
        self.assertEqual(r_autos.status_code, 200)
        self.assertEqual(len(r_autos.json()), 6)
        self.assertTrue(
            all(a["posicion_canvas"] is not None for a in r_autos.json())
        )

    def test_actualizar_y_borrar_abertura_recalcula_muro_y_factor_k_legacy(self):
        r_proj = self.client.post("/api/proyectos", json={"nombre": "Proyecto Aberturas"})
        proyecto_id = r_proj.json()["id"]
        r_cons = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones",
            json={"nombre": "PB", "tipo": "vivienda"},
        )
        cons_id = r_cons.json()["id"]

        r_wall = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "pared",
                "ancho": 0.15,
                "largo": 4.0,
                "alto": 2.5,
                "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 4.0, "y2": 0.0},
            },
        )
        wall_id = r_wall.json()["id"]
        self.assertAlmostEqual(r_wall.json()["total_calculado"], 10.0, places=2)

        r_win = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "ventana",
                "ancho": 1.5,
                "alto": 1.0,
                "posicion_canvas": {"muro_id": wall_id, "offset": 2.0},
            },
        )
        win_id = r_win.json()["id"]

        # Editar ventana a 2.0 x 1.0 -> muro queda en 10.0 - 2.0 = 8.0
        self.client.put(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes/{win_id}",
            json={"ancho": 2.0},
        )
        r_list = self.client.get(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes"
        )
        wall = next(c for c in r_list.json() if c["id"] == wall_id)
        self.assertAlmostEqual(wall["total_calculado"], 8.0, places=2)

        # Borrar ventana -> muro vuelve a 10.0
        r_del = self.client.delete(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes/{win_id}"
        )
        self.assertEqual(r_del.status_code, 204)
        r_list2 = self.client.get(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes"
        )
        wall2 = next(c for c in r_list2.json() if c["id"] == wall_id)
        self.assertAlmostEqual(wall2["total_calculado"], 10.0, places=2)

        # Factor K legacy en decimales: (1 + 0.10) * (1 + 0.05) * (1 + 0.10) * (1 + 0.0) = 1.2705
        r_fk = self.client.put(
            f"/api/proyectos/{proyecto_id}/factor-k",
            json={
                "gastos_generales_pct": 0.10,
                "gastos_financieros_pct": 0.05,
                "beneficio_pct": 0.10,
                "gastos_impositivos_pct": 0.0,
            },
        )
        self.assertEqual(r_fk.status_code, 200)
        self.assertAlmostEqual(r_fk.json()["factor_k_calculado"], 1.2705, places=5)

    def test_validacion_ownership_otro_usuario_recibe_404(self):
        r_proj = self.client.post("/api/proyectos", json={"nombre": "Privado"})
        proyecto_id = r_proj.json()["id"]

        otro = Usuario(
            nombre="Otro",
            email="otro@example.com",
            password_hash="fake-hash",
        )
        self.db.add(otro)
        self.db.commit()
        app.dependency_overrides[get_current_user] = lambda: otro

        self.assertEqual(
            self.client.post(f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular").status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/proyectos/{proyecto_id}/advertencias").status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/proyectos/{proyecto_id}/presupuesto").status_code,
            404,
        )
        self.assertEqual(
            self.client.put(f"/api/proyectos/{proyecto_id}/cerrar").status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
