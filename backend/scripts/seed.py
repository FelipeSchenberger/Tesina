"""Script para leer los Excel del CAPSF y cargar rubros, ítems, corralón y recetas verificables."""

from datetime import date, datetime
import os
from pathlib import Path
import sys

import pandas as pd

# Agregamos al sys.path el backend para poder importar de app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, SessionLocal, engine
from app.main import _ensure_postgres_incremental_columns
from app.models import (
    InsumoItem,
    ItemPresupuesto,
    ManoDeObra,
    ProductoCorralon,
    Rubro,
)
from app.services.motor_calculo import calcular_ladrillos_por_m2

FECHA_BASE_PRECIOS = date(2026, 1, 1)

# Catálogo base de Productos de Corralón con precios de referencia CAPSF Ene 2026
PRODUCTOS_CORRALON_BASE: list[dict[str, object]] = [
    # Materiales — Aglomerantes y aditivos
    {
        "codigo": "CEM-PORT-25",
        "nombre": "Cemento Portland normal",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Bolsa 25 kg",
        "cantidad_por_presentacion": 25.0,
        "precio_presentacion": 7894.19,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "CEM-ALB-40",
        "nombre": "Cemento de albañilería (Plasticor)",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Bolsa 40 kg",
        "cantidad_por_presentacion": 40.0,
        "precio_presentacion": 10400.00,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "CAL-HID-25",
        "nombre": "Cal hidratada",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Bolsa 25 kg",
        "cantidad_por_presentacion": 25.0,
        "precio_presentacion": 17397.74,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "HIDROF-20",
        "nombre": "Hidrófugo químico inorgánico",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Balde 20 kg",
        "cantidad_por_presentacion": 20.0,
        "precio_presentacion": 51466.77,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "ADH-CER-25",
        "nombre": "Adhesivo para pisos y revestimientos cerámicos",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Bolsa 25 kg",
        "cantidad_por_presentacion": 25.0,
        "precio_presentacion": 17271.05,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "PASTINA-5",
        "nombre": "Pastina blanca para cerámicos",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Bolsa 5 kg",
        "cantidad_por_presentacion": 5.0,
        "precio_presentacion": 11745.87,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    # Materiales — Áridos
    {
        "codigo": "ARENA-FINA",
        "nombre": "Arena fina / común",
        "categoria": "material",
        "unidad_calculo": "m3",
        "presentacion_comercial": "m3",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 40748.50,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "ARENA-GRUESA",
        "nombre": "Arena gruesa",
        "categoria": "material",
        "unidad_calculo": "m3",
        "presentacion_comercial": "m3",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 40748.50,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "PIEDRA-13",
        "nombre": "Piedra granítica partida 1:3 (grava)",
        "categoria": "material",
        "unidad_calculo": "m3",
        "presentacion_comercial": "m3",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 75958.98,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "CASCOTE-MOL",
        "nombre": "Cascote de ladrillo limpio molido",
        "categoria": "material",
        "unidad_calculo": "m3",
        "presentacion_comercial": "m3",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 41587.56,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    # Materiales — Mampuestos
    {
        "codigo": "LAD-COMUN",
        "nombre": "Ladrillo común macizo",
        "categoria": "material",
        "unidad_calculo": "u",
        "presentacion_comercial": "Unidad",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 208.67,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "LAD-HUECO-08",
        "nombre": "Ladrillo cerámico hueco 8x18x33",
        "categoria": "material",
        "unidad_calculo": "u",
        "presentacion_comercial": "Unidad",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 753.54,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "LAD-HUECO-12",
        "nombre": "Ladrillo cerámico hueco 12x18x33",
        "categoria": "material",
        "unidad_calculo": "u",
        "presentacion_comercial": "Unidad",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 862.84,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "LAD-HUECO-18",
        "nombre": "Ladrillo cerámico hueco 18x18x33",
        "categoria": "material",
        "unidad_calculo": "u",
        "presentacion_comercial": "Unidad",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 1122.51,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "BLOQ-HORM-20",
        "nombre": "Bloque de hormigón común 19x19x39",
        "categoria": "material",
        "unidad_calculo": "u",
        "presentacion_comercial": "Unidad",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 2753.84,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "PLACA-YESO-10",
        "nombre": "Tabique placa roca de yeso doble 10cm c/perfilería",
        "categoria": "material",
        "unidad_calculo": "m2",
        "presentacion_comercial": "m2",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 20515.54,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    # Materiales — Aceros, encofrado, losas, cubiertas y pisos
    {
        "codigo": "ACERO-ADN420-10",
        "nombre": "Acero ADN 420 nervado Ø10",
        "categoria": "material",
        "unidad_calculo": "m",
        "presentacion_comercial": "Barra 12 m",
        "cantidad_por_presentacion": 12.0,
        "precio_presentacion": 17176.56,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "ALAMBRE-N16",
        "nombre": "Alambre negro N°16 para atar",
        "categoria": "material",
        "unidad_calculo": "kg",
        "presentacion_comercial": "Rollo 1 kg",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 4727.98,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "MAD-ENCOF",
        "nombre": "Madera para encofrado tabla 1\"x6\"",
        "categoria": "material",
        "unidad_calculo": "m2",
        "presentacion_comercial": "m2",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 4015.34,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "VIGUETA-PRET",
        "nombre": "Vigueta pretensada tipo Scac",
        "categoria": "material",
        "unidad_calculo": "m",
        "presentacion_comercial": "ml",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 17399.68,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "BOVEDILLA-CER",
        "nombre": "Ladrillo cerámico para losa (bovedilla 12,5cm)",
        "categoria": "material",
        "unidad_calculo": "u",
        "presentacion_comercial": "Unidad",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 2132.67,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "CHAPA-N25",
        "nombre": "Chapa galvanizada N°25 ondulada",
        "categoria": "material",
        "unidad_calculo": "m2",
        "presentacion_comercial": "m2",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 13552.39,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "PERFIL-C-120",
        "nombre": "Perfil hierro chapa C 120x50x15x2mm",
        "categoria": "material",
        "unidad_calculo": "m",
        "presentacion_comercial": "Barra 6 m",
        "cantidad_por_presentacion": 6.0,
        "precio_presentacion": 61497.59,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "CERAMICA-ESM",
        "nombre": "Cerámica esmaltada 30x30 cm",
        "categoria": "material",
        "unidad_calculo": "m2",
        "presentacion_comercial": "Caja 2 m2",
        "cantidad_por_presentacion": 2.0,
        "precio_presentacion": 38468.31,
        "proveedor": "Corralón local (ref. CAPSF Ene 2026)",
    },
    # Mano de obra (UOCRA / CAPSF)
    {
        "codigo": "MO-OFICIAL",
        "nombre": "Oficial albañil / armador",
        "categoria": "mano_de_obra",
        "unidad_calculo": "h",
        "presentacion_comercial": "Hora",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 7436.55,
        "proveedor": "Escala UOCRA (ref. CAPSF Ene 2026)",
    },
    {
        "codigo": "MO-AYUDANTE",
        "nombre": "Ayudante de obra",
        "categoria": "mano_de_obra",
        "unidad_calculo": "h",
        "presentacion_comercial": "Hora",
        "cantidad_por_presentacion": 1.0,
        "precio_presentacion": 6294.13,
        "proveedor": "Escala UOCRA (ref. CAPSF Ene 2026)",
    },
]


def _construir_recetas_verificables() -> dict[str, list[tuple[str, float]]]:
    """Devuelve {item_codigo: [(producto_codigo, rendimiento_con_desperdicio), ...]}."""
    lad_comun_15 = calcular_ladrillos_por_m2(25.0, 5.5, junta_cm=1.5, desperdicio_pct=5.0, doble_hoja=False)["real_m2"]
    lad_comun_30 = calcular_ladrillos_por_m2(25.0, 5.5, junta_cm=1.5, desperdicio_pct=5.0, doble_hoja=True)["real_m2"]
    lad_hueco_m2 = calcular_ladrillos_por_m2(33.0, 18.0, junta_cm=1.5, desperdicio_pct=5.0, doble_hoja=False)["real_m2"]
    bloque_20_m2 = calcular_ladrillos_por_m2(39.0, 19.0, junta_cm=1.0, desperdicio_pct=5.0, doble_hoja=False)["real_m2"]

    return {
        # ── Estructura H°A° ────────────────────────────────────────
        # 3.01 Cimiento corrido (m3, H° cascotes 1:4:4 + 5% desperdicio)
        "3.01": [
            ("CEM-PORT-25", 185.0),
            ("CAL-HID-25", 90.0),
            ("ARENA-GRUESA", 0.55),
            ("CASCOTE-MOL", 0.85),
            ("MO-OFICIAL", 2.50),
            ("MO-AYUDANTE", 3.50),
        ],
        # 3.08 Columna de encadenado H°A° (m3, H° 1:3:3 + acero ADN 420 + alambre + encofrado)
        "3.08": [
            ("CEM-PORT-25", 315.0),
            ("ARENA-GRUESA", 0.68),
            ("PIEDRA-13", 0.68),
            ("ACERO-ADN420-10", 137.76),
            ("ALAMBRE-N16", 1.50),
            ("MAD-ENCOF", 2.50),
            ("MO-OFICIAL", 12.0),
            ("MO-AYUDANTE", 12.0),
        ],
        # 3.10 Viga de H°A° (m3, H21 1:2:3 + acero 76.69 kg/m3 equiv 124.29 m Ø10)
        "3.10": [
            ("CEM-PORT-25", 323.33),
            ("ARENA-GRUESA", 0.46),
            ("PIEDRA-13", 0.69),
            ("ACERO-ADN420-10", 124.29),
            ("ALAMBRE-N16", 1.40),
            ("MAD-ENCOF", 2.20),
            ("MO-OFICIAL", 14.0),
            ("MO-AYUDANTE", 14.0),
        ],
        # 3.14 Losa de viguetas y ladrillo cerámico (m2)
        "3.14": [
            ("VIGUETA-PRET", 2.05),
            ("BOVEDILLA-CER", 7.35),
            ("CEM-PORT-25", 18.0),
            ("ARENA-GRUESA", 0.032),
            ("PIEDRA-13", 0.045),
            ("ACERO-ADN420-10", 3.50),
            ("MO-OFICIAL", 1.80),
            ("MO-AYUDANTE", 1.80),
        ],
        # 3.16 Viga de encadenado / refuerzo H°A° (m3, H° 1:3:3 + acero + alambre + encofrado)
        "3.16": [
            ("CEM-PORT-25", 315.0),
            ("ARENA-GRUESA", 0.68),
            ("PIEDRA-13", 0.68),
            ("ACERO-ADN420-10", 124.29),
            ("ALAMBRE-N16", 1.20),
            ("MAD-ENCOF", 2.00),
            ("MO-OFICIAL", 11.0),
            ("MO-AYUDANTE", 11.0),
        ],
        # ── Mampostería y tabiquería ───────────────────────────────
        # 4.02 Ladrillos comunes en elevación (m3 en catálogo CAPSF)
        "4.02": [
            ("LAD-COMUN", round(lad_comun_15 / 0.15, 2)),
            ("CEM-ALB-40", 24.0),
            ("ARENA-FINA", 0.24),
            ("MO-OFICIAL", 4.50),
            ("MO-AYUDANTE", 4.50),
        ],
        # 4.02.15 Mampostería ladrillo común e=15 cm (m2)
        "4.02.15": [
            ("LAD-COMUN", lad_comun_15),
            ("CEM-ALB-40", 3.60),
            ("ARENA-FINA", 0.036),
            ("MO-OFICIAL", 0.90),
            ("MO-AYUDANTE", 0.90),
        ],
        # 4.02.30 Mampostería ladrillo común e=30 cm (m2, doble hoja)
        "4.02.30": [
            ("LAD-COMUN", lad_comun_30),
            ("CEM-ALB-40", 7.20),
            ("ARENA-FINA", 0.072),
            ("MO-OFICIAL", 1.60),
            ("MO-AYUDANTE", 1.60),
        ],
        # 4.04 Ladrillo cerámico hueco 8x18x33 (m2)
        "4.04": [
            ("LAD-HUECO-08", lad_hueco_m2),
            ("CEM-ALB-40", 2.00),
            ("ARENA-FINA", 0.014),
            ("MO-OFICIAL", 0.70),
            ("MO-AYUDANTE", 0.70),
        ],
        # 4.05 Ladrillo cerámico hueco 12x18x33 (m2)
        "4.05": [
            ("LAD-HUECO-12", lad_hueco_m2),
            ("CEM-ALB-40", 2.50),
            ("ARENA-FINA", 0.016),
            ("MO-OFICIAL", 0.75),
            ("MO-AYUDANTE", 0.75),
        ],
        # 4.06 Ladrillo cerámico hueco 18x18x33 (m2)
        "4.06": [
            ("LAD-HUECO-18", lad_hueco_m2),
            ("CEM-ALB-40", 3.00),
            ("ARENA-FINA", 0.020),
            ("MO-OFICIAL", 0.85),
            ("MO-AYUDANTE", 0.85),
        ],
        # 4.07 Bloque de hormigón 19x19x39 e=20 cm (m2)
        "4.07": [
            ("BLOQ-HORM-20", bloque_20_m2),
            ("CEM-PORT-25", 3.20),
            ("CAL-HID-25", 1.60),
            ("ARENA-FINA", 0.020),
            ("MO-OFICIAL", 0.90),
            ("MO-AYUDANTE", 0.90),
        ],
        # 4.08 Dintel / refuerzo de mampostería armada (m)
        "4.08": [
            ("ACERO-ADN420-10", 2.10),
            ("CEM-PORT-25", 4.50),
            ("ARENA-GRUESA", 0.012),
            ("ALAMBRE-N16", 0.05),
            ("MO-OFICIAL", 0.35),
            ("MO-AYUDANTE", 0.35),
        ],
        # 4.09 Tabique placa roca de yeso doble e=10 cm (m2)
        "4.09": [
            ("PLACA-YESO-10", 1.05),
            ("MO-OFICIAL", 0.80),
            ("MO-AYUDANTE", 0.40),
        ],
        # ── Capa aisladora horizontal ──────────────────────────────
        # 5.01 Horizontal en muros (m2)
        "5.01": [
            ("CEM-PORT-25", 12.60),
            ("ARENA-FINA", 0.028),
            ("HIDROF-20", 0.35),
            ("MO-OFICIAL", 0.60),
            ("MO-AYUDANTE", 0.60),
        ],
        # ── Cubierta de chapa ──────────────────────────────────────
        # 6.01 Chapas H°G° N°25 incl. correas metálicas (m2)
        "6.01": [
            ("CHAPA-N25", 1.10),
            ("PERFIL-C-120", 1.60),
            ("MO-OFICIAL", 0.90),
            ("MO-AYUDANTE", 0.90),
        ],
        # ── Revoques ───────────────────────────────────────────────
        # 7.09 Azotado impermeable (m2)
        "7.09": [
            ("CEM-PORT-25", 4.20),
            ("ARENA-FINA", 0.008),
            ("HIDROF-20", 0.15),
            ("MO-OFICIAL", 0.35),
            ("MO-AYUDANTE", 0.25),
        ],
        # 7.10 Grueso común (m2, 1:1:4 e=2 cm)
        "7.10": [
            ("CEM-PORT-25", 2.63),
            ("CAL-HID-25", 2.63),
            ("ARENA-FINA", 0.015),
            ("MO-OFICIAL", 0.55),
            ("MO-AYUDANTE", 0.45),
        ],
        # 7.11 Enlucido a la cal / fino (m2, 1:2 e=0.5 cm)
        "7.11": [
            ("CAL-HID-25", 3.15),
            ("ARENA-FINA", 0.005),
            ("MO-OFICIAL", 0.45),
            ("MO-AYUDANTE", 0.30),
        ],
        # ── Contrapiso, carpeta y pisos ────────────────────────────
        # 8.02 Contrapiso H° cascotes e=10 cm (m2)
        "8.02": [
            ("CEM-PORT-25", 16.80),
            ("CAL-HID-25", 8.00),
            ("ARENA-GRUESA", 0.038),
            ("CASCOTE-MOL", 0.085),
            ("MO-OFICIAL", 0.50),
            ("MO-AYUDANTE", 0.70),
        ],
        # 11.11 Carpeta cemento alisado bajo pisos (m2, 1:3 e=2.5 cm)
        "11.11": [
            ("CEM-PORT-25", 13.50),
            ("ARENA-FINA", 0.030),
            ("MO-OFICIAL", 0.60),
            ("MO-AYUDANTE", 0.50),
        ],
        # 11.01 Pisos cerámicos esmaltados (m2 + adhesivo + pastina)
        "11.01": [
            ("CERAMICA-ESM", 1.10),
            ("ADH-CER-25", 5.25),
            ("PASTINA-5", 0.60),
            ("MO-OFICIAL", 0.90),
            ("MO-AYUDANTE", 0.50),
        ],
    }


def clean_database():
    """Borra todas las tablas y las vuelve a crear."""
    print("Dropeando todas las tablas...")
    Base.metadata.drop_all(bind=engine)
    print("Creando todas las tablas (UUID)...")
    Base.metadata.create_all(bind=engine)


def float_or_none(value):
    if pd.isna(value):
        return None
    return float(value)


def seed_items_y_rubros(db, xls_path):
    print(f"Leyendo planillas de items desde {xls_path}...")
    try:
        df = pd.read_excel(xls_path, sheet_name="Items", header=6)
    except Exception as e:
        print(f"Error abriendo Excel de items: {e}")
        return

    df = df.iloc[:, 1:6]
    df.columns = ["NRO_RUB", "ITEM", "DESCRIPCION", "UNIDAD", "COSTO_UNITARIO"]

    rubros_creados: dict[int, Rubro] = {}
    total_rubros = 0
    total_items = 0

    for _, row in df.iterrows():
        nro_rub = row["NRO_RUB"]
        item_val = row["ITEM"]
        desc = row["DESCRIPCION"]

        if pd.isna(desc) or str(desc).strip() == "":
            continue

        es_rubro = False
        try:
            float(nro_rub)
            if not pd.isna(nro_rub):
                es_rubro = True
        except (ValueError, TypeError):
            pass

        if es_rubro:
            numero_rubro = int(float(nro_rub))
            nuevo_rubro = Rubro(
                codigo=str(numero_rubro),
                nombre=str(desc).strip(),
                orden=numero_rubro,
                porcentaje_referencia=None,
            )
            db.add(nuevo_rubro)
            db.flush()
            rubros_creados[numero_rubro] = nuevo_rubro
            total_rubros += 1

        elif not pd.isna(item_val):
            val_str = str(item_val).strip()
            try:
                if "." in val_str:
                    nro_rubro_padre = int(val_str.split(".")[0])
                else:
                    nro_rubro_padre = int(float(val_str))
            except ValueError:
                continue

            rubro_obj = rubros_creados.get(nro_rubro_padre)
            if rubro_obj:
                costo = float_or_none(row["COSTO_UNITARIO"])
                unidad = str(row["UNIDAD"]).strip() if not pd.isna(row["UNIDAD"]) else ""
                nuevo_item = ItemPresupuesto(
                    rubro_id=rubro_obj.id,
                    codigo=val_str,
                    descripcion=str(desc).strip(),
                    unidad=unidad,
                    costo_unitario_referencia=costo,
                    fecha_precio=FECHA_BASE_PRECIOS,
                    sistema_constructivo="mamposteria",
                )
                db.add(nuevo_item)
                total_items += 1

    # Variantes en m² para ladrillo común 15 cm y 30 cm bajo Rubro 4
    rubro_mamp = rubros_creados.get(4)
    if rubro_mamp is not None:
        extras = [
            ("4.02.15", "Mampostería ladrillo común e=15 cm", "m2", 43570.0),
            ("4.02.30", "Mampostería ladrillo común e=30 cm (doble hoja)", "m2", 87140.0),
        ]
        for codigo, descripcion, unidad, costo_ref in extras:
            db.add(
                ItemPresupuesto(
                    rubro_id=rubro_mamp.id,
                    codigo=codigo,
                    descripcion=descripcion,
                    unidad=unidad,
                    costo_unitario_referencia=costo_ref,
                    fecha_precio=FECHA_BASE_PRECIOS,
                    sistema_constructivo="mamposteria",
                )
            )
            total_items += 1

    db.commit()
    print(f"Insertados {total_rubros} rubros y {total_items} items de presupuesto.")


def seed_factor_k_y_mano_obra(db, _xlsx_path=None):
    print("Cargando valores base de Mano de Obra...")
    mo_oficial = ManoDeObra(
        categoria="Oficial",
        precio_hora=7436.55,
        fecha_actualizacion=FECHA_BASE_PRECIOS,
    )
    mo_ayudante = ManoDeObra(
        categoria="Ayudante",
        precio_hora=6294.13,
        fecha_actualizacion=FECHA_BASE_PRECIOS,
    )
    db.add_all([mo_oficial, mo_ayudante])
    db.commit()
    print("Mano de obra insertada: Oficial y Ayudante")


def seed_productos_y_recetas(db):
    """Carga/actualiza ProductoCorralon y vincula recetas verificables en InsumoItem (idempotente)."""
    productos_por_codigo: dict[str, ProductoCorralon] = {}
    for entry in PRODUCTOS_CORRALON_BASE:
        codigo = str(entry["codigo"])
        prod = (
            db.query(ProductoCorralon)
            .filter(ProductoCorralon.codigo == codigo)
            .first()
        )
        if prod is None:
            prod = ProductoCorralon(
                codigo=codigo,
                nombre=str(entry["nombre"]),
                categoria=str(entry["categoria"]),
                unidad_calculo=str(entry["unidad_calculo"]),
                presentacion_comercial=str(entry["presentacion_comercial"]),
                cantidad_por_presentacion=float(entry["cantidad_por_presentacion"]),
                precio_presentacion=float(entry["precio_presentacion"]),
                proveedor=str(entry["proveedor"]),
                fecha_actualizacion=FECHA_BASE_PRECIOS,
            )
            db.add(prod)
            db.flush()
        productos_por_codigo[codigo] = prod

    # Garantizar variantes 4.02.15 y 4.02.30 si se corre en modo incremental
    rubro_mamp = db.query(Rubro).filter(Rubro.codigo == "4").first()
    if rubro_mamp is not None:
        for codigo, descripcion, costo_ref in [
            ("4.02.15", "Mampostería ladrillo común e=15 cm", 43570.0),
            ("4.02.30", "Mampostería ladrillo común e=30 cm (doble hoja)", 87140.0),
        ]:
            existe = db.query(ItemPresupuesto).filter(ItemPresupuesto.codigo == codigo).first()
            if existe is None:
                db.add(
                    ItemPresupuesto(
                        rubro_id=rubro_mamp.id,
                        codigo=codigo,
                        descripcion=descripcion,
                        unidad="m2",
                        costo_unitario_referencia=costo_ref,
                        fecha_precio=FECHA_BASE_PRECIOS,
                        sistema_constructivo="mamposteria",
                    )
                )
        db.flush()

    recetas = _construir_recetas_verificables()
    items_actualizados = 0
    insumos_creados = 0

    for codigo_item, componentes_receta in recetas.items():
        item = (
            db.query(ItemPresupuesto)
            .filter(ItemPresupuesto.codigo == codigo_item)
            .first()
        )
        if item is None:
            continue

        # Reemplazar insumos previos del ítem para mantener el seed idempotente
        db.query(InsumoItem).filter(InsumoItem.item_id == item.id).delete(
            synchronize_session="fetch"
        )
        for codigo_prod, rendimiento in componentes_receta:
            prod = productos_por_codigo[codigo_prod]
            db.add(
                InsumoItem(
                    item_id=item.id,
                    producto_id=prod.id,
                    tipo=prod.categoria,
                    descripcion=prod.nombre,
                    unidad=prod.unidad_calculo,
                    rendimiento=float(rendimiento),
                    precio_unitario=prod.precio_unitario_calculo,
                )
            )
            insumos_creados += 1
        items_actualizados += 1

    db.commit()
    print(
        f"Corralón y recetas listos: {len(productos_por_codigo)} productos, "
        f"{items_actualizados} ítems con receta ({insumos_creados} insumos)."
    )


def main():
    root_dir = Path(__file__).parent.parent.parent
    xls_path = root_dir / "Planilla_Items_Ene2026.xls"
    xlsx_path = root_dir / "DO1 ECHEVERRIA.xlsx"

    if "--only-corralon" in sys.argv:
        Base.metadata.create_all(bind=engine)
        _ensure_postgres_incremental_columns()
        db = SessionLocal()
        try:
            seed_productos_y_recetas(db)
        finally:
            db.close()
        return

    if "--if-empty" in sys.argv:
        Base.metadata.create_all(bind=engine)
        _ensure_postgres_incremental_columns()
        db = SessionLocal()
        try:
            rubros_existentes = db.query(Rubro).count()
            productos_existentes = db.query(ProductoCorralon).count()
            if rubros_existentes == 0:
                if xls_path.exists():
                    seed_items_y_rubros(db, xls_path)
                    seed_factor_k_y_mano_obra(db, xlsx_path)
                    seed_productos_y_recetas(db)
                else:
                    print(f"Aviso: No se encuentra {xls_path}; se omite seed inicial de planilla.")
            elif productos_existentes == 0:
                seed_productos_y_recetas(db)
            else:
                print(
                    f"Catálogo ya inicializado ({rubros_existentes} rubros, "
                    f"{productos_existentes} productos de corralón)."
                )
        finally:
            db.close()
        return

    if not xls_path.exists():
        print(f"Error: No se encuentra {xls_path}")
        return

    db = SessionLocal()
    try:
        clean_database()
        seed_items_y_rubros(db, xls_path)
        seed_factor_k_y_mano_obra(db, xlsx_path)
        seed_productos_y_recetas(db)
    finally:
        db.close()

    print("Seed finalizado exitosamente.")


if __name__ == "__main__":
    main()
