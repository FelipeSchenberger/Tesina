import { useCallback, useEffect, useRef, useState } from "react";
import { Layer, Line, Rect, Stage } from "react-konva";
import type Konva from "konva";
import { useStore } from "zustand";
import {
  PIXELS_PER_METER,
  createRoomComponents,
  metersToPixels,
  nearestWallProjection,
  openingPosition,
  orthogonalizePoint,
  snapCanvasPoint,
  snapPointToGrid,
  surfaceArea,
  wallLength,
  type PointMeters,
  type WallSegment,
} from "@/lib/geometry";
import { canvasStore } from "@/stores/canvasStore";
import type { ComponenteAutomaticoResponse, ComponenteCreate, ComponenteUpdate } from "@/types";
import { AutoStructureLayer } from "@/components/canvas/layers/AutoStructureLayer";
import { GridLayer } from "@/components/canvas/layers/GridLayer";
import { SurfacesLayer } from "@/components/canvas/layers/SurfacesLayer";
import { WallsLayer } from "@/components/canvas/layers/WallsLayer";
import { DimensionsLayer } from "@/components/canvas/layers/DimensionsLayer";

const DEFAULT_WALL_HEIGHT = 2.8;
const DEFAULT_WALL_THICKNESS = 0.15;
const MIN_WALL_LENGTH = 0.1;
const MIN_DRAG_SIZE = 0.3;
const DEFAULT_ROOM = { width: 4, height: 3 };
const DEFAULT_BLOCK = { width: 3, height: 3 };
const OPENING_DEFAULTS = {
  puerta: { ancho: 0.9, alto: 2.1 },
  ventana: { ancho: 1.5, alto: 1.2 },
} as const;

interface DragRect {
  start: PointMeters;
  end: PointMeters;
}

export interface CanvasStageProps {
  autoComponents?: ComponenteAutomaticoResponse[];
  readOnly?: boolean;
  onCreate: (inputs: ComponenteCreate[]) => void | Promise<void>;
  onUpdate: (id: string, patch: ComponenteUpdate) => void | Promise<void>;
}

