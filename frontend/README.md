# Frontend — Tesina

Aplicación web en React 19 + TypeScript, con Vite, Tailwind CSS v4, React Router, TanStack Query, Zustand, React Hook Form, Zod y Konva.

## Desarrollo local

```bash
cp .env.example .env
npm install
npm run dev
```

Vite queda disponible en `http://localhost:5173`; `VITE_API_URL` apunta por defecto a `http://localhost:8000`.

## Estructura

- `src/api/`: llamadas Axios para autenticación, proyectos, construcciones y componentes.
- `src/components/`: layout, formularios, piezas UI y canvas Konva.
- `src/hooks/`: queries y mutations de TanStack Query.
- `src/lib/`: cliente API, utilidades y conversiones geométricas.
- `src/pages/`: acceso, panel, detalle y canvas.
- `src/stores/`: sesión y estado temporal del canvas con zundo.

## Integración pendiente del backend

- El frontend ahora consume IDs como UUID, `/api/me`, Factor K y catálogo de rubros/ítems.
- El backend debe estar iniciado con sus routers habilitados para que esas llamadas respondan.
- Undo/Redo usa el historial temporal de Zustand en la sesión actual; sincronizar viajes del historial con el CRUD remoto queda pendiente.

Los endpoints frontend siguen las rutas y los campos de los schemas Pydantic. No se agregó React Flow; el canvas usa `react-konva` y guarda posiciones en metros (`posicion_canvas.x/y`).
