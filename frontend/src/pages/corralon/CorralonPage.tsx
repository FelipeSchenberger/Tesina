import { useMemo, useState } from "react";
import { toast } from "sonner";
import { Check, Loader2, Pencil, Search, Store, X } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useProductosCorralon, useUpdateProductoCorralon } from "@/hooks/useCalculo";
import { getApiErrorMessage } from "@/lib/api-error";
import { formatCurrency, formatDate, formatNumber } from "@/lib/utils";
import type { ProductoCorralonResponse } from "@/types";

type CategoryFilter = "all" | "material" | "mano_de_obra" | "equipo";

interface EditDraft {
  precio_presentacion: string;
  presentacion_comercial: string;
  cantidad_por_presentacion: string;
  proveedor: string;
}

export function CorralonPage() {
  const [category, setCategory] = useState<CategoryFilter>("all");
  const [search, setSearch] = useState("");
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draft, setDraft] = useState<EditDraft | null>(null);

  const productsQuery = useProductosCorralon();
  const updateMutation = useUpdateProductoCorralon();

  const filtered = useMemo(() => {
    const list = productsQuery.data ?? [];
    const term = search.trim().toLocaleLowerCase("es-AR");
    return list.filter((item) => {
      if (category !== "all" && item.categoria !== category) return false;
      if (!term) return true;
      const haystack = `${item.codigo} ${item.nombre} ${item.presentacion_comercial} ${item.proveedor ?? ""}`.toLocaleLowerCase("es-AR");
      return haystack.includes(term);
    });
  }, [category, productsQuery.data, search]);

  function startEdit(product: ProductoCorralonResponse) {
    setEditingId(product.id);
    setDraft({
      precio_presentacion: String(product.precio_presentacion),
      presentacion_comercial: product.presentacion_comercial,
      cantidad_por_presentacion: String(product.cantidad_por_presentacion),
      proveedor: product.proveedor ?? "",
    });
  }

  function cancelEdit() {
    setEditingId(null);
    setDraft(null);
  }

  async function saveEdit(product: ProductoCorralonResponse) {
    if (!draft) return;
    const precio = Number.parseFloat(draft.precio_presentacion);
    const cantidadPres = Number.parseFloat(draft.cantidad_por_presentacion);
    if (!Number.isFinite(precio) || precio < 0) {
      toast.error("Ingresá un precio válido (>= 0).");
      return;
    }
    if (!Number.isFinite(cantidadPres) || cantidadPres <= 0) {
      toast.error("La cantidad por presentación debe ser mayor que 0.");
      return;
    }
    try {
      await updateMutation.mutateAsync({
        productoId: product.id,
        payload: {
          precio_presentacion: precio,
          presentacion_comercial: draft.presentacion_comercial.trim() || product.presentacion_comercial,
          cantidad_por_presentacion: cantidadPres,
          proveedor: draft.proveedor.trim() || null,
        },
      });
      toast.success(`Precio actualizado: ${product.nombre}.`);
      cancelEdit();
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  const allCount = productsQuery.data?.length ?? 0;

  return (
    <div className="mx-auto max-w-6xl">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">
            Catálogo unificado
          </p>
          <div className="mt-2 flex items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950">
              Precios de Corralón
            </h1>
            <Badge variant="secondary">{allCount}</Badge>
          </div>
          <p className="mt-1.5 text-sm text-stone-500">
            Actualizá el precio por bolsa, barra o unidad en un solo lugar: todos los proyectos abiertos recalculan sus presupuestos y listas de compra al instante.
          </p>
        </div>
      </div>

      {/* Filtros */}
      <Card className="mt-6 flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
        <div className="flex flex-wrap items-center gap-1.5">
          {(
            [
              { id: "all", label: "Todos" },
              { id: "material", label: "Materiales" },
              { id: "mano_de_obra", label: "Mano de obra" },
              { id: "equipo", label: "Equipos" },
            ] as const
          ).map((tab) => (
            <Button
              key={tab.id}
              type="button"
              size="sm"
              variant={category === tab.id ? "default" : "outline"}
              onClick={() => setCategory(tab.id)}
            >
              {tab.label}
            </Button>
          ))}
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-stone-400" />
          <Input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Buscar producto, código o proveedor…"
            className="pl-9"
          />
        </div>
      </Card>

      {productsQuery.isLoading ? (
        <div className="mt-5 h-72 animate-pulse rounded-2xl bg-stone-200/70" />
      ) : productsQuery.isError ? (
        <Card className="mt-5 p-6 text-center text-sm text-rose-700">
          {getApiErrorMessage(productsQuery.error)}
        </Card>
      ) : filtered.length === 0 ? (
        <Card className="mt-5 p-10 text-center">
          <Store className="mx-auto size-8 text-stone-300" />
          <p className="mt-3 font-medium text-stone-800">No hay productos para mostrar</p>
          <p className="mt-1 text-sm text-stone-500">
            {allCount === 0
              ? "Ejecutá el seed de corralón en el backend para cargar los insumos base."
              : "Probá limpiando el filtro o la búsqueda."}
          </p>
        </Card>
      ) : (
        <Card className="mt-5 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-stone-200 bg-stone-50/80 text-xs font-semibold uppercase tracking-wider text-stone-400">
                  <th className="px-5 py-3">Producto / Proveedor</th>
                  <th className="px-3 py-3">Presentación</th>
                  <th className="px-3 py-3 text-right">Cant. x Pres.</th>
                  <th className="px-3 py-3 text-right">Precio Pres.</th>
                  <th className="px-3 py-3 text-right">Precio Unit.</th>
                  <th className="px-3 py-3">Actualizado</th>
                  <th className="px-5 py-3 text-right">Acción</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-stone-100">
                {filtered.map((product) => {
                  const isEditing = editingId === product.id && draft !== null;
                  const previewUnit = isEditing
                    ? (() => {
                        const p = Number.parseFloat(draft.precio_presentacion);
                        const q = Number.parseFloat(draft.cantidad_por_presentacion);
                        return Number.isFinite(p) && Number.isFinite(q) && q > 0 ? p / q : 0;
                      })()
                    : product.precio_unitario_calculo;

                  return (
                    <tr key={product.id} className="transition hover:bg-stone-50/60">
                      <td className="px-5 py-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-medium text-stone-900">{product.nombre}</span>
                          <Badge variant="outline" className="font-mono text-[10px]">
                            {product.codigo}
                          </Badge>
                        </div>
                        {isEditing ? (
                          <Input
                            value={draft.proveedor}
                            onChange={(e) => setDraft({ ...draft, proveedor: e.target.value })}
                            placeholder="Proveedor (ej. Corralón local)"
                            className="mt-1.5 h-8 text-xs"
                          />
                        ) : (
                          <p className="mt-0.5 text-xs text-stone-400">
                            {product.proveedor ?? "Sin proveedor"} ·{" "}
                            <span className="capitalize">{product.categoria.replace("_", " ")}</span>
                          </p>
                        )}
                      </td>

                      <td className="px-3 py-3">
                        {isEditing ? (
                          <Input
                            value={draft.presentacion_comercial}
                            onChange={(e) =>
                              setDraft({ ...draft, presentacion_comercial: e.target.value })
                            }
                            className="h-8 w-32 text-xs"
                          />
                        ) : (
                          <span className="text-stone-700">{product.presentacion_comercial}</span>
                        )}
                      </td>

                      <td className="px-3 py-3 text-right font-mono text-xs text-stone-600">
                        {isEditing ? (
                          <Input
                            type="number"
                            min="0.01"
                            step="0.01"
                            value={draft.cantidad_por_presentacion}
                            onChange={(e) =>
                              setDraft({ ...draft, cantidad_por_presentacion: e.target.value })
                            }
                            className="ml-auto h-8 w-20 text-right font-mono text-xs"
                          />
                        ) : (
                          `${formatNumber(product.cantidad_por_presentacion, 2)} ${product.unidad_calculo}`
                        )}
                      </td>

                      <td className="px-3 py-3 text-right font-mono font-semibold text-stone-900">
                        {isEditing ? (
                          <Input
                            type="number"
                            min="0"
                            step="0.01"
                            value={draft.precio_presentacion}
                            onChange={(e) =>
                              setDraft({ ...draft, precio_presentacion: e.target.value })
                            }
                            className="ml-auto h-8 w-28 text-right font-mono text-xs"
                          />
                        ) : (
                          formatCurrency(product.precio_presentacion)
                        )}
                      </td>

                      <td className="px-3 py-3 text-right font-mono text-xs text-stone-600">
                        {formatCurrency(previewUnit)} / {product.unidad_calculo}
                      </td>

                      <td className="px-3 py-3 text-xs text-stone-500">
                        {product.fecha_actualizacion ? formatDate(product.fecha_actualizacion) : "—"}
                      </td>

                      <td className="px-5 py-3 text-right">
                        {isEditing ? (
                          <div className="inline-flex items-center gap-1">
                            <Button
                              type="button"
                              size="sm"
                              className="h-8 px-2.5"
                              disabled={updateMutation.isPending}
                              onClick={() => void saveEdit(product)}
                            >
                              {updateMutation.isPending ? (
                                <Loader2 className="size-3.5 animate-spin" />
                              ) : (
                                <Check className="size-3.5" />
                              )}
                            </Button>
                            <Button
                              type="button"
                              size="sm"
                              variant="outline"
                              className="h-8 px-2"
                              onClick={cancelEdit}
                            >
                              <X className="size-3.5" />
                            </Button>
                          </div>
                        ) : (
                          <Button
                            type="button"
                            size="sm"
                            variant="outline"
                            className="h-8 px-2.5 text-xs"
                            onClick={() => startEdit(product)}
                          >
                            <Pencil className="size-3.5" /> Editar
                          </Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
}
