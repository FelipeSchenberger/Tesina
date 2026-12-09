import { create } from "zustand";
import { temporal } from "zundo";
import type { ComponenteResponse } from "@/types";

export type CanvasTool = "select" | "wall" | "room" | "opening" | "block";
export type BlockType = "piso" | "techo" | "escalera" | "baño" | "cocina" | "pileta" | "garage" | "quincho";
export type OpeningType = "puerta" | "ventana";

export interface CanvasLayerVisibility {
  grid: boolean;
  surfaces: boolean;
  walls: boolean;
  autoStructure: boolean;
  dimensions: boolean;
}

interface CanvasState {
  components: ComponenteResponse[];
  selectedId: string | null;
  tool: CanvasTool;
  blockType: BlockType;
  openingType: OpeningType;
  zoom: number;
  layers: CanvasLayerVisibility;
  setComponents: (components: ComponenteResponse[]) => void;
  syncComponents: (components: ComponenteResponse[]) => void;
  addComponent: (component: ComponenteResponse) => void;
  updateLocal: (id: string, update: Partial<ComponenteResponse>) => void;
  replaceComponent: (id: string, component: ComponenteResponse) => void;
  select: (id: string | null) => void;
  removeComponent: (id: string) => void;
  setTool: (tool: CanvasTool) => void;
  setBlockType: (type: BlockType) => void;
  setOpeningType: (type: OpeningType) => void;
  setZoom: (zoom: number) => void;
  resetZoom: () => void;
  toggleLayer: (layer: keyof CanvasLayerVisibility) => void;
}

export const canvasStore = create<CanvasState>()(
  temporal((set) => ({
    components: [],
    selectedId: null,
    tool: "select",
    blockType: "piso",
    openingType: "puerta",
    zoom: 1,
    layers: { grid: true, surfaces: true, walls: true, autoStructure: true, dimensions: true },
    setComponents: (components) => set({ components, selectedId: null }),
    syncComponents: (components) =>
      set((state) => ({
        components,
        selectedId:
          state.selectedId && components.some((item) => item.id === state.selectedId)
            ? state.selectedId
            : null,
      })),
    addComponent: (component) => set((state) => ({ components: [...state.components, component] })),
    updateLocal: (id, update) =>
      set((state) => ({
        components: state.components.map((item) =>
          item.id === id ? { ...item, ...update } : item,
        ),
      })),
    replaceComponent: (id, component) =>
      set((state) => ({ components: state.components.map((item) => (item.id === id ? component : item)) })),
    select: (selectedId) => set({ selectedId }),
    removeComponent: (id) =>
      set((state) => ({ components: state.components.filter((item) => item.id !== id), selectedId: null })),
    setTool: (tool) => set({ tool }),
    setBlockType: (blockType) => set({ blockType }),
    setOpeningType: (openingType) => set({ openingType }),
    setZoom: (zoom) => set({ zoom: Math.max(0.4, Math.min(2.5, zoom)) }),
    resetZoom: () => set({ zoom: 1 }),
    toggleLayer: (layer) => set((state) => ({ layers: { ...state.layers, [layer]: !state.layers[layer] } })),
  }), { limit: 50, partialize: (state) => ({ components: state.components }) }),
);
