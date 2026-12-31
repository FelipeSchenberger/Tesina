import { Fragment, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import {
  ArrowLeft,
  Calculator,
  CalendarDays,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  HardHat,
  Loader2,
  Lock,
  Package,
  RefreshCw,
  ShoppingCart,
  Sparkles,
  Store,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useListaMateriales, useRecalcularEstructura } from "@/hooks/useCalculo";
import { useProyecto } from "@/hooks/useProyectos";
import { getApiErrorMessage } from "@/lib/api-error";
import { formatCurrency, formatDate, formatNumber } from "@/lib/utils";
import type { ListaMaterialItemResponse } from "@/types";

const isUuid = (value: string) =>
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);

function formatBuyQuantity(item: ListaMaterialItemResponse) {
  const isMaterial = item.categoria === "material";
  const qty = isMaterial ? formatNumber(item.cantidad_a_comprar, 0) : formatNumber(item.cantidad_a_comprar, 2);
  return `${qty} × ${item.presentacion_comercial}`;
}

export function ListaMaterialesPage() {
  const { proyectoId: routeId } = useParams();
  const proyectoId = routeId ?? "";
  const validId = isUuid(proyectoId);
  const navigate = useNavigate();

  const projectQuery = useProyecto(validId ? proyectoId : "");
  const listaQuery = useListaMateriales(validId ? proyectoId : "");
  const recalcularMutation = useRecalcularEstructura(proyectoId);
  const [expandedKeys, setExpandedKeys] = useState<Record<string, boolean>>({});

  function toggleRow(key: string) {
    setExpandedKeys((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  async function handleRecalculate() {
    try {
      await recalcularMutation.mutateAsync(undefined);
      toast.success("Estructura y lista de materiales actualizadas.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  if (!validId) {
    return <p className="text-sm text-stone-500">El identificador del proyecto no es válido.</p>;
  }

  if (projectQuery.isLoading || listaQuery.isLoading) {
    return <div className="mx-auto h-72 max-w-6xl animate-pulse rounded-2xl bg-stone-200/70" />;
  }

  if (projectQuery.isError || !projectQuery.data || listaQuery.isError || !listaQuery.data) {
    return (
      <Card className="mx-auto max-w-3xl p-8 text-center">
        <p className="font-medium">No pudimos cargar la lista de materiales</p>
        <p className="mt-2 text-sm text-stone-500">
          {getApiErrorMessage(projectQuery.error ?? listaQuery.error)}
        </p>
        <Button className="mt-5" variant="outline" onClick={() => navigate("/")}>
          Volver a proyectos
        </Button>
      </Card>
    );
  }

  const project = projectQuery.data;
  const lista = listaQuery.data;
  const isClosed = lista.estado === "cerrado" || project.estado === "cerrado";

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
            Lista de compras verificable · Corralón
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950">
              {lista.proyecto_nombre}
            </h1>
            <Badge variant={isClosed ? "secondary" : "default"} className="gap-1">
              {isClosed && <Lock className="size-3" />}
              {lista.estado}
            </Badge>
          </div>
          <p className="mt-1.5 text-sm text-stone-500">
            Suma de todos los insumos manuales y estructurales redondeados a presentaciones comerciales. Tocá cualquier fila para auditar su origen.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => void handleRecalculate()}
            disabled={isClosed || recalcularMutation.isPending}
          >
            {recalcularMutation.isPending ? (
              <Loader2 className="size-4 animate-spin" />
            ) : (
              <RefreshCw className="size-4" />
            )}
            <span>Recalcular</span>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/computo`}>
              <ClipboardList className="size-4" />
              <span>Cómputo</span>
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/presupuesto`}>
              <Calculator className="size-4" />
              <span>Presupuesto</span>
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to="/corralon">
              <Store className="size-4" />
              <span>Precios Corralón</span>
            </Link>
          </Button>
        </div>
      </div>

      {/* Tarjetas de totales */}
      <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-stone-400">
            Materiales (Corralón)
          </p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-stone-950">
            {formatCurrency(lista.total_materiales)}
          </p>
          <p className="mt-1 text-xs text-stone-500">
            {lista.materiales.length} productos redondeados a bulto/unidad
          </p>
        </Card>
        <Card className="p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-stone-400">
            Mano de obra
          </p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-stone-950">
            {formatCurrency(lista.total_mano_de_obra)}
          </p>
          <p className="mt-1 text-xs text-stone-500">
            {lista.mano_de_obra.length} categorías computadas
          </p>
        </Card>
        <Card className="border-emerald-900/20 bg-emerald-950/[0.03] p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800">
            Total compra directa
          </p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-emerald-950">
            {formatCurrency(lista.total_general_compra)}
          </p>
          <p className="mt-1 text-xs text-stone-500">
            Sin Factor K (incluye redondeo de bultos)
          </p>
        </Card>
        <Card className="p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-stone-400">
            Fecha de precios
          </p>
          <p className="mt-2 inline-flex items-center gap-2 text-lg font-semibold text-stone-900">
            <CalendarDays className="size-4 text-emerald-800" />
            {formatDate(lista.fecha_precios)}
          </p>
          <p className="mt-1 text-xs text-stone-500">
            {isClosed ? "Snapshot congelado al cierre" : "Precios vigentes del corralón"}
          </p>
        </Card>
      </div>

      {/* Tabla 1: Materiales para comprar en corralón */}
      <MaterialGroupCard
        title="Materiales para comprar en corralón"
        subtitle="Cantidades redondeadas hacia arriba según presentación comercial."
        icon={ShoppingCart}
        items={lista.materiales}
        total={lista.total_materiales}
        emptyMessage="Todavía no hay materiales con receta asignada en este proyecto. Asigná ítems del catálogo (ej. mampostería, pisos, revoques) o recalculá la estructura."
        expandedKeys={expandedKeys}
        onToggle={toggleRow}
      />

      {/* Tabla 2: Mano de obra */}
      <MaterialGroupCard
        title="Mano de obra estimada"
        subtitle="Horas-hombre acumuladas por categoría según rendimientos de cada ítem."
        icon={HardHat}
        items={lista.mano_de_obra}
        total={lista.total_mano_de_obra}
        emptyMessage="No se computaron horas de mano de obra para los ítems actuales."
        expandedKeys={expandedKeys}
        onToggle={toggleRow}
      />

      {/* Tabla 3: Equipos (solo si hay) */}
      {lista.equipos.length > 0 && (
        <MaterialGroupCard
          title="Equipos"
          subtitle="Insumos de equipos vinculados al despiece."
          icon={Package}
          items={lista.equipos}
          total={lista.total_equipos}
          emptyMessage=""
          expandedKeys={expandedKeys}
          onToggle={toggleRow}
        />
      )}
    </div>
  );
}

function MaterialGroupCard({
  title,
  subtitle,
  icon: Icon,
  items,
  total,
  emptyMessage,
  expandedKeys,
  onToggle,
}: {
  title: string;
  subtitle: string;
  icon: typeof ShoppingCart;
  items: ListaMaterialItemResponse[];
  total: number;
  emptyMessage: string;
  expandedKeys: Record<string, boolean>;
  onToggle: (key: string) => void;
}) {
  return (
    <Card className="mt-6 overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 bg-stone-50/80 px-5 py-3.5">
        <div className="flex items-center gap-2.5">
          <Icon className="size-4 text-emerald-800" />
          <div>
            <h2 className="font-semibold text-stone-900">{title}</h2>
            <p className="text-xs text-stone-500">{subtitle}</p>
          </div>
        </div>
        <div className="text-right text-sm">
          <span className="text-xs text-stone-500">Subtotal: </span>
          <strong className="font-mono text-emerald-950">{formatCurrency(total)}</strong>
        </div>
      </div>

      {items.length === 0 ? (
        <p className="p-6 text-center text-sm text-stone-500">{emptyMessage}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-stone-100 text-xs font-semibold uppercase tracking-wider text-stone-400">
                <th className="w-8 px-3 py-3" />
                <th className="px-3 py-3">Producto</th>
                <th className="px-3 py-3 text-right">Cant. técnica</th>
                <th className="px-3 py-3">Presentación</th>
                <th className="px-3 py-3 text-right">Cantidad a comprar</th>
                <th className="px-3 py-3 text-right">Precio pres.</th>
                <th className="px-5 py-3 text-right">Subtotal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {items.map((item) => {
                const rowKey = `${item.categoria}:${item.producto_id ?? item.nombre}`;
                const expanded = Boolean(expandedKeys[rowKey]);
                return (
                  <Fragment key={rowKey}>
                    <tr
                      onClick={() => onToggle(rowKey)}
                      className="cursor-pointer transition hover:bg-stone-50/80"
                    >
                      <td className="px-3 py-3 text-stone-400">
                        {expanded ? (
                          <ChevronDown className="size-4" />
                        ) : (
                          <ChevronRight className="size-4" />
                        )}
                      </td>
                      <td className="px-3 py-3">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-medium text-stone-900">{item.nombre}</span>
                          {item.codigo && (
                            <span className="font-mono text-[11px] text-stone-400">
                              {item.codigo}
                            </span>
                          )}
                        </div>
                        {item.proveedor && (
                          <p className="mt-0.5 text-xs text-stone-400">{item.proveedor}</p>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-stone-600">
                        {formatNumber(item.cantidad_tecnica_neta, 2)} {item.unidad_calculo}
                      </td>
                      <td className="px-3 py-3 text-xs text-stone-600">
                        {item.presentacion_comercial}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <Badge
                          variant="outline"
                          className="border-emerald-200 bg-emerald-50 font-mono text-xs font-semibold text-emerald-900"
                        >
                          {formatBuyQuantity(item)}
                        </Badge>
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-stone-700">
                        {formatCurrency(item.precio_presentacion)}
                      </td>
                      <td className="px-5 py-3 text-right font-mono font-semibold text-stone-950">
                        {formatCurrency(item.subtotal_compra)}
                      </td>
                    </tr>
                    {expanded && (
                      <tr className="bg-stone-50/70">
                        <td />
                        <td colSpan={6} className="px-3 py-3 pr-5">
                          <p className="text-[11px] font-semibold uppercase tracking-wider text-stone-500">
                            Auditoría · Origen del consumo ({item.desglose_origen.length}{" "}
                            {item.desglose_origen.length === 1 ? "ítem" : "ítems"})
                          </p>
                          <ul className="mt-2 grid gap-1.5 sm:grid-cols-2">
                            {item.desglose_origen.map((origen, idx) => (
                              <li
                                key={`${rowKey}-orig-${idx}`}
                                className="flex items-center justify-between gap-2 rounded-lg border border-stone-200/80 bg-white px-3 py-1.5 text-xs"
                              >
                                <div className="min-w-0">
                                  <div className="flex items-center gap-1.5">
                                    {origen.item_codigo && (
                                      <span className="font-mono text-[10px] text-stone-400">
                                        {origen.item_codigo}
                                      </span>
                                    )}
                                    <span className="truncate font-medium text-stone-800">
                                      {origen.descripcion_item}
                                    </span>
                                    {origen.es_automatico && (
                                      <Badge
                                        variant="outline"
                                        className="gap-0.5 border-emerald-200 bg-emerald-50 px-1 py-0 text-[9px] text-emerald-800"
                                      >
                                        <Sparkles className="size-2" /> Auto
                                      </Badge>
                                    )}
                                  </div>
                                  <p className="text-[10px] text-stone-400">{origen.rubro}</p>
                                </div>
                                <span className="shrink-0 font-mono font-semibold text-stone-900">
                                  {formatNumber(origen.cantidad_tecnica, 2)} {origen.unidad_calculo}
                                </span>
                              </li>
                            ))}
                          </ul>
                        </td>
                      </tr>
                    )}
                  </Fragment>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
