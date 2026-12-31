import { useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import {
  ArrowLeft,
  Calculator,
  ClipboardList,
  Loader2,
  Lock,
  RefreshCw,
  Ruler,
  Search,
  ShoppingCart,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { usePresupuesto, useRecalcularEstructura } from "@/hooks/useCalculo";
import { useConstrucciones } from "@/hooks/useConstrucciones";
import { useProyecto } from "@/hooks/useProyectos";
import { getApiErrorMessage } from "@/lib/api-error";
import { cn, formatNumber } from "@/lib/utils";

type FilterMode = "all" | "manual" | "auto";

const isUuid = (value: string) =>
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);

export function ComputoPage() {
  const { proyectoId: routeId } = useParams();
  const proyectoId = routeId ?? "";
  const validId = isUuid(proyectoId);
  const navigate = useNavigate();

  const [filter, setFilter] = useState<FilterMode>("all");
  const [search, setSearch] = useState("");

  const projectQuery = useProyecto(validId ? proyectoId : "");
  const constructionsQuery = useConstrucciones(validId ? proyectoId : "");
  const presupuestoQuery = usePresupuesto(validId ? proyectoId : "");
  const recalcularMutation = useRecalcularEstructura(proyectoId);

  const constructionNames = useMemo(() => {
    const map = new Map<string, string>();
    for (const c of constructionsQuery.data ?? []) {
      map.set(c.id, c.nombre);
    }
    return map;
  }, [constructionsQuery.data]);

  const filteredRubros = useMemo(() => {
    const rubros = presupuestoQuery.data?.rubros ?? [];
    const term = search.trim().toLocaleLowerCase("es-AR");

    return rubros
      .map((rubro) => {
        const items = rubro.items.filter((item) => {
          if (filter === "manual" && item.es_automatico) return false;
          if (filter === "auto" && !item.es_automatico) return false;
          if (!term) return true;
          const consName = constructionNames.get(item.construccion_id) ?? "";
          const haystack = `${item.descripcion} ${item.tipo_componente} ${item.codigo_item ?? ""} ${consName} ${rubro.nombre}`.toLocaleLowerCase("es-AR");
          return haystack.includes(term);
        });
        return { ...rubro, items };
      })
      .filter((rubro) => rubro.items.length > 0);
  }, [constructionNames, filter, presupuestoQuery.data?.rubros, search]);

  const counts = useMemo(() => {
    const allItems = (presupuestoQuery.data?.rubros ?? []).flatMap((r) => r.items);
    const auto = allItems.filter((i) => i.es_automatico).length;
    return { total: allItems.length, manual: allItems.length - auto, auto };
  }, [presupuestoQuery.data?.rubros]);

  async function handleRecalculate() {
    try {
      const result = await recalcularMutation.mutateAsync(undefined);
      toast.success(
        `Cómputo actualizado: ${result.resumen.componentes_manuales_actualizados} manuales y ${result.componentes_automaticos.length} estructurales inferidos.`,
      );
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  if (!validId) {
    return <p className="text-sm text-stone-500">El identificador del proyecto no es válido.</p>;
  }

  if (projectQuery.isLoading || presupuestoQuery.isLoading) {
    return <div className="mx-auto h-72 max-w-6xl animate-pulse rounded-2xl bg-stone-200/70" />;
  }

  if (projectQuery.isError || !projectQuery.data) {
    return (
      <Card className="mx-auto max-w-3xl p-8 text-center">
        <p className="font-medium">No pudimos cargar el cómputo del proyecto</p>
        <p className="mt-2 text-sm text-stone-500">{getApiErrorMessage(projectQuery.error)}</p>
        <Button className="mt-5" variant="outline" onClick={() => navigate("/")}>
          Volver a proyectos
        </Button>
      </Card>
    );
  }

  const project = projectQuery.data;
  const isClosed = project.estado === "cerrado";
  const firstConstruction = constructionsQuery.data?.[0];

  return (
    <div className="mx-auto max-w-6xl">
      <Link
        to={`/proyectos/${proyectoId}`}
        className="inline-flex items-center gap-2 text-sm font-medium text-stone-500 transition hover:text-stone-950"
      >
        <ArrowLeft className="size-4" /> Volver al detalle del proyecto
      </Link>

      <div className="mt-5 flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">
            Cómputo métrico
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950">
              {project.nombre}
            </h1>
            <Badge variant={isClosed ? "secondary" : "default"} className="gap-1">
              {isClosed && <Lock className="size-3" />}
              {project.estado}
            </Badge>
          </div>
          <p className="mt-1.5 text-sm text-stone-500">
            Cantidades calculadas a partir del plano y de la estructura inferida automáticamente.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            size="sm"
            onClick={() => void handleRecalculate()}
            disabled={isClosed || recalcularMutation.isPending}
          >
            {recalcularMutation.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <RefreshCw className="size-4" />
            )}
            <span>Recalcular estructura</span>
          </Button>
          {firstConstruction && (
            <Button asChild size="sm" variant="outline">
              <Link to={`/proyectos/${proyectoId}/construcciones/${firstConstruction.id}/canvas`}>
                <Ruler className="size-4" />
                <span>Abrir Canvas</span>
              </Link>
            </Button>
          )}
          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/presupuesto`}>
              <Calculator className="size-4" />
              <span>Ver Presupuesto</span>
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/materiales`}>
              <ShoppingCart className="size-4" />
              <span>Lista de Compras</span>
            </Link>
          </Button>
        </div>
      </div>

      {presupuestoQuery.isError && (
        <Card className="mt-5 p-4 text-sm text-rose-700">
          {getApiErrorMessage(presupuestoQuery.error)}
        </Card>
      )}

      {/* Filtros y buscador */}
      <Card className="mt-6 flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
        <div className="flex flex-wrap items-center gap-1.5">
          {(
            [
              { id: "all", label: `Todos (${counts.total})` },
              { id: "manual", label: `Manuales (${counts.manual})` },
              { id: "auto", label: `Automáticos (${counts.auto})` },
            ] as const
          ).map((tab) => (
            <Button
              key={tab.id}
              type="button"
              size="sm"
              variant={filter === tab.id ? "default" : "outline"}
              onClick={() => setFilter(tab.id)}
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
            placeholder="Buscar por descripción, tipo o ítem…"
            className="pl-9"
          />
        </div>
      </Card>

      {/* Tabla agrupada por rubro */}
      {filteredRubros.length === 0 ? (
        <Card className="mt-5 p-10 text-center">
          <ClipboardList className="mx-auto size-8 text-stone-300" />
          <p className="mt-3 font-medium text-stone-800">No hay ítems para mostrar</p>
          <p className="mt-1 text-sm text-stone-500">
            {counts.total === 0
              ? "Dibujá componentes en el canvas y ejecutá el recálculo para ver el cómputo métrico."
              : "Probá limpiando el filtro o la búsqueda actual."}
          </p>
        </Card>
      ) : (
        <div className="mt-5 grid gap-5">
          {filteredRubros.map((rubro) => (
            <Card key={rubro.rubro_id ?? rubro.codigo} className="overflow-hidden">
              <div className="flex items-center justify-between border-b border-stone-200 bg-stone-50/80 px-5 py-3">
                <div className="flex items-center gap-2.5">
                  <Badge variant="outline" className="font-mono text-xs">
                    Rubro {rubro.codigo}
                  </Badge>
                  <h2 className="font-semibold text-stone-900">{rubro.nombre}</h2>
                </div>
                <span className="text-xs text-stone-500">
                  {rubro.items.length} {rubro.items.length === 1 ? "componente" : "componentes"}
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b border-stone-100 text-xs font-semibold uppercase tracking-wider text-stone-400">
                      <th className="px-5 py-3">Descripción / Tipo</th>
                      <th className="px-4 py-3">Construcción</th>
                      <th className="px-4 py-3">Ítem catálogo</th>
                      <th className="px-4 py-3 text-center">Unidad</th>
                      <th className="px-5 py-3 text-right">Cantidad calculada</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {rubro.items.map((item) => (
                      <tr
                        key={`${item.es_automatico ? "a" : "m"}-${item.componente_id}`}
                        className="transition hover:bg-stone-50/60"
                      >
                        <td className="px-5 py-3">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-medium text-stone-900">{item.descripcion}</span>
                            {item.cantidad_elementos > 1 && (
                              <Badge variant="secondary" className="font-mono text-[10px]">
                                {item.cantidad_elementos} u
                              </Badge>
                            )}
                            {item.es_automatico && (
                              <Badge
                                variant="outline"
                                className="gap-1 border-emerald-200 bg-emerald-50 text-[10px] text-emerald-800"
                              >
                                <Sparkles className="size-2.5" /> Auto
                              </Badge>
                            )}
                          </div>
                          <p className="mt-0.5 text-xs capitalize text-stone-400">
                            Tipo: {item.tipo_componente}
                          </p>
                        </td>
                        <td className="px-4 py-3 text-stone-600">
                          {constructionNames.get(item.construccion_id) ?? "—"}
                        </td>
                        <td className="px-4 py-3">
                          {item.codigo_item ? (
                            <Badge variant="secondary" className="font-mono text-xs">
                              {item.codigo_item}
                            </Badge>
                          ) : (
                            <span className="text-xs italic text-stone-400">Sin asignar</span>
                          )}
                        </td>
                        <td className="px-4 py-3 text-center font-mono text-xs text-stone-600">
                          {item.unidad}
                        </td>
                        <td className="px-5 py-3 text-right font-mono font-semibold text-stone-900">
                          <span className={cn(item.cantidad === 0 && "text-stone-400")}>
                            {formatNumber(item.cantidad, 2)}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
