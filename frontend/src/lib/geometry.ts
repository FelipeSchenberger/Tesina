import type { ComponenteCreate, ComponenteResponse, PosicionCanvas } from "@/types";

export const PIXELS_PER_METER = 80;
export const GRID_SNAP_METERS = 0.1;
export const VERTEX_SNAP_METERS = 0.2;
export const SHARED_WALL_TOLERANCE_METERS = 0.1;

export interface PointMeters {
  x: number;
  y: number;
}

export interface WallSegment {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface WallProjection {
  point: PointMeters;
  offset: number;
  distance: number;
  ratio: number;
}

export function metersToPixels(meters: number, scale = PIXELS_PER_METER) {
  return meters * scale;
}

export function pixelsToMeters(pixels: number, scale = PIXELS_PER_METER) {
  return pixels / scale;
}

export function snapMeters(value: number, step = 0.1) {
  return Math.round(value / step) * step;
}

export function canvasPositionFromPixels(x: number, y: number, scale = PIXELS_PER_METER): PointMeters {
  return { x: snapMeters(pixelsToMeters(x, scale)), y: snapMeters(pixelsToMeters(y, scale)) };
}

export function distanceMeters(a: PointMeters, b: PointMeters) {
  return Math.hypot(b.x - a.x, b.y - a.y);
}

export function getWallSegment(component: Pick<ComponenteResponse, "tipo" | "posicion_canvas">): WallSegment | null {
  const position = component.posicion_canvas;
  if (!position || typeof position.x1 !== "number" || typeof position.y1 !== "number" || typeof position.x2 !== "number" || typeof position.y2 !== "number") return null;
  return { x1: position.x1, y1: position.y1, x2: position.x2, y2: position.y2 };
}

export function wallLength(segment: WallSegment) {
  return Math.hypot(segment.x2 - segment.x1, segment.y2 - segment.y1);
}

export function resizeWall(segment: WallSegment, length: number): WallSegment {
  const currentLength = wallLength(segment);
  if (currentLength === 0) return { ...segment, x2: segment.x1 + Math.max(0, length), y2: segment.y1 };
  const ratio = Math.max(0, length) / currentLength;
  return { ...segment, x2: segment.x1 + (segment.x2 - segment.x1) * ratio, y2: segment.y1 + (segment.y2 - segment.y1) * ratio };
}

export function projectPointToSegment(point: PointMeters, segment: WallSegment): WallProjection {
  const dx = segment.x2 - segment.x1;
  const dy = segment.y2 - segment.y1;
  const lengthSquared = dx * dx + dy * dy;
  const ratio = lengthSquared === 0 ? 0 : Math.max(0, Math.min(1, ((point.x - segment.x1) * dx + (point.y - segment.y1) * dy) / lengthSquared));
  const projected = { x: segment.x1 + ratio * dx, y: segment.y1 + ratio * dy };
  return { point: projected, offset: ratio * Math.sqrt(lengthSquared), distance: distanceMeters(point, projected), ratio };
}

export function snapPointToGrid(point: PointMeters, step = GRID_SNAP_METERS): PointMeters {
  return { x: snapMeters(point.x, step), y: snapMeters(point.y, step) };
}

export function collectWallVertices(components: ComponenteResponse[]): PointMeters[] {
  return components.flatMap((component) => {
    const segment = getWallSegment(component);
    return segment ? [{ x: segment.x1, y: segment.y1 }, { x: segment.x2, y: segment.y2 }] : [];
  });
}

export function snapPointToVertices(point: PointMeters, vertices: PointMeters[], tolerance = VERTEX_SNAP_METERS): PointMeters {
  let nearest: PointMeters | undefined;
  let nearestDistance = tolerance;
  for (const vertex of vertices) {
    const distance = distanceMeters(point, vertex);
    if (distance <= nearestDistance) {
      nearest = vertex;
      nearestDistance = distance;
    }
  }
  return nearest ? { ...nearest } : point;
}

export function snapCanvasPoint(point: PointMeters, components: ComponenteResponse[]): { point: PointMeters; magnet: boolean } {
  const gridPoint = snapPointToGrid(point);
  const snapped = snapPointToVertices(gridPoint, collectWallVertices(components));
  return { point: snapped, magnet: distanceMeters(gridPoint, snapped) > 0.0001 };
}

export function orthogonalizePoint(start: PointMeters, point: PointMeters): { point: PointMeters; angle: 0 | 90 } {
  const dx = point.x - start.x;
  const dy = point.y - start.y;
  if (Math.abs(dx) >= Math.abs(dy)) return { point: { x: point.x, y: start.y }, angle: 0 };
  return { point: { x: start.x, y: point.y }, angle: 90 };
}

export function areSameWall(a: WallSegment, b: WallSegment, tolerance = SHARED_WALL_TOLERANCE_METERS) {
  const sameDirection = distanceMeters({ x: a.x1, y: a.y1 }, { x: b.x1, y: b.y1 }) <= tolerance
    && distanceMeters({ x: a.x2, y: a.y2 }, { x: b.x2, y: b.y2 }) <= tolerance;
  const reverseDirection = distanceMeters({ x: a.x1, y: a.y1 }, { x: b.x2, y: b.y2 }) <= tolerance
    && distanceMeters({ x: a.x2, y: a.y2 }, { x: b.x1, y: b.y1 }) <= tolerance;
  return sameDirection || reverseDirection;
}

export function nearestWallProjection(point: PointMeters, components: ComponenteResponse[], maxDistance = 0.35) {
  let nearest: { component: ComponenteResponse; projection: WallProjection } | undefined;
  for (const component of components) {
    if (component.tipo !== "pared") continue;
    const segment = getWallSegment(component);
    if (!segment) continue;
    const projection = projectPointToSegment(point, segment);
    if (projection.distance <= maxDistance && (!nearest || projection.distance < nearest.projection.distance)) {
      nearest = { component, projection };
    }
  }
  return nearest;
}

export function openingPosition(wallId: string, offset: number): PosicionCanvas {
  return { muro_id: wallId, offset: Math.max(0, offset) };
}

export function createRoomComponents(x1: number, y1: number, x2: number, y2: number, existing: ComponenteResponse[]): ComponenteCreate[] {
  const left = Math.min(x1, x2);
  const right = Math.max(x1, x2);
  const top = Math.min(y1, y2);
  const bottom = Math.max(y1, y2);
  const corners = [
    { x1: left, y1: top, x2: right, y2: top },
    { x1: right, y1: top, x2: right, y2: bottom },
    { x1: right, y1: bottom, x2: left, y2: bottom },
    { x1: left, y1: bottom, x2: left, y2: top },
  ];
  const existingWalls = existing.flatMap((component) => {
    const segment = getWallSegment(component);
    return component.tipo === "pared" && segment ? [segment] : [];
  });
  const walls: ComponenteCreate[] = corners
    .filter((segment) => !existingWalls.some((wall) => areSameWall(segment, wall)))
    .map((segment) => ({
      tipo: "pared",
      ancho: 0.15,
      largo: wallLength(segment),
      alto: 2.8,
      posicion_canvas: segment,
    }));
  const floor: ComponenteCreate = {
    tipo: "piso",
    ancho: right - left,
    largo: bottom - top,
    posicion_canvas: { x: left, y: top, ancho: right - left, largo: bottom - top, rotacion: 0 },
  };
  return [...walls, floor];
}

export function surfaceArea(component: Pick<ComponenteResponse, "tipo" | "ancho" | "largo">) {
  if (!["piso", "techo", "escalera", "baño", "cocina", "pileta", "garage", "quincho"].includes(component.tipo)) return 0;
  return Math.max(0, component.ancho ?? 0) * Math.max(0, component.largo ?? 0);
}