export function CanvasStage({ autoComponents = [], readOnly = false, onCreate, onUpdate }: CanvasStageProps) {
  const components = useStore(canvasStore, (state) => state.components);
  const selectedId = useStore(canvasStore, (state) => state.selectedId);
  const tool = useStore(canvasStore, (state) => state.tool);
  const blockType = useStore(canvasStore, (state) => state.blockType);
  const openingType = useStore(canvasStore, (state) => state.openingType);
  const zoom = useStore(canvasStore, (state) => state.zoom);
  const layers = useStore(canvasStore, (state) => state.layers);
  const select = useStore(canvasStore, (state) => state.select);

  const hostRef = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ width: 1000, height: 620 });
  const [draft, setDraft] = useState<PointMeters | null>(null);
  const [cursor, setCursor] = useState<PointMeters | null>(null);
  const [angle, setAngle] = useState<0 | 90 | null>(null);
  const [magnet, setMagnet] = useState(false);
  const [dragRect, setDragRect] = useState<DragRect | null>(null);
  const [openingHover, setOpeningHover] = useState<{ wallId: string; offset: number; point: PointMeters } | null>(null);

  useEffect(() => {
    const host = hostRef.current;
    if (!host) return;
    const observer = new ResizeObserver(([entry]) => {
      setSize({ width: Math.max(320, entry.contentRect.width), height: Math.max(420, entry.contentRect.height) });
    });
    observer.observe(host);
    return () => observer.disconnect();
  }, []);

  // Reset transient drawing state when the active tool changes.
  useEffect(() => {
    setDraft(null);
    setCursor(null);
    setAngle(null);
    setMagnet(false);
    setDragRect(null);
    setOpeningHover(null);
  }, [tool]);

  // Esc cancels the current drawing chain (keyboard, ignoring text inputs).
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setDraft(null);
      setCursor(null);
      setAngle(null);
      setDragRect(null);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  const pointerMeters = useCallback((stage: Konva.Stage | null): PointMeters | null => {
    const position = stage?.getRelativePointerPosition();
    if (!position) return null;
    return { x: position.x / PIXELS_PER_METER, y: position.y / PIXELS_PER_METER };
  }, []);

  function resolveDrawPoint(raw: PointMeters, from: PointMeters | null) {
    const snapped = snapCanvasPoint(raw, components);
    if (!from) return { point: snapped.point, angle: null as 0 | 90 | null, magnet: snapped.magnet };
    const ortho = orthogonalizePoint(from, snapPointToGrid(raw));
    const orthoSnapped = snapCanvasPoint(ortho.point, components);
    // Snapping to an existing vertex wins over the orthogonal guide.
    if (snapped.magnet) return { point: snapped.point, angle: null as 0 | 90 | null, magnet: true };
    return { point: orthoSnapped.point, angle: ortho.angle as 0 | 90 | null, magnet: orthoSnapped.magnet };
  }

  function commitWall(segment: WallSegment) {
    const length = wallLength(segment);
    if (length < MIN_WALL_LENGTH) return;
    void onCreate([{ tipo: "pared", ancho: DEFAULT_WALL_THICKNESS, largo: length, alto: DEFAULT_WALL_HEIGHT, posicion_canvas: { ...segment } }]);
  }

  function handleMouseMove(event: Konva.KonvaEventObject<MouseEvent>) {
    if (readOnly) return;
    const raw = pointerMeters(event.target.getStage());
    if (!raw) return;
    if (tool === "wall") {
      const next = resolveDrawPoint(raw, draft);
      setCursor(next.point);
      setAngle(next.angle);
      setMagnet(next.magnet);
    } else if (tool === "room" || tool === "block") {
      const snapped = snapPointToGrid(raw);
      setCursor(snapped);
      if (dragRect) setDragRect({ ...dragRect, end: snapped });
    } else if (tool === "opening") {
      const hit = nearestWallProjection(raw, components);
      setOpeningHover(hit ? { wallId: hit.component.id, offset: hit.projection.offset, point: hit.projection.point } : null);
    }
  }

  function handleMouseDown(event: Konva.KonvaEventObject<MouseEvent>) {
    const stage = event.target.getStage();
    if (tool === "select" || readOnly) {
      if (event.target === stage) select(null);
      return;
    }
    if (event.evt.button === 2) return;
    const raw = pointerMeters(stage);
    if (!raw) return;
    if (tool === "room" || tool === "block") {
      const snapped = snapPointToGrid(raw);
      setDragRect({ start: snapped, end: snapped });
    }
  }

  function handleMouseUp() {
    if (readOnly || (tool !== "room" && tool !== "block") || !dragRect) return;
    const { start, end } = dragRect;
    setDragRect(null);
    const width = Math.abs(end.x - start.x);
    const height = Math.abs(end.y - start.y);
    const dragged = width >= MIN_DRAG_SIZE && height >= MIN_DRAG_SIZE;
    const left = dragged ? Math.min(start.x, end.x) : start.x;
    const top = dragged ? Math.min(start.y, end.y) : start.y;
    if (tool === "room") {
      const w = dragged ? width : DEFAULT_ROOM.width;
      const h = dragged ? height : DEFAULT_ROOM.height;
      void onCreate(createRoomComponents(left, top, left + w, top + h, components));
      return;
    }
    const w = dragged ? width : DEFAULT_BLOCK.width;
    const h = dragged ? height : DEFAULT_BLOCK.height;
    void onCreate([{ tipo: blockType, ancho: w, largo: h, posicion_canvas: { x: left, y: top, ancho: w, largo: h, rotacion: 0 } }]);
  }

  function handleClick(event: Konva.KonvaEventObject<MouseEvent>) {
    if (readOnly) return;
    if (tool === "wall") {
      if (event.evt.button !== 0) return;
      const raw = pointerMeters(event.target.getStage());
      if (!raw) return;
      const next = resolveDrawPoint(raw, draft);
      if (!draft) {
        setDraft(next.point);
        return;
      }
      commitWall({ x1: draft.x, y1: draft.y, x2: next.point.x, y2: next.point.y });
      setDraft(next.point); // chained drawing: the end becomes the next start.
    } else if (tool === "opening" && openingHover) {
      const defaults = OPENING_DEFAULTS[openingType];
      void onCreate([{ tipo: openingType, ancho: defaults.ancho, alto: defaults.alto, posicion_canvas: openingPosition(openingHover.wallId, openingHover.offset) }]);
    }
  }

  function handleContextMenu(event: Konva.KonvaEventObject<MouseEvent>) {
    event.evt.preventDefault();
    if (tool === "wall") {
      setDraft(null);
      setAngle(null);
    }
  }

  function movePosition(id: string, position: Record<string, unknown>) {
    if (readOnly) return;
    void onUpdate(id, { posicion_canvas: position });
  }

  function moveWall(id: string, segment: WallSegment) {
    if (readOnly) return;
    const snapped = snapPointToGrid({ x: segment.x1, y: segment.y1 });
    const dx = snapped.x - segment.x1;
    const dy = snapped.y - segment.y1;
    const next = { x1: snapped.x, y1: snapped.y, x2: segment.x2 + dx, y2: segment.y2 + dy };
    void onUpdate(id, { posicion_canvas: next });
  }

  function moveEndpoint(id: string, endpoint: "start" | "end", point: PointMeters) {
    if (readOnly) return;
    const wall = components.find((item) => item.id === id);
    const segment = wall?.posicion_canvas;
    if (!wall || !segment) return;
    const others = components.filter((item) => item.id !== id);
    const snapped = snapCanvasPoint(point, others).point;
    const next: Record<string, unknown> = { ...segment };
    if (endpoint === "start") Object.assign(next, { x1: snapped.x, y1: snapped.y });
    else Object.assign(next, { x2: snapped.x, y2: snapped.y });
    const length = wallLength({ x1: Number(next.x1), y1: Number(next.y1), x2: Number(next.x2), y2: Number(next.y2) });
    if (length < MIN_WALL_LENGTH) return;
    void onUpdate(id, { largo: length, posicion_canvas: next });
  }

  const previewRect = dragRect
    ? {
        x: Math.min(dragRect.start.x, dragRect.end.x),
        y: Math.min(dragRect.start.y, dragRect.end.y),
        width: Math.abs(dragRect.end.x - dragRect.start.x),
        height: Math.abs(dragRect.end.y - dragRect.start.y),
      }
    : null;
  const previewArea = previewRect ? surfaceArea({ tipo: "piso", ancho: previewRect.width, largo: previewRect.height }) : 0;

  return (
    <div ref={hostRef} data-canvas-host className="h-[min(68vh,720px)] min-h-[460px] w-full overflow-hidden bg-[#f8faf7]">
      <Stage
        width={size.width}
        height={size.height}
        scaleX={zoom}
        scaleY={zoom}
        style={{ cursor: readOnly || tool === "select" ? "default" : "crosshair" }}
        onMouseMove={handleMouseMove}
        onMouseDown={handleMouseDown}
        onMouseUp={handleMouseUp}
        onClick={handleClick}
        onContextMenu={handleContextMenu}
      >
        {layers.grid && <GridLayer width={size.width / zoom} height={size.height / zoom} />}
        <SurfacesLayer
          components={components}
          selectedId={selectedId}
          tool={tool}
          visible={layers.surfaces}
          readOnly={readOnly}
          onSelect={(id) => (readOnly || tool === "select") && select(id)}
          onMove={movePosition}
        />
        <WallsLayer
          components={components}
          selectedId={selectedId}
          tool={tool}
          visible={layers.walls}
          readOnly={readOnly}
          onSelect={(id) => (readOnly || tool === "select") && select(id)}
          onMove={moveWall}
          onEndpointMove={moveEndpoint}
        />
        <AutoStructureLayer
          components={autoComponents}
          visible={layers.autoStructure}
        />
        <DimensionsLayer components={components} visible={layers.dimensions} draft={draft} cursor={cursor} angle={angle} magnet={magnet} />
        <Layer listening={false}>
          {previewRect && previewRect.width > 0 && previewRect.height > 0 && (
            <Rect
              x={metersToPixels(previewRect.x)}
              y={metersToPixels(previewRect.y)}
              width={metersToPixels(previewRect.width)}
              height={metersToPixels(previewRect.height)}
              fill="rgba(37,128,92,.12)"
              stroke="#25805c"
              strokeWidth={1.5}
              dash={[7, 5]}
            />
          )}
          {tool === "opening" && openingHover && (
            <Line
              points={[
                metersToPixels(openingHover.point.x) - 8,
                metersToPixels(openingHover.point.y),
                metersToPixels(openingHover.point.x) + 8,
                metersToPixels(openingHover.point.y),
              ]}
              stroke="#d39231"
              strokeWidth={4}
            />
          )}
        </Layer>
      </Stage>
      <span className="sr-only">
        Plano bidimensional en metros. Herramienta activa: {tool}.
        {previewRect ? ` Vista previa ${previewRect.width.toFixed(2)} por ${previewRect.height.toFixed(2)} metros, ${previewArea.toFixed(2)} metros cuadrados.` : ""}
      </span>
    </div>
  );
}
