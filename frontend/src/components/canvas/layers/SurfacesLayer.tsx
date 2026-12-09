import { Group, Layer, Line, Rect, Text } from "react-konva";
import type { ComponenteResponse } from "@/types";
import type { CanvasTool } from "@/stores/canvasStore";
import { metersToPixels, surfaceArea } from "@/lib/geometry";

const fillByType: Record<string, string> = {
  piso: "rgba(105, 142, 116, .28)",
  techo: "rgba(116, 130, 151, .28)",
  escalera: "rgba(191, 156, 91, .28)",
  baño: "rgba(91, 153, 163, .25)",
  cocina: "rgba(91, 153, 163, .25)",
  pileta: "rgba(71, 159, 197, .28)",
  garage: "rgba(145, 132, 117, .25)",
  quincho: "rgba(169, 137, 105, .25)",
};

function numeric(position: Record<string, unknown> | null | undefined, key: string, fallback = 0) {
  const value = position?.[key];
  return typeof value === "number" && Number.isFinite(value) ? value : fallback;
}

export function SurfacesLayer({ components, selectedId, tool, visible, readOnly = false, onSelect, onMove }: {
  components: ComponenteResponse[];
  selectedId: string | null;
  tool: CanvasTool;
  visible: boolean;
  readOnly?: boolean;
  onSelect: (id: string) => void;
  onMove: (id: string, position: Record<string, unknown>) => void;
}) {
  if (!visible) return null;
  const surfaces = components.filter((item) => item.tipo !== "pared" && item.tipo !== "puerta" && item.tipo !== "ventana");

  return (
    <Layer listening={tool === "select"}>
      {surfaces.map((item) => {
        const position = item.posicion_canvas;
        const x = metersToPixels(numeric(position, "x"));
        const y = metersToPixels(numeric(position, "y"));
        const width = metersToPixels(numeric(position, "ancho", item.ancho ?? 2));
        const height = metersToPixels(numeric(position, "largo", item.largo ?? 2));
        const rotation = numeric(position, "rotacion");
        const selected = selectedId === item.id;
        const type = item.tipo.toLocaleLowerCase("es-AR");
        const fill = fillByType[type] ?? "rgba(121, 132, 110, .23)";
        const area = surfaceArea(item);
        return (
          <Group
            key={item.id}
            x={x}
            y={y}
            rotation={rotation}
            draggable={!readOnly && tool === "select"}
            onClick={() => onSelect(item.id)}
            onTap={() => onSelect(item.id)}
            onDragEnd={(event) => onMove(item.id, { ...position, x: event.target.x() / metersToPixels(1), y: event.target.y() / metersToPixels(1) })}
          >
            <Rect width={width} height={height} fill={fill} stroke={selected ? "#17644b" : "#74917b"} strokeWidth={selected ? 2.5 : 1.25} />
            {type === "techo" && (
              <Group clipX={0} clipY={0} clipWidth={width} clipHeight={height} listening={false}>
                {Array.from({ length: Math.ceil((width + height) / 18) }, (_, index) => {
                  const start = index * 18 - height;
                  return <Line key={`hatch-${index}`} points={[start, height, start + height, 0]} stroke="#75879a" strokeWidth={1} opacity={0.55} />;
                })}
              </Group>
            )}
            {type === "pileta" && <Rect x={7} y={7} width={Math.max(0, width - 14)} height={Math.max(0, height - 14)} stroke="#3988a2" strokeWidth={1.2} />}
            {type === "escalera" && Array.from({ length: 5 }, (_, index) => {
              const px = ((index + 1) * width) / 6;
              return <Line key={`step-${index}`} points={[px, 0, px, height]} stroke="#a88755" strokeWidth={1} />;
            })}
            <Text
              text={`${item.tipo} · ${area.toFixed(2)} m²`}
              x={6}
              y={6}
              width={Math.max(80, width - 12)}
              fontSize={12}
              fontStyle="600"
              fill="#34433b"
              listening={false}
            />
          </Group>
        );
      })}
    </Layer>
  );
}
