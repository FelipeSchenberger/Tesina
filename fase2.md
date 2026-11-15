# Fase 1 y 2 — Modelos SQLAlchemy y carga inicial de datos

## Contexto del proyecto
Estoy construyendo una app web de presupuestos de construcción residencial en Argentina.
Stack: React + TypeScript (frontend), Python + FastAPI + SQLAlchemy (backend), PostgreSQL (BD), Poetry como gestor de dependencias.
El proyecto ya está iniciado con Poetry y PostgreSQL levantado con Docker.

---

## Lo que necesito construir en esta sesión

### Paso 1 — Modelos SQLAlchemy
Crear todos los modelos de la base de datos usando SQLAlchemy ORM.

### Paso 2 — Script de carga inicial (seed)
Un script Python que lea los datos de las planillas del CAPSF y los inserte en la BD.

---

## Modelos a crear

### Tablas de referencia (datos del CAPSF, no cambian por proyecto)

```
RUBRO
- id: UUID PK
- codigo: str (ej: "1", "2", "3")
- nombre: str (ej: "TRABAJOS PRELIMINARES")
- orden: int
- porcentaje_referencia: float (porcentaje de incidencia sobre el total, viene de Planilla_Rubros)

ITEM_PRESUPUESTO
- id: UUID PK
- rubro_id: UUID FK → RUBRO
- codigo: str (ej: "1.01", "3.08", "4.05")
- descripcion: str
- unidad: str (m2, m3, ml, gl, etc.)
- costo_unitario_referencia: float (precio CAPSF actualizado)
- fecha_precio: date
- sistema_constructivo: str (default: "mamposteria", también: "steel_frame", "durlock")

INSUMO_ITEM
- id: UUID PK
- item_id: UUID FK → ITEM_PRESUPUESTO
- tipo: str ("material", "mano_de_obra", "equipo")
- descripcion: str
- unidad: str
- rendimiento: float (cantidad por unidad del ítem)
- precio_unitario: float

MANO_DE_OBRA
- id: UUID PK
- categoria: str ("Oficial", "Ayudante", "Oficial Especializado")
- precio_hora: float
- fecha_actualizacion: date
```

### Tablas de proyecto (datos del usuario)

```
USUARIO
- id: UUID PK
- nombre: str
- email: str (único)
- password_hash: str
- created_at: timestamp

PROYECTO
- id: UUID PK
- usuario_id: UUID FK → USUARIO
- nombre: str
- ubicacion: str
- estado: str ("activo", "cerrado")
- share_token: str (único, generado al compartir)
- created_at: timestamp
- updated_at: timestamp

FACTOR_K_PROYECTO
- id: UUID PK
- proyecto_id: UUID FK → PROYECTO (único por proyecto)
- gastos_generales_pct: float (default: 0.13)
- beneficio_pct: float (default: 0.10)
- gastos_financieros_pct: float (default: 0.03)
- gastos_impositivos_pct: float (default: 0.21)
- factor_k_calculado: float (se recalcula automáticamente)
- updated_at: timestamp

CONSTRUCCION
- id: UUID PK
- proyecto_id: UUID FK → PROYECTO
- nombre: str
- tipo: str ("vivienda", "garaje", "quincho", "galpon", "pileta", "otro")

COMPONENTE
- id: UUID PK
- construccion_id: UUID FK → CONSTRUCCION
- item_id: UUID FK → ITEM_PRESUPUESTO
- tipo: str ("pared", "piso", "losa", "abertura", "escalera", "instalacion")
- sistema_constructivo: str ("mamposteria", "steel_frame", "durlock")
- ancho: float (nullable)
- largo: float (nullable)
- alto: float (nullable)
- total_calculado: float (resultado de ancho×largo×alto o la fórmula que corresponda)
- posicion_canvas: JSON (coordenadas x, y en el canvas)
- created_at: timestamp

COMPONENTE_AUTOMATICO
- id: UUID PK
- construccion_id: UUID FK → CONSTRUCCION
- tipo: str ("columna", "viga", "cimiento")
- cantidad: float
- dimensiones: JSON

COMPONENTE_MATERIAL
- id: UUID PK
- componente_id: UUID FK → COMPONENTE
- insumo_id: UUID FK → INSUMO_ITEM
- cantidad_calculada: float
- precio_snapshot: float (null mientras proyecto activo, se llena al cerrar/exportar)

EXPORTACION
- id: UUID PK
- proyecto_id: UUID FK → PROYECTO
- tipo: str ("pdf", "excel")
- precios_snapshot: JSON
- factor_k_snapshot: float
- fecha: timestamp

ADVERTENCIA
- id: UUID PK
- proyecto_id: UUID FK → PROYECTO
- tipo: str ("imprevistos", "vano_largo", "fuera_de_rango")
- mensaje: str
- created_at: timestamp
```

