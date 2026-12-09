import { Arc, Circle, Group, Layer, Line } from "react-konva";
import type { ComponenteResponse } from "@/types";
import type { CanvasTool } from "@/stores/canvasStore";
import { getWallSegment, metersToPixels } from "@/lib/geometry";

export function WallsLayer({ components, selectedId, tool, visible, readOnly = false, onSelect, onMove, onEndpointMove }: {
  components: ComponenteResponse[];
  selectedId: string | null;
  tool: CanvasTool;
  visible: boolean;
  readOnly?: boolean;
  onSelect: (id: string) => void;
  onMove: (id: string, segment: { x1: number; y1: number; x2: number; y2: number }) => void;
  onEndpointMove: (id: string, endpoint: "start" | "end", point: { x: number; y: number }) => void;
}) {
  if (!visible) return null;
  const walls = components.filter((item) => item.tipo === "pared");
  const openings = components.filter((item) => item.tipo === "puerta" || item.tipo === "ventana");

  return (
    <Layer listening>
      {walls.map((wall) => {
        const segment = getWallSegment(wall);
        if (!segment) return null;
        const x1 = metersToPixels(segment.x1);
        const y1 = metersToPixels(segment.y1);
        const dx = metersToPixels(segment.x2 - segment.x1);
        const dy = metersToPixels(segment.y2 - segment.y1);
        const length = Math.hypot(dx, dy);
        const thickness = metersToPixels(wall.ancho ?? 0.15);
        const selected = selectedId === wall.id;
        const wallOpenings = openings.filter((opening) => opening.posicion_canvas?.muro_id === wall.id);

        return (
          <Group
            key={wall.id}
            x={x1}
            y={y1}
            draggable={!readOnly && tool === "select"}
            onClick={() => onSelect(wall.id)}
            onTap={() => onSelect(wall.id)}
            onDragEnd={(event) => {
              const nextX = event.target.x() / metersToPixels(1);
              const nextY = event.target.y() / metersToPixels(1);
              onMove(wall.id, { x1: nextX, y1: nextY, x2: nextX + dx / metersToPixels(1), y2: nextY + dy / metersToPixels(1) });
              event.target.position({ x: x1, y: y1 });
            }}
          >
            <Line points={[0, 0, dx, dy]} stroke="#173b2d" strokeWidth={thickness} lineCap="butt" hitStrokeWidth={Math.max(18, thickness + 8)} />
            {wallOpenings.map((opening) => {
              const offset = typeof opening.posicion_canvas?.offset === "number" ? opening.posicion_canvas.offset : 0;
              const width = metersToPixels(opening.ancho ?? (opening.tipo === "puerta" ? 0.9 : 1.5));
              const center = metersToPixels(offset);
              const left = Math.max(0, center - width / 2);
              const right = Math.min(length, center + width / 2);
              if (right <= left) return null;
              const ux = length ? dx / length : 1;
              const uy = length ? dy / length : 0;
              const startX = left * ux;
              const startY = left * uy;
              const endX = right * ux;
              const endY = right * uy;
              const door = opening.tipo === "puerta";
              const normalX = -uy;
              const normalY = ux;
              return (
                <Group key={opening.id} listening={false}>
                  <Line points={[startX, startY, endX, endY]} stroke="#f8faf7" strokeWidth={thickness + 4} />
                  {door ? (
                    <>
                      <Line points={[startX, startY, startX + normalX * width, startY + normalY * width]} stroke="#5b725f" strokeWidth={1.4} />
                      <Arc x={startX} y={startY} innerRadius={width} outerRadius={width} angle={90} rotation={Math.atan2(normalY, normalX) * 180 / Math.PI - 90} stroke="#748c78" strokeWidth={1} listening={false} />
                    </>
                  ) : (
                    <>
                      <Line points={[startX + normalX * thickness * 0.3, startY + normalY * thickness * 0.3, endX + normalX * thickness * 0.3, endY + normalY * thickness * 0.3]} stroke="#5d8490" strokeWidth={1.3} />
                      <Line points={[startX - normalX * thickness * 0.3, startY - normalY * thickness * 0.3, endX - normalX * thickness * 0.3, endY - normalY * thickness * 0.3]} stroke="#5d8490" strokeWidth={1.3} />
                    </>
                  )}
                </Group>
              );
            })}
            {!readOnly && selected && tool === "select" && (
              <>
                <Circle x={0} y={0} radius={6} fill="white" stroke="#177353" strokeWidth={2} draggable
                  onDragEnd={(event) => onEndpointMove(wall.id, "start", { x: (x1 + event.target.x()) / metersToPixels(1), y: (y1 + event.target.y()) / metersToPixels(1) })} />
                <Circle x={dx} y={dy} radius={6} fill="white" stroke="#177353" strokeWidth={2} draggable
                  onDragEnd={(event) => onEndpointMove(wall.id, "end", { x: (x1 + event.target.x()) / metersToPixels(1), y: (y1 + event.target.y()) / metersToPixels(1) })} />
              </>
            )}
          </Group>
        );
      })}
    </Layer>
  );
}
