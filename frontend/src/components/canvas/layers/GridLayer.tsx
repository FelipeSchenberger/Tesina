import { Layer, Line, Text } from "react-konva";
import { metersToPixels } from "@/lib/geometry";

export function GridLayer({ width, height, scale = 80 }: { width: number; height: number; scale?: number }) {
  const minorStep = metersToPixels(0.5, scale);
  const majorStep = metersToPixels(2, scale);
  const verticalLines = [];
  const horizontalLines = [];
  const labels = [];

  for (let x = 0; x <= width; x += minorStep) {
    const major = Math.round(x) % majorStep === 0;
    verticalLines.push(<Line key={`vx-${x}`} points={[x, 0, x, height]} stroke={major ? "#d9dfd8" : "#edf0ec"} strokeWidth={major ? 1.15 : 0.7} listening={false} />);
    if (major && x > 0) labels.push(<Text key={`tx-${x}`} x={x + 4} y={5} text={`${Math.round(x / scale)} m`} fontSize={10} fill="#a1a89f" listening={false} />);
  }
  for (let y = 0; y <= height; y += minorStep) {
    const major = Math.round(y) % majorStep === 0;
    horizontalLines.push(<Line key={`hy-${y}`} points={[0, y, width, y]} stroke={major ? "#d9dfd8" : "#edf0ec"} strokeWidth={major ? 1.15 : 0.7} listening={false} />);
    if (major && y > 0) labels.push(<Text key={`ty-${y}`} x={5} y={y + 3} text={`${Math.round(y / scale)} m`} fontSize={10} fill="#a1a89f" listening={false} />);
  }

  return <Layer listening={false}>{verticalLines}{horizontalLines}{labels}</Layer>;
}
