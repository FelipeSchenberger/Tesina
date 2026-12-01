import { Circle, Group, Layer, Line, Text } from "react-konva";
import type { ComponenteResponse } from "@/types";
import type { PointMeters, WallSegment } from "@/lib/geometry";
import { getWallSegment, metersToPixels, wallLength } from "@/lib/geometry";

export function DimensionsLayer({ components, visible, draft, cursor, angle, magnet }: {
  components: ComponenteResponse[];
  visible: boolean;
  draft: PointMeters | null;
  cursor: PointMeters | null;
  angle: 0 | 90 | null;
  magnet: boolean;
}) {
  if (!visible) return null;
  const walls = components.flatMap((item) => {
    const segment = item.tipo === "pared" ? getWallSegment(item) : null;
    return segment ? [{ id: item.id, segment }] : [];
  });
  const activeSegment: WallSegment | null = draft && cursor ? { x1: draft.x, y1: draft.y, x2: cursor.x, y2: cursor.y } : null;
  return (
    <Layer listening={false}>
      {walls.map(({ id, segment }) => {
        const length = wallLength(segment);
        const dx = segment.x2 - segment.x1;
        const dy = segment.y2 - segment.y1;
        const normal = length ? { x: -dy / length, y: dx / length } : { x: 0, y: -1 };
        const offset = 0.3;
        const a = { x: segment.x1 + normal.x * offset, y: segment.y1 + normal.y * offset };
        const b = { x: segment.x2 + normal.x * offset, y: segment.y2 + normal.y * offset };
        const mid = { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
        const rotation = Math.atan2(dy, dx) * 180 / Math.PI;
        return (
          <Group key={id}>
            <Line points={[metersToPixels(a.x), metersToPixels(a.y), metersToPixels(b.x), metersToPixels(b.y)]} stroke="#79867c" strokeWidth={1} dash={[4, 3]} />
            <Text x={metersToPixels(mid.x) - 36} y={metersToPixels(mid.y) - 15} width={72} align="center" text={`${length.toFixed(2)} m`} fontSize={12} fontStyle="600" fill="#405046" rotation={rotation} />
          </Group>
        );
      })}
      {activeSegment && (
        <>
          <Line points={[metersToPixels(activeSegment.x1), metersToPixels(activeSegment.y1), metersToPixels(activeSegment.x2), metersToPixels(activeSegment.y2)]} stroke="#25805c" strokeWidth={2} dash={[7, 5]} />
          <Text x={metersToPixels((activeSegment.x1 + activeSegment.x2) / 2) + 8} y={metersToPixels((activeSegment.y1 + activeSegment.y2) / 2) - 20} text={`${wallLength(activeSegment).toFixed(2)} m`} fontSize={12} fill="#17644b" />
          {angle !== null && <Text x={metersToPixels(cursor!.x) + 12} y={metersToPixels(cursor!.y) + 12} text={`${angle}°`} fontSize={11} fill="#17644b" />}
        </>
      )}
      {cursor && magnet && <Circle x={metersToPixels(cursor.x)} y={metersToPixels(cursor.y)} radius={8} stroke="#d39231" strokeWidth={2} fill="rgba(255,255,255,.3)" />}
    </Layer>
  );
}
