"""Script para leer los Excel del CAPSF y cargar los datos iniciales en la base de datos."""

import sys
import os
import math
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import text

# Agregamos al sys.path el backend para poder importar de app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, engine, Base
from app.models import Rubro, ItemPresupuesto, ManoDeObra, FactorKProyecto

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
        # xlrd debe estar instalado para leer xls antiguos
        df = pd.read_excel(xls_path, sheet_name="Items", header=6)
    except Exception as e:
        print(f"Error abriendo Excel de items: {e}")
        return
    
    # Nos interesan las columnas 1 a 5 (índices 1, 2, 3, 4, 5)
    df = df.iloc[:, 1:6]
    df.columns = ["NRO_RUB", "ITEM", "DESCRIPCION", "UNIDAD", "COSTO_UNITARIO"]
    
    rubros_creados = {}
    total_rubros = 0
    total_items = 0
    
    for index, row in df.iterrows():
        nro_rub = row["NRO_RUB"]
        item_val = row["ITEM"]
        desc = row["DESCRIPCION"]
        
        if pd.isna(desc) or str(desc).strip() == "":
            continue
            
        # Es rubro si NRO_RUB tiene un valor numérico
        es_rubro = False
        try:
            val_float = float(nro_rub)
            if not pd.isna(nro_rub):
                es_rubro = True
        except (ValueError, TypeError):
            pass

        if es_rubro:
            # Crear Rubro
            numero_rubro = int(float(nro_rub))
            nuevo_rubro = Rubro(
                codigo=str(numero_rubro),
                nombre=str(desc).strip(),
                orden=numero_rubro,
                porcentaje_referencia=None
            )
            db.add(nuevo_rubro)
            db.flush()
            rubros_creados[numero_rubro] = nuevo_rubro
            total_rubros += 1
            
        elif not pd.isna(item_val):
            # Es un ítem de presupuesto
            val_str = str(item_val).strip()
            
            # Buscamos el rubro padre del item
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
                    fecha_precio=datetime(2026, 1, 1).date(),
                    sistema_constructivo="mamposteria"
                )
                db.add(nuevo_item)
                total_items += 1

    db.commit()
    print(f"Insertados {total_rubros} rubros y {total_items} items de presupuesto.")


def seed_factor_k_y_mano_obra(db, xlsx_path):
    print(f"Cargando valores por defecto de Factor K y Mano de Obra...")
    
    # Mano de obra base
    mo_oficial = ManoDeObra(
        categoria="Oficial",
        precio_hora=7436.55,
        fecha_actualizacion=datetime(2026, 1, 1).date()
    )
    mo_ayudante = ManoDeObra(
        categoria="Ayudante",
        precio_hora=6294.13,
        fecha_actualizacion=datetime(2026, 1, 1).date()
    )
    
    db.add(mo_oficial)
    db.add(mo_ayudante)
    db.commit()
    print("Mano de obra insertada: Oficial y Ayudante")
    

def main():
    root_dir = Path(__file__).parent.parent.parent
    xls_path = root_dir / "Planilla_Items_Ene2026.xls"
    xlsx_path = root_dir / "DO1 ECHEVERRIA.xlsx"

    if not xls_path.exists():
        print(f"Error: No se encuentra {xls_path}")
        return

    db = SessionLocal()
    try:
        clean_database()
        seed_items_y_rubros(db, xls_path)
        seed_factor_k_y_mano_obra(db, xlsx_path)
    finally:
        db.close()

    print("Seed finalizado exitosamente.")

if __name__ == "__main__":
    main()
