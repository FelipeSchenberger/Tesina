import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";
import { toast } from "sonner";
import { ArrowLeft, Check, Loader2, Ruler, TriangleAlert } from "lucide-react";
import { componentesApi } from "@/api/componentes";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { CanvasStage } from "@/components/canvas/CanvasStage";
import { PropertiesPanel } from "@/components/canvas/PropertiesPanel";
import { Toolbar } from "@/components/canvas/Toolbar";
import { getApiErrorMessage } from "@/lib/api-error";
import { useComponentes } from "@/hooks/useComponentes";
import { useConstrucciones } from "@/hooks/useConstrucciones";
import { useProyecto } from "@/hooks/useProyectos";
import { canvasStore } from "@/stores/canvasStore";
import type { ComponenteCreate, ComponenteResponse, ComponenteUpdate } from "@/types";

type SaveStatus = "idle" | "saving" | "saved" | "error";

const componentKey = (projectId: string, constructionId: string) =>
  ["proyectos", projectId, "construcciones", constructionId, "componentes"] as const;
const isUuid = (value: string) =>
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);

function canvasDataMatches(left: ComponenteResponse[], right: ComponenteResponse[]) {
  return (
    left.length === right.length &&
    right.every((candidate) => {
      const current = left.find((item) => item.id === candidate.id);
      if (!current) return false;
      return (
        current.tipo === candidate.tipo &&
        current.ancho === candidate.ancho &&
        current.largo === candidate.largo &&
        current.alto === candidate.alto &&
        current.item_id === candidate.item_id &&
        JSON.stringify(current.posicion_canvas) === JSON.stringify(candidate.posicion_canvas)
      );
    })
  );
}

function isEditableTarget(target: EventTarget | null) {
  if (!(target instanceof HTMLElement)) return false;
  return target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName) || target.getAttribute("role") === "combobox";
}

/** Runs a store mutation without recording it in the undo history. */
function withoutHistory(action: () => void) {
  const temporal = canvasStore.temporal.getState();
  temporal.pause();
  try {
    action();
  } finally {
    temporal.resume();
  }
}