---

## Fórmula del Factor K (para FACTOR_K_PROYECTO)

```
subtotal_1 = costo_directo × (1 + gastos_generales_pct)
subtotal_2 = subtotal_1 × (1 + beneficio_pct)
subtotal_3 = subtotal_2 × (1 + gastos_financieros_pct)
factor_k   = subtotal_3 × (1 + gastos_impositivos_pct) / costo_directo
```

Valores de referencia CAPSF (precargados pero editables por proyecto):
- Gastos generales: 13%
- Beneficio: 10%
- Gastos financieros: 3%
- Gastos impositivos: 21%
- Factor K resultante: 1.54132

---

## Datos disponibles para el seed (Paso 2)

### Planilla_Items_Ene2026.xls — hoja "Items"
Estructura real del archivo:
- Fila 7-8: encabezados (NRO.RUB, ITEM, DESCRIPCION DE LOS TRABAJOS, UN.ME., COSTO UNITARIO)
- Datos desde fila 9 en adelante
- Los rubros aparecen como filas con número entero en columna ITEM y sin costo unitario
- Los ítems tienen código decimal (1.01, 1.02, 3.08, etc.) y costo unitario

Rubros identificados:
1. TRABAJOS PRELIMINARES
2. MOVIMIENTO DE TIERRA
3. ESTRUCTURAS H° A°
4. MAMPOSTERIAS
5. CAPAS AISLADORAS
6. CUBIERTA
7. REVOQUES
8. CONTRAPISOS
9. CIELORRASOS
10. REVESTIMIENTOS
11. PISOS
12. ZÓCALOS
13. CARPINTERIAS
14. VIDRIOS
15. PINTURAS
16. INSTALACIONES ELECTRICAS
17. INSTALACIONES SANITARIAS
18. INSTALACIONES DE GAS
19. EQUIPAMIENTO
20. VARIOS

Ejemplo de ítems:
- 1.01 | Limpieza terreno / obra | m2 | 2843.94
- 3.08 | Columna de HºA° | m3 | (precio en planilla)
- 4.04 | Ladrillos cerámicos huecos; e=8cm | m2 | (precio en planilla)
- 4.05 | Ladrillos cerámicos huecos; e=12cm | m2 | (precio en planilla)

### DO1_ECHEVERRIA.xlsx — hoja "FACTOR K"
Estructura real:
- Fila 1: ANALISIS FACTOR K
- Filas 2-9: componentes con descripción, valor calculado, porcentaje base
- Valor final Factor K: 1.54132

### Valores de mano de obra (del DO1_BERTOLDI_ECHEVERRIA analizado previamente)
- Oficial: $7,436.55 / hora
- Ayudante: $6,294.13 / hora

---

## Lo que necesito exactamente

### 1. Archivo `models.py`
Todos los modelos SQLAlchemy con:
- UUIDs como PK generados automáticamente
- Relaciones definidas con `relationship()`
- `__tablename__` explícito en snake_case
- Timestamps con `server_default=func.now()` donde corresponda

### 2. Archivo `database.py`
Configuración de conexión a PostgreSQL con:
- URL leída desde variable de entorno `DATABASE_URL`
- SessionLocal y engine exportados
- Función `get_db()` para inyección en FastAPI

### 3. Archivo `seed.py`
Script que:
- Lee `Planilla_Items_Ene2026.xls` con pandas y carga rubros e ítems
- Lee `DO1_ECHEVERRIA.xlsx` y carga los componentes del Factor K como valores de referencia
- Carga las categorías de mano de obra con precios base
- Es idempotente (no duplica si se corre dos veces)
- Muestra en consola cuántos registros insertó

### 4. `main.py` mínimo
FastAPI app con:
- `create_all()` al iniciar (sin Alembic por ahora)
- Un endpoint GET `/health` que devuelva status ok
- Un endpoint GET `/rubros` que devuelva todos los rubros cargados (para verificar que el seed funcionó)

---

## Estructura de carpetas esperada
```
backend/
  app/
    models.py
    database.py
    main.py
  scripts/
    seed.py
  pyproject.toml
  .env (DATABASE_URL=postgresql://usuario:password@localhost:5432/presupuestos)
```

---

## Criterio de calidad
- Código limpio y con comentarios donde la lógica no sea obvia
- El seed debe poder correrse con `poetry run python scripts/seed.py`
- Los modelos deben coincidir exactamente con las tablas definidas arriba
- No usar `string` para UUIDs, usar el tipo UUID nativo de SQLAlchemy