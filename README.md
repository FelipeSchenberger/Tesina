# Tesina — Sistema de Cómputos Métricos, Inferencia Estructural y Presupuestos de Obra

Aplicación web full-stack para el diseño 2D en escala real (metros), inferencia automática de estructura resistente (columnas, vigas de encadenado, dinteles, cimientos corridos y capa aisladora), cálculo de cómputo métrico, lista de compras verificable para corralón, presupuesto consolidado con **Factor K** y exportación profesional a **Excel (.xlsx)** y **PDF (A4)**.

## Stack Tecnológico

- **Backend:** FastAPI, SQLAlchemy 2.0, Pydantic v2, PostgreSQL 16 (UUID), `openpyxl` (Excel 4 hojas), `reportlab` (PDF A4), Poetry.
- **Frontend:** React 19, TypeScript estricto, Vite, Tailwind CSS, `shadcn/ui`, `react-konva`, Zustand + `zundo`, TanStack Query, React Router.
- **Infraestructura:** Docker, Docker Compose, Nginx, GitHub Actions CI.

---

## 1. Levantar el stack completo con Docker (recomendado)

Con un solo comando se levantan **PostgreSQL 16**, **FastAPI** (crea tablas y ejecuta el seed inicial idempotente con catálogo CAPSF y precios de corralón) y **Frontend (Nginx)**:

```bash
docker compose up --build
```

Servicios disponibles:
- **Aplicación Web (Frontend):** http://localhost:5173
- **API Backend (Swagger / OpenAPI):** http://localhost:8000/docs
- **Healthcheck API:** http://localhost:8000/api/health
- **PostgreSQL (host):** `localhost:5433` (usuario `tesina_user`, DB `tesina`)

Para detener los servicios manteniendo los datos de PostgreSQL:
```bash
docker compose down
```

Para reiniciar también el volumen de base de datos desde cero:
```bash
docker compose down -v && docker compose up --build
```

---

## 2. Desarrollo local (sin Docker)

### Backend
```bash
cd backend
cp .env.example .env      # configurar DATABASE_URL y SECRET_KEY
source .venv/bin/activate
pip install openpyxl reportlab   # o poetry install --no-root
python scripts/seed.py --if-empty
uvicorn app.main:app --reload --port 8000
```

Para recargar únicamente el catálogo de corralón y las recetas verificables sobre una base existente sin borrar proyectos:
```bash
cd backend && source .venv/bin/activate
python scripts/seed.py --only-corralon
```

### Frontend
```bash
cd frontend
cp .env.example .env      # VITE_API_URL=http://localhost:8000
npm install
npm run dev
```

---

## 3. Verificación y Tests

### Tests Backend (unitarios + integración FastAPI + exportación Excel/PDF + vista compartida)
```bash
cd backend
.venv/bin/python -m unittest discover -s tests -v
```

### Typecheck y Build Frontend
```bash
cd frontend
npx tsc --noEmit && npm run build
```

---

## 4. Funcionalidades principales

- **Editor 2D en Konva:** dibujo de muros, ambientes, aberturas y superficies/bloques en metros reales con snap a grilla (`0,10 m`), snap a vértices (`0,20 m`), guías ortogonales, Undo/Redo (`Ctrl+Z` / `Ctrl+Y`) y capa de estructura inferida (`AutoStructureLayer`).
- **Motor estructural y cómputo:** descuento automático de aberturas, diferenciación entre muros portantes y tabiques livianos, columnas en vértices e intermedias (`> 3,0 m`), vigas, dinteles, cimientos corridos, capa aisladora horizontal y alertas técnicas (`vano_largo`, dimensiones atípicas, sin precio).
- **Catálogo de Corralón (`/corralon`) y Lista de Compras (`/proyectos/:id/materiales`):** precios centralizados por presentación comercial (bolsa, barra, caja, m³) con redondeo comercial (`ceil`) y auditoría de origen por ítem.
- **Presupuesto con Factor K (`/proyectos/:id/presupuesto`):** agrupación consolidada por rubro, Factor K automático o manual, cierre inmutable de proyecto con snapshot de precios, **descarga en Excel (.xlsx de 4 hojas)** y **PDF (A4)**.
- **Vista pública de solo lectura (`/share/:token`):** enlace compartible sin autenticación para clientes.
