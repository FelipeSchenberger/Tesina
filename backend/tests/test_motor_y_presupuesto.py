"""Tests unitarios y de integración para el motor de cálculo, corralón, lista de compras y presupuesto."""

from datetime import date
import math
import os
import sys
import unittest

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
    ProductoCorralon,
    Rubro,
    Usuario,
)
from app.routers.deps import get_current_user
from app.services.motor_calculo import (
    OpeningInput,
    WallInput,
    calcular_ladrillos_por_m2,
    calcular_total_componente,
    inferir_estructura_desde_geometria,
    sincronizar_largo_muro,
)


class MotorCalculoPureTests(unittest.TestCase):
    """Pruebas puras de geometría, fórmula de mampuestos, tabiques e inferencia estructural."""

    def test_calcular_ladrillos_por_m2_formulas_verificables(self):
        # Ladrillo común 15 cm (25x5.5 cm, junta 1.5 cm, 5% merma) y doble hoja 30 cm
        comun_15 = calcular_ladrillos_por_m2(25.0, 5.5, junta_cm=1.5, desperdicio_pct=5.0)
        comun_30 = calcular_ladrillos_por_m2(
            25.0, 5.5, junta_cm=1.5, desperdicio_pct=5.0, doble_hoja=True
        )
        self.assertAlmostEqual(comun_15["teorico_m2"], 53.9084, places=3)
        self.assertAlmostEqual(comun_15["real_m2"], 56.6038, places=3)
        self.assertAlmostEqual(comun_30["real_m2"], comun_15["real_m2"] * 2.0, places=3)

        # Cerámico hueco 12x18x33 (33x18 cm, junta 1.5 cm, 5% merma -> ~15.61 u/m2)
        hueco_12 = calcular_ladrillos_por_m2(33.0, 18.0, junta_cm=1.5, desperdicio_pct=5.0)
        self.assertAlmostEqual(hueco_12["teorico_m2"], 14.8644, places=3)
        self.assertAlmostEqual(hueco_12["real_m2"], 15.6076, places=3)

        # Bloque hormigón 19x19x39 (39x19 cm, junta modular 1.0 cm, 5% merma -> 13.125 ≈ 13.13 u/m2)
        bloque_20 = calcular_ladrillos_por_m2(39.0, 19.0, junta_cm=1.0, desperdicio_pct=5.0)
        self.assertAlmostEqual(bloque_20["teorico_m2"], 12.5, places=3)
        self.assertAlmostEqual(bloque_20["real_m2"], 13.125, places=3)

    def test_sincronizar_largo_muro_y_descuento_aberturas(self):
        pos = {"x1": 0.0, "y1": 0.0, "x2": 3.0, "y2": 4.0}
        self.assertEqual(sincronizar_largo_muro(pos, 1.0), 5.0)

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
        self.assertEqual(
            calcular_total_componente("piso", 4.0, 3.5, 0.12, unidad_item="m2"), 14.0
        )
        self.assertEqual(
            calcular_total_componente("contrapiso", 4.0, 3.5, 0.12, unidad_item="m3"),
            1.68,
        )
        self.assertEqual(
            calcular_total_componente("puerta", 0.9, None, 2.1, unidad_item="m2"), 1.89
        )
        self.assertEqual(
            calcular_total_componente("puerta", 0.9, None, 2.1, unidad_item="u"), 1.0
        )
        self.assertEqual(
            calcular_total_componente("escalera", 1.0, 3.0, 0.2, unidad_item="m3"), 0.6
        )
        self.assertEqual(
            calcular_total_componente("escalera", 1.0, 3.0, None, unidad_item="m2"), 3.0
        )

    def test_inferencia_grafo_planar_habitacion_con_columnas_intermedias_dintel_y_capa_aisladora(self):
        walls = [
            WallInput("w1", 0.0, 0.0, 6.0, 0.0, 6.0, 2.8, 0.15),
            WallInput("w2", 6.0, 0.0, 6.0, 3.0, 3.0, 2.8, 0.15),
            WallInput("w3", 6.0, 3.0, 0.0, 3.0, 6.0, 2.8, 0.15),
            WallInput("w4", 0.0, 3.0, 0.05, 0.02, 3.0, 2.8, 0.15),
        ]
        openings = [
            OpeningInput("op1", "puerta", "w1", 3.0, 0.9, 2.1),
        ]

        estructura = inferir_estructura_desde_geometria(walls, openings)
        columnas = [c for c in estructura.componentes if c.tipo == "columna"]
        vigas_enc = [c for c in estructura.componentes if c.tipo == "viga" and c.subtipo == "encadenado"]
        dinteles = [c for c in estructura.componentes if c.tipo == "viga" and c.subtipo == "dintel"]
        cimientos = [c for c in estructura.componentes if c.tipo == "cimiento"]
        capas = [c for c in estructura.componentes if c.tipo == "capa_aisladora"]

        self.assertEqual(len(columnas), 6)
        self.assertEqual(len(vigas_enc), 4)
        self.assertEqual(len(dinteles), 1)
        self.assertEqual(len(cimientos), 4)
        self.assertEqual(len(capas), 4)
        # Capa aisladora de w1 = 6.0 m * 0.15 m = 0.90 m2
        capa_w1 = next(c for c in capas if c.dimensiones["muro_id"] == "w1")
        self.assertAlmostEqual(capa_w1.cantidad, 0.90, places=3)

        dintel = dinteles[0]
        self.assertAlmostEqual(dintel.cantidad, 1.30, places=2)
        self.assertAlmostEqual(dintel.dimensiones["posicion_canvas"]["x1"], 2.35, places=2)
        self.assertAlmostEqual(dintel.dimensiones["posicion_canvas"]["x2"], 3.65, places=2)

    def test_tabique_liviano_no_genera_estructura_ni_cimiento(self):
        walls = [
            WallInput("t1", 0.0, 0.0, 4.0, 0.0, 4.0, 2.8, 0.10, sistema_constructivo="durlock", tipo="tabique"),
            WallInput("t2", 0.0, 2.0, 3.0, 2.0, 3.0, 2.8, 0.08, sistema_constructivo="mamposteria", tipo="pared"),
            WallInput("t3", 0.0, 4.0, 3.0, 4.0, 3.0, 2.8, 0.15, sistema_constructivo="no_portante", tipo="pared"),
        ]
        openings = [OpeningInput("op1", "puerta", "t1", 2.0, 0.9, 2.1)]

        estructura = inferir_estructura_desde_geometria(walls, openings)
        self.assertEqual(estructura.componentes, [])

    def test_inferencia_encuentro_en_t(self):
        walls = [
            WallInput("w_base", 0.0, 0.0, 4.0, 0.0, 4.0, 2.8, 0.15),
            WallInput("w_div", 2.0, 0.0, 2.0, 3.0, 3.0, 2.8, 0.15),
        ]
        estructura = inferir_estructura_desde_geometria(walls, [])
        columnas = [c for c in estructura.componentes if c.tipo == "columna"]
        self.assertEqual(len(columnas), 4)


