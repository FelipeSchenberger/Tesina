import { Fragment, useState } from "react";
import { useParams } from "react-router-dom";
import {
  AlertTriangle,
  Building2,
  Calculator,
  CalendarDays,
  ChevronDown,
  ChevronRight,
  ClipboardList,
  HardHat,
  Info,
  Lock,
  MapPin,
  ShieldAlert,
  ShoppingCart,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useSharedProyecto } from "@/hooks/useCalculo";
import { cn, formatCurrency, formatDate, formatNumber } from "@/lib/utils";
import type { ListaMaterialItemResponse } from "@/types";

type SharedTab = "presupuesto" | "computo" | "materiales" | "advertencias";

function severityStyle(nivel: string) {
  if (nivel === "alta") {
    return {
      container: "border-rose-200 bg-rose-50/70 text-rose-950",
      badge: "border-rose-300 bg-rose-100 text-rose-800",
      label: "Alta",
      icon: ShieldAlert,
    };
  }
  if (nivel === "warning") {
    return {
      container: "border-amber-200 bg-amber-50/70 text-amber-950",
      badge: "border-amber-300 bg-amber-100 text-amber-800",
      label: "Advertencia",
      icon: AlertTriangle,
    };
  }
  return {
    container: "border-sky-200 bg-sky-50/70 text-sky-950",
    badge: "border-sky-300 bg-sky-100 text-sky-800",
    label: "Info",
    icon: Info,
  };
}