export function CanvasPage() {
  const { proyectoId: projectParam, construccionId: constructionParam } = useParams();
  const projectId = projectParam ?? "";
  const constructionId = constructionParam ?? "";
  const queryClient = useQueryClient();
  const projectQuery = useProyecto(projectId);
  const constructionQuery = useConstrucciones(projectId);
  const componentQuery = useComponentes(projectId, constructionId);
  const components = canvasStore((state) => state.components);
  const selectedId = canvasStore((state) => state.selectedId);
  const selected = useMemo(() => components.find((item) => item.id === selectedId) ?? null, [components, selectedId]);
  const construction = constructionQuery.data?.find((item) => item.id === constructionId);

  const [status, setStatus] = useState<SaveStatus>("idle");
  const pending = useRef(0);

  // Wraps any API write to drive the top-bar status indicator.
  const track = useCallback(async <T,>(work: () => Promise<T>): Promise<T | undefined> => {
    pending.current += 1;
    setStatus("saving");
    try {
      const result = await work();
      pending.current -= 1;
      if (pending.current === 0) setStatus("saved");
      return result;
    } catch (error) {
      pending.current -= 1;
      setStatus("error");
      toast.error(getApiErrorMessage(error));
      return undefined;
    }
  }, []);

  const syncQueryCache = useCallback(() => {
    queryClient.setQueryData(componentKey(projectId, constructionId), canvasStore.getState().components);
  }, [queryClient, projectId, constructionId]);

  useEffect(() => {
    if (componentQuery.data && !canvasDataMatches(canvasStore.getState().components, componentQuery.data)) {
      withoutHistory(() => canvasStore.getState().setComponents(componentQuery.data));
      canvasStore.temporal.getState().clear();
    }
  }, [componentQuery.data]);

  // Sequential on purpose: openings reference wall ids that must already exist.
  const createComponents = useCallback(
    async (inputs: ComponenteCreate[]) => {
      for (const input of inputs) {
        const created = await track(() => componentesApi.create(projectId, constructionId, input));
        if (!created) return;
        canvasStore.getState().addComponent(created);
        canvasStore.getState().select(created.id);
      }
      syncQueryCache();
    },
    [constructionId, projectId, syncQueryCache, track],
  );

  const updateComponent = useCallback(
    async (id: string, patch: ComponenteUpdate) => {
      const previous = canvasStore.getState().components.find((item) => item.id === id);
      if (!previous) return;
      canvasStore.getState().updateLocal(id, patch as Partial<ComponenteResponse>);
      const updated = await track(() => componentesApi.update(projectId, constructionId, id, patch));
      if (!updated) {
        withoutHistory(() => canvasStore.getState().replaceComponent(id, previous));
        return;
      }
      withoutHistory(() => canvasStore.getState().replaceComponent(id, updated));
      syncQueryCache();
    },
    [constructionId, projectId, syncQueryCache, track],
  );

  const deleteComponent = useCallback(
    async (id: string) => {
      const all = canvasStore.getState().components;
      const target = all.find((item) => item.id === id);
      if (!target) return;
      // Openings are anchored to their wall: remove them together with it.
      const ids = [id, ...(target.tipo === "pared" ? all.filter((item) => item.posicion_canvas?.muro_id === id).map((item) => item.id) : [])];
      for (const removeId of ids) {
        const ok = await track(async () => {
          await componentesApi.remove(projectId, constructionId, removeId);
          return true;
        });
        if (!ok) return;
        canvasStore.getState().removeComponent(removeId);
      }
      syncQueryCache();
    },
    [constructionId, projectId, syncQueryCache, track],
  );

  // After undo/redo, push the resulting diff to the API so the server stays authoritative.
  const applyHistory = useCallback(
    async (direction: "undo" | "redo") => {
      const before = canvasStore.getState().components;
      const temporal = canvasStore.temporal.getState();
      if (direction === "undo") temporal.undo();
      else temporal.redo();
      const after = canvasStore.getState().components;
      const beforeIds = new Set(before.map((item) => item.id));
      const afterIds = new Set(after.map((item) => item.id));

      for (const item of before) {
        if (!afterIds.has(item.id)) await track(() => componentesApi.remove(projectId, constructionId, item.id));
      }
      for (const item of after) {
        const old = before.find((candidate) => candidate.id === item.id);
        if (!beforeIds.has(item.id)) {
          const { id: staleId, construccion_id: _c, total_calculado: _t, ...input } = item;
          const created = await track(() => componentesApi.create(projectId, constructionId, input));
          if (created) withoutHistory(() => canvasStore.getState().replaceComponent(staleId, created));
        } else if (old && !canvasDataMatches([old], [item])) {
          const updated = await track(() =>
            componentesApi.update(projectId, constructionId, item.id, {
              item_id: item.item_id,
              ancho: item.ancho,
              largo: item.largo,
              alto: item.alto,
              posicion_canvas: item.posicion_canvas,
            }),
          );
          if (updated) withoutHistory(() => canvasStore.getState().replaceComponent(item.id, updated));
        }
      }
      syncQueryCache();
    },
    [constructionId, projectId, syncQueryCache, track],
  );

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (isEditableTarget(event.target)) return;
      const key = event.key.toLowerCase();
      if ((event.ctrlKey || event.metaKey) && key === "z" && !event.shiftKey) {
        event.preventDefault();
        void applyHistory("undo");
      } else if ((event.ctrlKey || event.metaKey) && (key === "y" || (key === "z" && event.shiftKey))) {
        event.preventDefault();
        void applyHistory("redo");
      } else if (event.key === "Delete" || event.key === "Backspace") {
        const id = canvasStore.getState().selectedId;
        if (id) {
          event.preventDefault();
          void deleteComponent(id);
        }
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [applyHistory, deleteComponent]);

  if (!isUuid(projectId) || !isUuid(constructionId)) {
    return <p className="text-sm text-stone-500">Los identificadores del proyecto o la construcción no son válidos.</p>;
  }

  const project = projectQuery.data;
  return (
    <div className="mx-auto max-w-[1500px]">
      <Link to={`/proyectos/${projectId}`} className="inline-flex items-center gap-2 text-sm font-medium text-stone-500 transition hover:text-stone-950">
        <ArrowLeft className="size-4" /> Volver al proyecto
      </Link>
      <div className="mt-5">
        <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">Canvas 2D · unidades en metros</p>
        <h1 className="mt-2 text-3xl font-semibold tracking-tight text-stone-950">{construction?.nombre ?? "Plano de construcción"}</h1>
        <p className="mt-1.5 text-sm text-stone-500">{project?.nombre ?? "Proyecto"}</p>
      </div>

      {(projectQuery.isError || constructionQuery.isError || componentQuery.isError) && (
        <Card className="mt-6 p-4 text-sm text-rose-700">{getApiErrorMessage(projectQuery.error ?? constructionQuery.error ?? componentQuery.error)}</Card>
      )}
      <div className="mt-6 grid gap-4 xl:grid-cols-[minmax(0,1fr)_300px]">
        <Card className="overflow-hidden">
          <div className="flex items-center justify-between border-b border-stone-200 px-4 py-3 sm:px-5">
            <div className="flex items-center gap-2 text-sm font-medium"><Ruler className="size-4 text-emerald-800" /> Área de trabajo</div>
            <div className="flex items-center gap-2">
              <SaveIndicator status={status} />
              <Badge variant="outline">1 m = 80 px</Badge>
            </div>
          </div>
          <div className="flex">
            <Toolbar onUndo={() => void applyHistory("undo")} onRedo={() => void applyHistory("redo")} />
            <div className="min-w-0 flex-1">
              {componentQuery.isLoading ? (
                <div className="h-[min(68vh,720px)] min-h-[460px] animate-pulse bg-stone-100" />
              ) : (
                <CanvasStage onCreate={createComponents} onUpdate={updateComponent} />
              )}
            </div>
          </div>
        </Card>

        <aside className="grid content-start gap-4">
          <PropertiesPanel
            component={selected}
            components={components}
            onUpdate={updateComponent}
            onDelete={deleteComponent}
            saving={status === "saving"}
          />
        </aside>
      </div>
    </div>
  );
}

function SaveIndicator({ status }: { status: SaveStatus }) {
  if (status === "saving") return <span className="flex items-center gap-1.5 text-xs text-stone-500"><Loader2 className="size-3.5 animate-spin" /> Guardando…</span>;
  if (status === "saved") return <span className="flex items-center gap-1.5 text-xs text-emerald-800"><Check className="size-3.5" /> Guardado</span>;
  if (status === "error") return <span className="flex items-center gap-1.5 text-xs text-rose-700"><TriangleAlert className="size-3.5" /> Error al guardar</span>;
  return null;
}
