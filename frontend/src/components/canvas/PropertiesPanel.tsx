import { useEffect } from "react";
import { useForm, type UseFormRegisterReturn } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Box, Ruler, Trash2 } from "lucide-react";
import type { ComponenteResponse, ComponenteUpdate, PosicionCanvas } from "@/types";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useRubros } from "@/hooks/useCatalogo";
import { getWallSegment, resizeWall, surfaceArea } from "@/lib/geometry";

const propertiesSchema = z.object({
  ancho: z.coerce.number().min(0.01).optional(),
  largo: z.coerce.number().min(0.01).optional(),
  alto: z.coerce.number().min(0.01).optional(),
  offset: z.coerce.number().min(0).optional(),
  item_id: z.string().nullable(),
});
type Values = z.infer<typeof propertiesSchema>;

function patchFromValues(component: ComponenteResponse, values: Values): ComponenteUpdate {
  const patch: ComponenteUpdate = { item_id: values.item_id || null };
  const position: PosicionCanvas = { ...(component.posicion_canvas ?? {}) };
  if (component.tipo === "pared") {
    const segment = getWallSegment(component);
    if (segment && values.largo !== undefined) Object.assign(position, resizeWall(segment, values.largo));
    return { ...patch, ancho: values.ancho, largo: values.largo, alto: values.alto, posicion_canvas: position };
  }
  if (component.tipo === "puerta" || component.tipo === "ventana") {
    if (values.offset !== undefined) position.offset = values.offset;
    return { ...patch, ancho: values.ancho, alto: values.alto, posicion_canvas: position };
  }
  if (values.ancho !== undefined) position.ancho = values.ancho;
  if (values.largo !== undefined) position.largo = values.largo;
  return { ...patch, ancho: values.ancho, largo: values.largo, alto: values.alto, posicion_canvas: position };
}

export function PropertiesPanel({
  component,
  components,
  onUpdate,
  onDelete,
  saving = false,
  readOnly = false,
}: {
  component: ComponenteResponse | null;
  components: ComponenteResponse[];
  onUpdate: (id: string, patch: ComponenteUpdate) => void | Promise<void>;
  onDelete: (id: string) => void | Promise<void>;
  saving?: boolean;
  readOnly?: boolean;
}) {
  const rubrosQuery = useRubros();
  const form = useForm<Values>({
    resolver: zodResolver(propertiesSchema),
    defaultValues: { ancho: component?.ancho ?? undefined, largo: component?.largo ?? undefined, alto: component?.alto ?? undefined, offset: Number(component?.posicion_canvas?.offset ?? 0), item_id: component?.item_id ?? null },
  });

  const { reset } = form;
  useEffect(() => {
    reset({
      ancho: component?.ancho ?? undefined,
      largo: component?.largo ?? undefined,
      alto: component?.alto ?? undefined,
      offset: Number(component?.posicion_canvas?.offset ?? 0),
      item_id: component?.item_id ?? null,
    });
  }, [component?.id, reset]);

  if (!component) {
    const floorArea = components.filter((item) => item.tipo === "piso").reduce((sum, item) => sum + surfaceArea(item), 0);
    const wallArea = components.filter((item) => item.tipo === "pared").reduce((sum, item) => sum + (item.largo ?? 0) * (item.alto ?? 0), 0);
    return (
      <Card className="p-5">
        <div className="flex items-center gap-2"><Box className="size-4 text-emerald-800" /><h2 className="font-semibold">Resumen de la construcción</h2></div>
        <p className="mt-1 text-xs leading-5 text-stone-500">Seleccioná un elemento para ver y editar sus propiedades.</p>
        <div className="mt-5 grid grid-cols-2 gap-3">
          <div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Componentes</p><p className="mt-1 text-xl font-semibold">{components.length}</p></div>
          <div className="rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Área de piso</p><p className="mt-1 text-xl font-semibold">{floorArea.toFixed(2)} <span className="text-xs font-normal">m²</span></p></div>
          <div className="col-span-2 rounded-xl bg-stone-50 p-3"><p className="text-xs text-stone-500">Superficie aproximada de muros</p><p className="mt-1 text-xl font-semibold">{wallArea.toFixed(2)} <span className="text-xs font-normal">m²</span></p></div>
        </div>
      </Card>
    );
  }

  const selectedItem = rubrosQuery.data?.flatMap((rubro) => rubro.items).find((item) => item.id === component.item_id);
  const isWall = component.tipo === "pared";
  const isOpening = component.tipo === "puerta" || component.tipo === "ventana";
  const isSurface = !isWall && !isOpening;
  const itemOptions = rubrosQuery.data?.flatMap((rubro) => rubro.items.map((item) => ({ ...item, rubro: rubro.nombre }))) ?? [];

  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div><div className="flex items-center gap-2"><Ruler className="size-4 text-emerald-800" /><h2 className="font-semibold">Propiedades</h2></div><p className="mt-1 text-xs capitalize text-stone-500">{component.tipo}</p></div>
        <Badge variant="outline">{selectedItem?.codigo ?? "Sin ítem"}</Badge>
      </div>
      <form className="mt-5 grid gap-4" onSubmit={form.handleSubmit((values) => !readOnly && onUpdate(component.id, patchFromValues(component, values)))}>
        {(isWall || isSurface) && <Field label={isWall ? "Espesor · m" : "Ancho · m"} name="ancho" register={form.register("ancho")} disabled={readOnly} />}
        {(isWall || isSurface) && <Field label={isWall ? "Largo · m" : "Largo · m"} name="largo" register={form.register("largo")} disabled={readOnly} />}
        {(isWall || isOpening) && <Field label="Alto · m" name="alto" register={form.register("alto")} disabled={readOnly} />}
        {isOpening && <Field label="Offset desde inicio del muro · m" name="offset" register={form.register("offset")} disabled={readOnly} />}
        <div className="grid gap-2">
          <Label>Ítem de presupuesto</Label>
          <Select disabled={readOnly} value={form.watch("item_id") ?? "none"} onValueChange={(value) => form.setValue("item_id", value === "none" ? null : value, { shouldDirty: true })}>
            <SelectTrigger><SelectValue placeholder={rubrosQuery.isLoading ? "Cargando catálogo…" : "Seleccionar ítem"} /></SelectTrigger>
            <SelectContent>
              <SelectItem value="none">Sin ítem</SelectItem>
              {itemOptions.map((item) => <SelectItem key={item.id} value={item.id}>{item.codigo} · {item.descripcion} ({item.rubro})</SelectItem>)}
            </SelectContent>
          </Select>
        </div>
        <div className="rounded-xl bg-stone-50 px-3.5 py-3 text-sm">
          <p className="text-xs text-stone-500">Cantidad calculada</p>
          <p className="mt-1 font-semibold">{component.total_calculado === null ? "Pendiente de cálculo" : `${component.total_calculado} ${selectedItem?.unidad ?? ""}`}</p>
        </div>
        <Button type="submit" disabled={readOnly || saving || !form.formState.isDirty}>{saving ? "Guardando…" : "Guardar cambios"}</Button>
        <Button type="button" variant="outline" disabled={readOnly} onClick={() => onDelete(component.id)}><Trash2 className="size-4" /> Eliminar componente</Button>
      </form>
    </Card>
  );
}

function Field({ label, name, register, disabled = false }: { label: string; name: string; register: UseFormRegisterReturn; disabled?: boolean }) {
  return <div className="grid gap-2"><Label htmlFor={`property-${name}`}>{label}</Label><Input id={`property-${name}`} type="number" min="0" step="0.01" disabled={disabled} {...register} /></div>;
}
