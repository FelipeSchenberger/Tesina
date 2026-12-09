import { useStore } from "zustand";
import { Box, DoorOpen, MousePointer2, Redo2, Ruler, Square, Undo2, BrickWall, ZoomIn, ZoomOut } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { canvasStore, type BlockType, type CanvasLayerVisibility, type CanvasTool, type OpeningType } from "@/stores/canvasStore";
import { cn } from "@/lib/utils";

const tools: { id: CanvasTool; label: string; icon: typeof MousePointer2 }[] = [
  { id: "select", label: "Seleccionar", icon: MousePointer2 },
  { id: "wall", label: "Muro", icon: BrickWall },
  { id: "room", label: "Ambiente", icon: Square },
  { id: "opening", label: "Abertura", icon: DoorOpen },
  { id: "block", label: "Superficie / bloque", icon: Box },
];

const blockOptions: { value: BlockType; label: string }[] = [
  { value: "piso", label: "Piso / contrapiso" },
  { value: "techo", label: "Techo / losa" },
  { value: "escalera", label: "Escalera" },
  { value: "baño", label: "Baño" },
  { value: "cocina", label: "Cocina" },
  { value: "pileta", label: "Pileta" },
  { value: "garage", label: "Garage" },
  { value: "quincho", label: "Quincho" },
];

const layerOptions: { id: keyof CanvasLayerVisibility; label: string }[] = [
  { id: "grid", label: "Grilla" },
  { id: "surfaces", label: "Superficies/Techos" },
  { id: "walls", label: "Muros" },
  { id: "autoStructure", label: "Estructura inferida" },
  { id: "dimensions", label: "Cotas" },
];

export function Toolbar({
  onUndo,
  onRedo,
  readOnly = false,
}: {
  onUndo: () => void;
  onRedo: () => void;
  readOnly?: boolean;
}) {
  const tool = useStore(canvasStore, (state) => state.tool);
  const blockType = useStore(canvasStore, (state) => state.blockType);
  const openingType = useStore(canvasStore, (state) => state.openingType);
  const setTool = useStore(canvasStore, (state) => state.setTool);
  const setBlockType = useStore(canvasStore, (state) => state.setBlockType);
  const setOpeningType = useStore(canvasStore, (state) => state.setOpeningType);
  const zoom = useStore(canvasStore, (state) => state.zoom);
  const setZoom = useStore(canvasStore, (state) => state.setZoom);
  const resetZoom = useStore(canvasStore, (state) => state.resetZoom);
  const layers = useStore(canvasStore, (state) => state.layers);
  const toggleLayer = useStore(canvasStore, (state) => state.toggleLayer);

  return (
    <aside className="flex shrink-0 flex-col gap-2 border-r border-stone-200 bg-white p-3">
      <p className="mb-1 px-1 text-[10px] font-bold uppercase tracking-[0.15em] text-stone-400">Herramientas</p>
      {tools.map(({ id, label, icon: Icon }) => (
        <Button
          key={id}
          variant="ghost"
          size="sm"
          disabled={readOnly && id !== "select"}
          className={cn("h-10 justify-start px-2.5 text-stone-600", tool === id && "bg-emerald-950 text-white hover:bg-emerald-900 hover:text-white")}
          onClick={() => setTool(id)}
          title={label}
        >
          <Icon className="size-4 shrink-0" /><span className="hidden 2xl:inline">{label}</span>
        </Button>
      ))}
      {tool === "opening" && !readOnly && (
        <Select value={openingType} onValueChange={(value) => setOpeningType(value as OpeningType)}>
          <SelectTrigger className="mt-1 h-9 px-2 text-xs"><SelectValue /></SelectTrigger>
          <SelectContent>
            <SelectItem value="puerta">Puerta</SelectItem>
            <SelectItem value="ventana">Ventana</SelectItem>
          </SelectContent>
        </Select>
      )}
      {tool === "block" && !readOnly && (
        <Select value={blockType} onValueChange={(value) => setBlockType(value as BlockType)}>
          <SelectTrigger className="mt-1 h-9 px-2 text-xs"><SelectValue /></SelectTrigger>
          <SelectContent>{blockOptions.map((option) => <SelectItem key={option.value} value={option.value}>{option.label}</SelectItem>)}</SelectContent>
        </Select>
      )}
      <div className="my-2 border-t border-stone-100" />
      <div className="grid grid-cols-2 gap-1">
        <Button variant="outline" size="sm" className="px-2" disabled={readOnly} onClick={onUndo} title="Deshacer (Ctrl+Z)"><Undo2 className="size-4" /></Button>
        <Button variant="outline" size="sm" className="px-2" disabled={readOnly} onClick={onRedo} title="Rehacer (Ctrl+Y)"><Redo2 className="size-4" /></Button>
        <Button variant="outline" size="sm" className="px-2" onClick={() => setZoom(zoom - 0.2)} title="Alejar"><ZoomOut className="size-4" /></Button>
        <Button variant="outline" size="sm" className="px-2" onClick={() => setZoom(zoom + 0.2)} title="Acercar"><ZoomIn className="size-4" /></Button>
      </div>
      <Button variant="ghost" size="sm" className="h-8 text-xs text-stone-600" onClick={resetZoom}>{Math.round(zoom * 100)}% · Restablecer</Button>
      <div className="my-2 border-t border-stone-100" />
      <p className="px-1 text-[10px] font-bold uppercase tracking-[0.15em] text-stone-400">Capas</p>
      {layerOptions.map(({ id, label }) => (
        <label key={id} className="flex cursor-pointer items-center gap-2 px-1 text-xs text-stone-600">
          <input type="checkbox" checked={layers[id]} onChange={() => toggleLayer(id)} className="size-3.5 accent-emerald-800" />
          <span>{label}</span>
        </label>
      ))}
      <div className="my-2 border-t border-stone-100" />
      <div className="px-1 text-[10px] leading-4 text-stone-400"><Ruler className="mb-1 size-3.5" />Todas las medidas están en metros.</div>
    </aside>
  );
}