export function SharedProyectoPage() {
  const { token: rawToken } = useParams();
  const token = rawToken ?? "";
  const [activeTab, setActiveTab] = useState<SharedTab>("presupuesto");
  const [expandedMats, setExpandedMats] = useState<Record<string, boolean>>({});

  const sharedQuery = useSharedProyecto(token);

  function toggleMaterial(key: string) {
    setExpandedMats((prev) => ({ ...prev, [key]: !prev[key] }));
  }

  return (
    <div className="min-h-screen bg-[#f6f6f2] text-stone-900">
      <header className="border-b border-stone-200/80 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <span className="flex size-9 items-center justify-center rounded-xl bg-emerald-950 text-white">
              <Building2 className="size-4" />
            </span>
            <div>
              <p className="text-sm font-semibold tracking-tight text-stone-950">
                Cómputos y Presupuestos
              </p>
              <p className="text-[11px] text-stone-400">Vista pública compartida · Solo lectura</p>
            </div>
          </div>
          <Badge variant="outline" className="text-xs">
            Enlace público
          </Badge>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
        {sharedQuery.isLoading ? (
          <div className="h-80 animate-pulse rounded-2xl bg-stone-200/70" />
        ) : sharedQuery.isError || !sharedQuery.data ? (
          <Card className="mx-auto max-w-xl p-10 text-center">
            <span className="mx-auto flex size-12 items-center justify-center rounded-2xl bg-stone-100 text-stone-500">
              <Lock className="size-5" />
            </span>
            <h1 className="mt-4 text-xl font-semibold text-stone-950">
              Enlace inválido o proyecto no disponible
            </h1>
            <p className="mt-2 text-sm leading-6 text-stone-500">
              El enlace compartido no corresponde a ningún proyecto activo o fue regenerado por el propietario.
            </p>
          </Card>
        ) : (
          (() => {
            const data = sharedQuery.data;
            const { presupuesto, lista_materiales: lista, computo, advertencias } = data;
            const fk = presupuesto.desglose_factor_k;
            const isClosed = data.estado === "cerrado";

            return (
              <>
                {/* Cabecera del proyecto */}
                <div>
                  <div className="flex flex-wrap items-center gap-3">
                    <h1 className="text-3xl font-semibold tracking-tight text-stone-950">
                      {data.nombre}
                    </h1>
                    <Badge variant={isClosed ? "secondary" : "default"} className="gap-1">
                      {isClosed && <Lock className="size-3" />}
                      {isClosed ? "Cerrado — Precios congelados" : "Activo"}
                    </Badge>
                  </div>
                  <div className="mt-2.5 flex flex-wrap gap-x-5 gap-y-2 text-sm text-stone-500">
                    {data.ubicacion && (
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin className="size-4" />
                        {data.ubicacion}
                      </span>
                    )}
                    <span className="inline-flex items-center gap-1.5">
                      <CalendarDays className="size-4" />
                      Precios al {formatDate(data.fecha_precios)}
                    </span>
                    <span className="inline-flex items-center gap-1.5 capitalize">
                      <Building2 className="size-4" />
                      {data.construcciones.length}{" "}
                      {data.construcciones.length === 1 ? "construcción" : "construcciones"}
                    </span>
                  </div>
                </div>

                {/* Tarjetas resumen económico */}
                <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <Card className="p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-stone-400">
                      Costo directo total
                    </p>
                    <p className="mt-2 text-2xl font-semibold tracking-tight text-stone-950">
                      {formatCurrency(presupuesto.costo_directo_total)}
                    </p>
                  </Card>
                  <Card className="p-5">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-xs font-semibold uppercase tracking-wider text-stone-400">
                        Factor K aplicado
                      </p>
                      <Badge variant="outline" className="text-[10px]">
                        {fk.es_automatico ? "Automático" : "Manual"}
                      </Badge>
                    </div>
                    <p className="mt-2 font-mono text-2xl font-semibold tracking-tight text-stone-950">
                      {formatNumber(presupuesto.factor_k_aplicado, 4)}
                    </p>
                    <p className="mt-1 text-xs text-stone-500">
                      Plazo estimado: {fk.plazo_meses_calculado} meses
                    </p>
                  </Card>
                  <Card className="border-emerald-900/20 bg-emerald-950/[0.03] p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-emerald-800">
                      Presupuesto final
                    </p>
                    <p className="mt-2 text-2xl font-semibold tracking-tight text-emerald-950">
                      {formatCurrency(presupuesto.costo_total_final)}
                    </p>
                  </Card>
                  <Card className="p-5">
                    <p className="text-xs font-semibold uppercase tracking-wider text-stone-400">
                      Desglose Factor K
                    </p>
                    <p className="mt-2 text-xs leading-5 text-stone-600">
                      GG {formatNumber(fk.gastos_generales_pct * 100, 2)}% · GF/Cont.{" "}
                      {formatNumber(fk.gastos_financieros_pct * 100, 2)}% · Ben.{" "}
                      {formatNumber(fk.beneficio_pct * 100, 2)}% · Imp.{" "}
                      {formatNumber(fk.gastos_impositivos_pct * 100, 2)}%
                    </p>
                  </Card>
                </div>

                {/* Pestañas */}
                <div className="mt-6 flex flex-wrap gap-2 border-b border-stone-200 pb-3">
                  {(
                    [
                      { id: "presupuesto", label: "Presupuesto por rubros", icon: Calculator },
                      { id: "computo", label: `Cómputo (${computo.length})`, icon: ClipboardList },
                      {
                        id: "materiales",
                        label: `Lista de Materiales (${lista.materiales.length})`,
                        icon: ShoppingCart,
                      },
                      {
                        id: "advertencias",
                        label: `Advertencias (${advertencias.length})`,
                        icon: AlertTriangle,
                      },
                    ] as const
                  ).map(({ id, label, icon: Icon }) => (
                    <Button
                      key={id}
                      type="button"
                      size="sm"
                      variant={activeTab === id ? "default" : "outline"}
                      onClick={() => setActiveTab(id)}
                    >
                      <Icon className="size-4" />
                      <span>{label}</span>
                    </Button>
                  ))}
                </div>

                {/* Contenido por pestaña */}
                {activeTab === "presupuesto" && (
                  <div className="mt-5 grid gap-5">
                    {presupuesto.rubros.length === 0 ? (
                      <Card className="p-8 text-center text-sm text-stone-500">
                        Este proyecto todavía no tiene rubros valuados.
                      </Card>
                    ) : (
                      presupuesto.rubros.map((rubro) => (
                        <Card key={rubro.rubro_id ?? rubro.codigo} className="overflow-hidden">
                          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 bg-stone-50/80 px-5 py-3">
                            <div className="flex items-center gap-2.5">
                              <Badge variant="outline" className="font-mono text-xs">
                                Rubro {rubro.codigo}
                              </Badge>
                              <h2 className="font-semibold text-stone-900">{rubro.nombre}</h2>
                            </div>
                            <div className="flex flex-wrap items-center gap-4 text-xs">
                              <span className="text-stone-500">
                                Directo:{" "}
                                <strong className="font-mono text-stone-800">
                                  {formatCurrency(rubro.subtotal_directo)}
                                </strong>
                              </span>
                              <span className="text-emerald-900">
                                Final con K:{" "}
                                <strong className="font-mono">
                                  {formatCurrency(rubro.subtotal_final)}
                                </strong>
                              </span>
                            </div>
                          </div>
                          <div className="overflow-x-auto">
                            <table className="w-full border-collapse text-left text-sm">
                              <thead>
                                <tr className="border-b border-stone-100 text-xs font-semibold uppercase tracking-wider text-stone-400">
                                  <th className="px-5 py-3">Descripción</th>
                                  <th className="px-3 py-3 text-center">Unidad</th>
                                  <th className="px-3 py-3 text-right">Cantidad</th>
                                  <th className="px-3 py-3 text-right">C. Unit. Dir.</th>
                                  <th className="px-3 py-3 text-right">Costo Directo</th>
                                  <th className="px-5 py-3 text-right">Final (K)</th>
                                </tr>
                              </thead>
                              <tbody className="divide-y divide-stone-100">
                                {rubro.items.map((item) => (
                                  <tr key={`${item.es_automatico ? "a" : "m"}-${item.componente_id}`}>
                                    <td className="px-5 py-3">
                                      <div className="flex flex-wrap items-center gap-2">
                                        {item.codigo_item && (
                                          <span className="font-mono text-xs text-stone-400">
                                            {item.codigo_item}
                                          </span>
                                        )}
                                        <span className="font-medium text-stone-900">
                                          {item.descripcion}
                                        </span>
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
                                    </td>
                                    <td className="px-3 py-3 text-center font-mono text-xs text-stone-600">
                                      {item.unidad}
                                    </td>
                                    <td className="px-3 py-3 text-right font-mono text-stone-700">
                                      {formatNumber(item.cantidad, 2)}
                                    </td>
                                    <td className="px-3 py-3 text-right font-mono text-stone-700">
                                      {formatCurrency(item.costo_unitario_directo)}
                                    </td>
                                    <td className="px-3 py-3 text-right font-mono font-medium text-stone-900">
                                      {formatCurrency(item.costo_directo)}
                                    </td>
                                    <td className="px-5 py-3 text-right font-mono font-semibold text-emerald-950">
                                      {formatCurrency(item.costo_final_con_k)}
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </Card>
                      ))
                    )}
                  </div>
                )}

                {activeTab === "computo" && (
                  <Card className="mt-5 overflow-hidden">
                    {computo.length === 0 ? (
                      <p className="p-8 text-center text-sm text-stone-500">
                        Sin componentes cargados en el cómputo.
                      </p>
                    ) : (
                      <div className="overflow-x-auto">
                        <table className="w-full border-collapse text-left text-sm">
                          <thead>
                            <tr className="border-b border-stone-200 bg-stone-50/80 text-xs font-semibold uppercase tracking-wider text-stone-400">
                              <th className="px-5 py-3">Construcción</th>
                              <th className="px-3 py-3">Componente / Ítem</th>
                              <th className="px-3 py-3 text-right">Largo</th>
                              <th className="px-3 py-3 text-right">Ancho/Esp.</th>
                              <th className="px-3 py-3 text-right">Alto/Prof.</th>
                              <th className="px-3 py-3 text-center">Unidad</th>
                              <th className="px-5 py-3 text-right">Cantidad</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-stone-100">
                            {computo.map((row, idx) => (
                              <tr key={`comp-${idx}`}>
                                <td className="px-5 py-3 text-stone-600">{row.construccion_nombre}</td>
                                <td className="px-3 py-3">
                                  <div className="flex flex-wrap items-center gap-2">
                                    <span className="font-medium text-stone-900">
                                      {row.descripcion_item}
                                    </span>
                                    {row.es_automatico && (
                                      <Badge
                                        variant="outline"
                                        className="gap-1 border-emerald-200 bg-emerald-50 text-[10px] text-emerald-800"
                                      >
                                        <Sparkles className="size-2.5" /> Auto
                                      </Badge>
                                    )}
                                  </div>
                                  <p className="text-xs capitalize text-stone-400">
                                    {row.tipo}
                                    {row.subtipo ? ` · ${row.subtipo}` : ""}
                                  </p>
                                </td>
                                <td className="px-3 py-3 text-right font-mono text-xs text-stone-600">
                                  {row.largo !== null ? `${formatNumber(row.largo, 2)} m` : "—"}
                                </td>
                                <td className="px-3 py-3 text-right font-mono text-xs text-stone-600">
                                  {row.ancho !== null ? `${formatNumber(row.ancho, 2)} m` : "—"}
                                </td>
                                <td className="px-3 py-3 text-right font-mono text-xs text-stone-600">
                                  {row.alto !== null ? `${formatNumber(row.alto, 2)} m` : "—"}
                                </td>
                                <td className="px-3 py-3 text-center font-mono text-xs text-stone-600">
                                  {row.unidad}
                                </td>
                                <td className="px-5 py-3 text-right font-mono font-semibold text-stone-900">
                                  {formatNumber(row.cantidad, 2)}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </Card>
                )}

                {activeTab === "materiales" && (
                  <div className="mt-5 grid gap-5">
                    <SharedMaterialsCard
                      title="Materiales comerciales (Corralón)"
                      icon={ShoppingCart}
                      items={lista.materiales}
                      total={lista.total_materiales}
                      expanded={expandedMats}
                      onToggle={toggleMaterial}
                    />
                    <SharedMaterialsCard
                      title="Mano de obra estimada"
                      icon={HardHat}
                      items={lista.mano_de_obra}
                      total={lista.total_mano_de_obra}
                      expanded={expandedMats}
                      onToggle={toggleMaterial}
                    />
                  </div>
                )}

                {activeTab === "advertencias" && (
                  <Card className="mt-5 p-5">
                    {advertencias.length === 0 ? (
                      <p className="py-4 text-center text-sm text-stone-500">
                        No se registran advertencias técnicas ni económicas en este proyecto.
                      </p>
                    ) : (
                      <ul className="grid gap-2.5 sm:grid-cols-2">
                        {advertencias.map((adv) => {
                          const style = severityStyle(adv.nivel);
                          const Icon = style.icon;
                          return (
                            <li
                              key={adv.id}
                              className={cn(
                                "rounded-xl border px-3.5 py-2.5 text-xs leading-5",
                                style.container,
                              )}
                            >
                              <div className="mb-1 flex items-center gap-1.5">
                                <Icon className="size-3.5 shrink-0" />
                                <Badge variant="outline" className={cn("px-1.5 py-0 text-[10px]", style.badge)}>
                                  {style.label}
                                </Badge>
                                <span className="font-mono text-[10px] opacity-70">{adv.tipo}</span>
                              </div>
                              <p>{adv.mensaje}</p>
                            </li>
                          );
                        })}
                      </ul>
                    )}
                  </Card>
                )}

                <p className="mt-8 text-center text-xs text-stone-400">
                  Estimación preliminar orientativa generada con rendimientos y precios de referencia. No reemplaza verificación por profesional matriculado.
                </p>
              </>
            );
          })()
        )}
      </main>
    </div>
  );
}

function SharedMaterialsCard({
  title,
  icon: Icon,
  items,
  total,
  expanded,
  onToggle,
}: {
  title: string;
  icon: typeof ShoppingCart;
  items: ListaMaterialItemResponse[];
  total: number;
  expanded: Record<string, boolean>;
  onToggle: (key: string) => void;
}) {
  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-stone-200 bg-stone-50/80 px-5 py-3">
        <div className="flex items-center gap-2">
          <Icon className="size-4 text-emerald-800" />
          <h2 className="font-semibold text-stone-900">{title}</h2>
        </div>
        <span className="font-mono text-sm font-semibold text-emerald-950">
          {formatCurrency(total)}
        </span>
      </div>
      {items.length === 0 ? (
        <p className="p-6 text-center text-sm text-stone-500">Sin ítems computados.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-stone-100 text-xs font-semibold uppercase tracking-wider text-stone-400">
                <th className="w-8 px-3 py-3" />
                <th className="px-3 py-3">Producto</th>
                <th className="px-3 py-3 text-right">Cant. técnica</th>
                <th className="px-3 py-3 text-right">Cantidad a comprar</th>
                <th className="px-3 py-3 text-right">Precio pres.</th>
                <th className="px-5 py-3 text-right">Subtotal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {items.map((item) => {
                const rowKey = `${item.categoria}:${item.producto_id ?? item.nombre}`;
                const isOpen = Boolean(expanded[rowKey]);
                const buyQty =
                  item.categoria === "material"
                    ? formatNumber(item.cantidad_a_comprar, 0)
                    : formatNumber(item.cantidad_a_comprar, 2);
                return (
                  <Fragment key={rowKey}>
                    <tr
                      onClick={() => onToggle(rowKey)}
                      className="cursor-pointer transition hover:bg-stone-50/70"
                    >
                      <td className="px-3 py-3 text-stone-400">
                        {isOpen ? <ChevronDown className="size-4" /> : <ChevronRight className="size-4" />}
                      </td>
                      <td className="px-3 py-3 font-medium text-stone-900">{item.nombre}</td>
                      <td className="px-3 py-3 text-right font-mono text-stone-600">
                        {formatNumber(item.cantidad_tecnica_neta, 2)} {item.unidad_calculo}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <Badge
                          variant="outline"
                          className="border-emerald-200 bg-emerald-50 font-mono text-xs text-emerald-900"
                        >
                          {buyQty} × {item.presentacion_comercial}
                        </Badge>
                      </td>
                      <td className="px-3 py-3 text-right font-mono text-stone-700">
                        {formatCurrency(item.precio_presentacion)}
                      </td>
                      <td className="px-5 py-3 text-right font-mono font-semibold text-stone-950">
                        {formatCurrency(item.subtotal_compra)}
                      </td>
                    </tr>
                    {isOpen && (
                      <tr className="bg-stone-50/60">
                        <td />
                        <td colSpan={5} className="px-3 py-2.5 pr-5 text-xs text-stone-600">
                          {item.desglose_origen
                            .map(
                              (o) =>
                                `${o.descripcion_item}: ${formatNumber(o.cantidad_tecnica, 2)} ${o.unidad_calculo}`,
                            )
                            .join(" · ")}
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
