import { Group, Layer, Line, Rect } from "react-konva";
import { metersToPixels } from "@/lib/geometry";
import type { ComponenteAutomaticoResponse, PosicionCanvas } from "@/types";

function getNumber(record: PosicionCanvas | Record<string, unknown> | null | undefined, key: string): number | null {
  if (!record) return null;
  const value = record[key];
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function getSegmentCoords(pos: PosicionCanvas | null | undefined): [number, number, number, number] | null {
  const x1 = getNumber(pos, "x1");
  const y1 = getNumber(pos, "y1");
  const x2 = getNumber(pos, "x2");
  const y2 = getNumber(pos, "y2");
  if (x1 === null || y1 === null || x2 === null || y2 === null) return null;
  return [metersToPixels(x1), metersToPixels(y1), metersToPixels(x2), metersToPixels(y2)];
}

export function AutoStructureLayer({
  components,
  visible,
}: {
  components: ComponenteAutomaticoResponse[];
  visible: boolean;
}) {
  if (!visible || components.length === 0) return null;

  const foundations = components.filter(
    (item) => item.tipo === "cimiento" || item.tipo === "fundacion",
  );
  const dampProofCourses = components.filter((item) => item.tipo === "capa_aisladora");
  const beams = components.filter((item) => item.tipo === "viga");
  const columns = components.filter((item) => item.tipo === "columna");

  return (
    <Layer listening={false}>
      {/* Cimientos corridos: contorno grueso semitransparente bajo la traza de los muros */}
      {foundations.map((item) => {
        const points = getSegmentCoords(item.posicion_canvas);
        if (!points) return null;
        const widthMeters = getNumber(item.dimensiones, "ancho_m") ?? 0.3;
        const strokeWidth = Math.max(16, metersToPixels(widthMeters));
        return (
          <Group key={item.id}>
            <Line
              points={points}
              stroke="rgba(120, 113, 108, 0.24)"
              strokeWidth={strokeWidth}
              lineCap="square"
            />
            <Line
              points={points}
              stroke="rgba(87, 83, 78, 0.55)"
              strokeWidth={1.2}
              dash={[6, 4]}
            />
          </Group>
        );
      })}

      {/* Capa aisladora horizontal sobre cimiento */}
      {dampProofCourses.map((item) => {
        const points = getSegmentCoords(item.posicion_canvas);
        if (!points) return null;
        return (
          <Line
            key={item.id}
            points={points}
            stroke="#0d9488"
            strokeWidth={2}
            dash={[3, 4]}
            opacity={0.75}
          />
        );
      })}

      {/* Vigas de encadenado superior y dinteles sobre aberturas */}
      {beams.map((item) => {
        const points = getSegmentCoords(item.posicion_canvas);
        if (!points) return null;
        const isLintel = item.subtipo === "dintel";
        return (
          <Line
            key={item.id}
            points={points}
            stroke={isLintel ? "#d97706" : "#2563eb"}
            strokeWidth={isLintel ? 4 : 2.5}
            dash={isLintel ? [5, 3] : [9, 5]}
            lineCap="butt"
          />
        );
      })}

      {/* Columnas de encadenado (vértices e intermedias) */}
      {columns.map((item) => {
        const x = getNumber(item.posicion_canvas, "x");
        const y = getNumber(item.posicion_canvas, "y");
        if (x === null || y === null) return null;
        const anchoM = getNumber(item.dimensiones, "ancho_m") ?? 0.15;
        const largoM = getNumber(item.dimensiones, "largo_m") ?? anchoM;
        const w = Math.max(11, metersToPixels(anchoM));
        const h = Math.max(11, metersToPixels(largoM));
        const isIntermediate = item.subtipo === "intermedia";
        return (
          <Rect
            key={item.id}
            x={metersToPixels(x) - w / 2}
            y={metersToPixels(y) - h / 2}
            width={w}
            height={h}
            fill={isIntermediate ? "#ea580c" : "#b91c1c"}
            stroke="#ffffff"
            strokeWidth={1.5}
            cornerRadius={2}
          />
        );
      })}
    </Layer>
  );
}