class ApiPresupuestoCorralonIntegrationTests(unittest.TestCase):
    """Pruebas de integración end-to-end para corralón, lista de compras, alertas y cierre inmutable."""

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
            nombre="Tester",
            email="tester@example.com",
            password_hash="fake-hash",
        )
        self.db.add(self.user)

        # Rubros
        self.rubro_est = Rubro(codigo="3", nombre="Estructuras H°A°", orden=3)
        self.rubro_mamp = Rubro(codigo="4", nombre="Mamposterías", orden=4)
        self.rubro_capa = Rubro(codigo="5", nombre="Capas Aisladoras", orden=5)
        self.db.add_all([self.rubro_est, self.rubro_mamp, self.rubro_capa])
        self.db.flush()

        # Productos de Corralón
        self.prod_lad12 = ProductoCorralon(
            codigo="LAD-HUECO-12",
            nombre="Ladrillo cerámico hueco 12x18x33",
            categoria="material",
            unidad_calculo="u",
            presentacion_comercial="Unidad",
            cantidad_por_presentacion=1.0,
            precio_presentacion=800.0,
            proveedor="Corralón Test",
            fecha_actualizacion=date(2026, 2, 1),
        )
        self.prod_cem_alb = ProductoCorralon(
            codigo="CEM-ALB-40",
            nombre="Cemento de albañilería",
            categoria="material",
            unidad_calculo="kg",
            presentacion_comercial="Bolsa 40 kg",
            cantidad_por_presentacion=40.0,
            precio_presentacion=10000.0,  # $250/kg
            proveedor="Corralón Test",
            fecha_actualizacion=date(2026, 2, 1),
        )
        self.prod_arena = ProductoCorralon(
            codigo="ARENA-FINA",
            nombre="Arena fina",
            categoria="material",
            unidad_calculo="m3",
            presentacion_comercial="m3",
            cantidad_por_presentacion=1.0,
            precio_presentacion=40000.0,
            proveedor="Corralón Test",
            fecha_actualizacion=date(2026, 2, 1),
        )
        self.prod_cem_port = ProductoCorralon(
            codigo="CEM-PORT-25",
            nombre="Cemento Portland",
            categoria="material",
            unidad_calculo="kg",
            presentacion_comercial="Bolsa 25 kg",
            cantidad_por_presentacion=25.0,
            precio_presentacion=7500.0,  # $300/kg
            proveedor="Corralón Test",
            fecha_actualizacion=date(2026, 2, 1),
        )
        self.prod_oficial = ProductoCorralon(
            codigo="MO-OFICIAL",
            nombre="Oficial albañil",
            categoria="mano_de_obra",
            unidad_calculo="h",
            presentacion_comercial="Hora",
            cantidad_por_presentacion=1.0,
            precio_presentacion=7000.0,
            proveedor="UOCRA",
            fecha_actualizacion=date(2026, 3, 1),
        )
        self.db.add_all(
            [
                self.prod_lad12,
                self.prod_cem_alb,
                self.prod_arena,
                self.prod_cem_port,
                self.prod_oficial,
            ]
        )
        self.db.flush()

        # Ítems del catálogo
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
        self.item_capa = ItemPresupuesto(
            rubro_id=self.rubro_capa.id,
            codigo="5.01",
            descripcion="Horizontal en muros",
            unidad="m2",
            costo_unitario_referencia=19000.0,
            fecha_precio=date(2026, 1, 1),
        )
        self.item_hueco_12 = ItemPresupuesto(
            rubro_id=self.rubro_mamp.id,
            codigo="4.05",
            descripcion="Ladrillos cerámicos huecos; e=12cm",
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
                self.item_capa,
                self.item_hueco_12,
            ]
        )
        self.db.flush()

        # Receta real para 4.05 vinculada a ProductoCorralon
        self.lad12_rend = calcular_ladrillos_por_m2(33.0, 18.0, junta_cm=1.5, desperdicio_pct=5.0)["real_m2"]
        self.db.add_all(
            [
                InsumoItem(
                    item_id=self.item_hueco_12.id,
                    producto_id=self.prod_lad12.id,
                    tipo="material",
                    descripcion=self.prod_lad12.nombre,
                    unidad="u",
                    rendimiento=self.lad12_rend,
                    precio_unitario=self.prod_lad12.precio_unitario_calculo,
                ),
                InsumoItem(
                    item_id=self.item_hueco_12.id,
                    producto_id=self.prod_cem_alb.id,
                    tipo="material",
                    descripcion=self.prod_cem_alb.nombre,
                    unidad="kg",
                    rendimiento=2.5,
                    precio_unitario=self.prod_cem_alb.precio_unitario_calculo,
                ),
                InsumoItem(
                    item_id=self.item_hueco_12.id,
                    producto_id=self.prod_arena.id,
                    tipo="material",
                    descripcion=self.prod_arena.nombre,
                    unidad="m3",
                    rendimiento=0.016,
                    precio_unitario=self.prod_arena.precio_unitario_calculo,
                ),
                InsumoItem(
                    item_id=self.item_hueco_12.id,
                    producto_id=self.prod_oficial.id,
                    tipo="mano_de_obra",
                    descripcion=self.prod_oficial.nombre,
                    unidad="h",
                    rendimiento=0.75,
                    precio_unitario=self.prod_oficial.precio_unitario_calculo,
                ),
                # Receta en columna (para verificar que automáticos también se suman a lista-materiales)
                InsumoItem(
                    item_id=self.item_columna.id,
                    producto_id=self.prod_cem_port.id,
                    tipo="material",
                    descripcion=self.prod_cem_port.nombre,
                    unidad="kg",
                    rendimiento=315.0,
                    precio_unitario=self.prod_cem_port.precio_unitario_calculo,
                ),
            ]
        )
        self.db.add(
            ManoDeObra(
                categoria="Oficial",
                precio_hora=7000.0,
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

    def test_muro_4x280_con_ventana_y_lista_materiales_verificable(self):
        # Caso concreto: muro 4.0m x 2.80m (11.20 m2) con ventana 1.50m x 1.20m (1.80 m2) -> 9.40 m2 netos
        r_proj = self.client.post("/api/proyectos", json={"nombre": "Obra Verificable"})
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
                "item_id": str(self.item_hueco_12.id),
                "ancho": 0.15,
                "largo": 4.0,
                "alto": 2.8,
                "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 4.0, "y2": 0.0},
            },
        )
        wall_id = r_wall.json()["id"]

        self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "ventana",
                "ancho": 1.5,
                "alto": 1.2,
                "posicion_canvas": {"muro_id": wall_id, "offset": 2.0},
            },
        )

        # Recalcular estructura (muro de 4m -> 3 columnas: 0m, 2m, 4m; 1 encadenado; 1 dintel; 1 cimiento; 1 capa aisladora)
        r_rec = self.client.post(
            f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular"
        )
        self.assertEqual(r_rec.status_code, 200, r_rec.text)
        resumen = r_rec.json()["resumen"]
        self.assertEqual(resumen["total_columnas"], 3)
        self.assertEqual(resumen["total_capas_aisladoras"], 1)
        self.assertAlmostEqual(resumen["superficie_capa_aisladora_m2"], 0.60, places=3)

        # Verificar lista-materiales
        r_mat = self.client.get(f"/api/proyectos/{proyecto_id}/lista-materiales")
        self.assertEqual(r_mat.status_code, 200, r_mat.text)
        lista = r_mat.json()

        lad = next(m for m in lista["materiales"] if m["codigo"] == "LAD-HUECO-12")
        expected_lad_net = round(9.40 * self.lad12_rend, 4)
        self.assertAlmostEqual(lad["cantidad_tecnica_neta"], expected_lad_net, places=2)
        self.assertEqual(lad["cantidad_a_comprar"], float(math.ceil(expected_lad_net)))
        self.assertEqual(len(lad["desglose_origen"]), 1)
        self.assertEqual(lad["desglose_origen"][0]["item_codigo"], "4.05")

        cem_alb = next(m for m in lista["materiales"] if m["codigo"] == "CEM-ALB-40")
        # 9.40 m2 * 2.5 kg/m2 = 23.5 kg -> 1 bolsa de 40 kg
        self.assertAlmostEqual(cem_alb["cantidad_tecnica_neta"], 23.5, places=2)
        self.assertEqual(cem_alb["cantidad_a_comprar"], 1.0)

        arena = next(m for m in lista["materiales"] if m["codigo"] == "ARENA-FINA")
        # 9.40 m2 * 0.016 m3/m2 = 0.1504 m3 -> 1 m3
        self.assertAlmostEqual(arena["cantidad_tecnica_neta"], 0.1504, places=3)
        self.assertEqual(arena["cantidad_a_comprar"], 1.0)

        # Cemento portland proviene de las 3 columnas automáticas (3 * 0.15*0.15*2.8 = 0.189 m3 * 315 kg = 59.535 kg -> 3 bolsas de 25 kg)
        cem_port = next(m for m in lista["materiales"] if m["codigo"] == "CEM-PORT-25")
        self.assertAlmostEqual(cem_port["cantidad_tecnica_neta"], 59.535, places=2)
        self.assertEqual(cem_port["cantidad_a_comprar"], 3.0)
        self.assertTrue(cem_port["desglose_origen"][0]["es_automatico"])

        # Presupuesto consolidado: las 3 columnas (vértices + intermedia) se agrupan en 1 fila con descripción limpia
        r_pres = self.client.get(f"/api/proyectos/{proyecto_id}/presupuesto")
        self.assertEqual(r_pres.status_code, 200)
        all_lines = [it for rub in r_pres.json()["rubros"] for it in rub["items"]]
        col_lines = [it for it in all_lines if it["codigo_item"] == "3.08"]
        self.assertEqual(len(col_lines), 1)
        self.assertEqual(col_lines[0]["cantidad_elementos"], 3)
        self.assertEqual(len(col_lines[0]["detalle_componentes"]), 3)
        self.assertEqual(col_lines[0]["descripcion"], "Columna de H°A° (auto: columna)")

    def test_vano_largo_no_falsa_alarma_en_muro_largo_pero_si_en_abertura_y_losa(self):
        r_proj = self.client.post("/api/proyectos", json={"nombre": "Alertas Test"})
        proyecto_id = r_proj.json()["id"]
        r_cons = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones",
            json={"nombre": "PB", "tipo": "vivienda"},
        )
        cons_id = r_cons.json()["id"]

        # Muro largo de 6.0 m: el motor inserta columna intermedia cada 3.0 m -> NO debe disparar vano_largo
        r_wall = self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "pared",
                "item_id": str(self.item_hueco_12.id),
                "ancho": 0.15,
                "largo": 6.0,
                "alto": 2.8,
                "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 6.0, "y2": 0.0},
            },
        )
        wall_id = r_wall.json()["id"]

        self.client.post(f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular")
        adv1 = self.client.get(f"/api/proyectos/{proyecto_id}/advertencias").json()
        self.assertNotIn("vano_largo", {a["tipo"] for a in adv1})

        # Losa 4.0 x 6.0 m (lado menor 4.0 <= 5.0) -> NO dispara vano_largo
        self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={"tipo": "losa", "ancho": 4.0, "largo": 6.0},
        )
        self.client.post(f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular")
        adv1b = self.client.get(f"/api/proyectos/{proyecto_id}/advertencias").json()
        self.assertNotIn("vano_largo", {a["tipo"] for a in adv1b})

        # Losa 6.0 x 6.0 m (lado menor 6.0 > 5.0) -> SÍ dispara vano_largo
        self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={"tipo": "losa", "ancho": 6.0, "largo": 6.0},
        )
        self.client.post(f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular")
        adv_losa = self.client.get(f"/api/proyectos/{proyecto_id}/advertencias").json()
        self.assertIn("vano_largo", {a["tipo"] for a in adv_losa})

        # Agregar abertura de 5.5 m -> también dispara vano_largo
        self.client.post(
            f"/api/proyectos/{proyecto_id}/construcciones/{cons_id}/componentes",
            json={
                "tipo": "ventana",
                "ancho": 5.5,
                "alto": 1.2,
                "posicion_canvas": {"muro_id": wall_id, "offset": 3.0},
            },
        )
        self.client.post(f"/api/proyectos/{proyecto_id}/componentes-automaticos/recalcular")
        adv2 = self.client.get(f"/api/proyectos/{proyecto_id}/advertencias").json()
        vano_msgs = [a["mensaje"] for a in adv2 if a["tipo"] == "vano_largo"]
        self.assertEqual(len(vano_msgs), 2)

    def test_corralon_rechaza_null_en_not_null_y_categoria_invalida_con_422(self):
        r_null_name = self.client.put(
            f"/api/corralon/productos/{self.prod_lad12.id}",
            json={"nombre": None},
        )
        self.assertEqual(r_null_name.status_code, 422)

        r_null_price = self.client.put(
            f"/api/corralon/productos/{self.prod_lad12.id}",
            json={"precio_presentacion": None},
        )
        self.assertEqual(r_null_price.status_code, 422)

        r_bad_cat = self.client.put(
            f"/api/corralon/productos/{self.prod_lad12.id}",
            json={"categoria": "invalida"},
        )
        self.assertEqual(r_bad_cat.status_code, 422)

        # Proveedor sí es nullable y se permite limpiar con null
        r_ok = self.client.put(
            f"/api/corralon/productos/{self.prod_lad12.id}",
            json={"proveedor": None},
        )
        self.assertEqual(r_ok.status_code, 200)
        self.assertIsNone(r_ok.json()["proveedor"])

    def test_advertencia_sin_precio_cuando_insumos_valen_cero(self):
        # Poner en $0 todos los productos usados por 4.05
        for prod in (self.prod_lad12, self.prod_cem_alb, self.prod_arena, self.prod_oficial):
            self.client.put(
                f"/api/corralon/productos/{prod.id}",
                json={"precio_presentacion": 0.0},
            )
        pid = self.client.post("/api/proyectos", json={"nombre": "Cero"}).json()["id"]
        cid = self.client.post(
            f"/api/proyectos/{pid}/construcciones",
            json={"nombre": "PB", "tipo": "vivienda"},
        ).json()["id"]
        self.client.post(
            f"/api/proyectos/{pid}/construcciones/{cid}/componentes",
            json={
                "tipo": "pared",
                "item_id": str(self.item_hueco_12.id),
                "ancho": 0.15,
                "largo": 3.0,
                "alto": 2.8,
                "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 3.0, "y2": 0.0},
            },
        )
        self.client.post(f"/api/proyectos/{pid}/componentes-automaticos/recalcular")
        advs = self.client.get(f"/api/proyectos/{pid}/advertencias").json()
        self.assertIn("sin_precio", {a["tipo"] for a in advs})

    def test_actualizar_precio_corralon_afecta_abierto_pero_no_cerrado(self):
        # Proyecto A (abierto) y Proyecto B (cerrado) con el mismo muro
        def _crear_obra(nombre: str) -> str:
            pid = self.client.post("/api/proyectos", json={"nombre": nombre}).json()["id"]
            cid = self.client.post(
                f"/api/proyectos/{pid}/construcciones",
                json={"nombre": "PB", "tipo": "vivienda"},
            ).json()["id"]
            self.client.post(
                f"/api/proyectos/{pid}/construcciones/{cid}/componentes",
                json={
                    "tipo": "pared",
                    "item_id": str(self.item_hueco_12.id),
                    "ancho": 0.15,
                    "largo": 4.0,
                    "alto": 2.5,
                    "posicion_canvas": {"x1": 0.0, "y1": 0.0, "x2": 4.0, "y2": 0.0},
                },
            )
            self.client.post(f"/api/proyectos/{pid}/componentes-automaticos/recalcular")
            return pid

        pid_abierto = _crear_obra("Abierto")
        pid_cerrado = _crear_obra("Cerrado")

        total_abierto_antes = self.client.get(
            f"/api/proyectos/{pid_abierto}/presupuesto"
        ).json()["costo_total_final"]
        total_cerrado_antes = self.client.get(
            f"/api/proyectos/{pid_cerrado}/presupuesto"
        ).json()["costo_total_final"]
        self.assertEqual(total_abierto_antes, total_cerrado_antes)

        # Cerrar proyecto B
        r_close = self.client.put(f"/api/proyectos/{pid_cerrado}/cerrar")
        self.assertEqual(r_close.status_code, 200, r_close.text)

        # Subir precio del ladrillo hueco 12 y precio base del encadenado (automático)
        r_upd = self.client.put(
            f"/api/corralon/productos/{self.prod_lad12.id}",
            json={"precio_presentacion": 1600.0},
        )
        self.assertEqual(r_upd.status_code, 200, r_upd.text)
        self.assertEqual(r_upd.json()["precio_unitario_calculo"], 1600.0)

        self.item_encadenado.costo_unitario_referencia = 2000000.0
        self.db.commit()

        # Proyecto abierto refleja el aumento; proyecto cerrado mantiene el snapshot congelado exacto
        total_abierto_despues = self.client.get(
            f"/api/proyectos/{pid_abierto}/presupuesto"
        ).json()["costo_total_final"]
        total_cerrado_despues = self.client.get(
            f"/api/proyectos/{pid_cerrado}/presupuesto"
        ).json()["costo_total_final"]

        self.assertGreater(total_abierto_despues, total_abierto_antes)
        self.assertEqual(total_cerrado_despues, total_cerrado_antes)

        # Lista de materiales del proyecto cerrado también queda congelada
        mat_cerrado = self.client.get(
            f"/api/proyectos/{pid_cerrado}/lista-materiales"
        ).json()
        lad_cerrado = next(
            m for m in mat_cerrado["materiales"] if m["codigo"] == "LAD-HUECO-12"
        )
        self.assertEqual(lad_cerrado["precio_presentacion"], 800.0)

    def test_validacion_ownership_y_factor_k_legacy(self):
        pid = self.client.post("/api/proyectos", json={"nombre": "Privado"}).json()["id"]
        r_fk = self.client.put(
            f"/api/proyectos/{pid}/factor-k",
            json={
                "gastos_generales_pct": 0.10,
                "gastos_financieros_pct": 0.05,
                "beneficio_pct": 0.10,
                "gastos_impositivos_pct": 0.0,
            },
        )
        self.assertEqual(r_fk.status_code, 200)
        self.assertAlmostEqual(r_fk.json()["factor_k_calculado"], 1.2705, places=5)

        otro = Usuario(nombre="Otro", email="otro@example.com", password_hash="fake-hash")
        self.db.add(otro)
        self.db.commit()
        app.dependency_overrides[get_current_user] = lambda: otro

        self.assertEqual(
            self.client.get(f"/api/proyectos/{pid}/lista-materiales").status_code, 404
        )
        self.assertEqual(
            self.client.get(f"/api/proyectos/{pid}/presupuesto").status_code, 404
        )
        self.assertEqual(
            self.client.put(f"/api/proyectos/{pid}/cerrar").status_code, 404
        )


if __name__ == "__main__":
    unittest.main()
