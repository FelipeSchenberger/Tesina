import { useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertTriangle,
  Calculator,
  ClipboardList,
  Info,
  Loader2,
  RefreshCw,
  ShieldAlert,
  ShoppingCart,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { cn, formatCurrency, formatNumber } from "@/lib/utils";
import type { AdvertenciaResponse, PresupuestoResponse, UUID } from "@/types";

export interface LiveSummaryBarProps {
  proyectoId: UUID;
  presupuesto?: PresupuestoResponse;
  advertencias: AdvertenciaResponse[];
  loadingPresupuesto?: boolean;
  recalculating?: boolean;
  disabled?: boolean;
  onRecalculate: () => void;
}

function severityStyle(nivel: string) {
  if (nivel === "alta") {
    return {
      badge: "border-rose-200 bg-rose-50 text-rose-800",
      card: "border-rose-200 bg-rose-50/60 text-rose-950",
      icon: ShieldAlert,
      label: "Alta",
    };
  }
  if (nivel === "warning") {
    return {
      badge: "border-amber-200 bg-amber-50 text-amber-800",
      card: "border-amber-200 bg-amber-50/60 text-amber-950",
      icon: AlertTriangle,
      label: "Alerta",
    };
  }
  return {
    badge: "border-sky-200 bg-sky-50 text-sky-800",
    card: "border-sky-200 bg-sky-50/60 text-sky-950",
    icon: Info,
    label: "Info",
  };
}

export function LiveSummaryBar({
  proyectoId,
  presupuesto,
  advertencias,
  loadingPresupuesto = false,
  recalculating = false,
  disabled = false,
  onRecalculate,
}: LiveSummaryBarProps) {
  const [alertsOpen, setAlertsOpen] = useState(false);

  const highCount = advertencias.filter((a) => a.nivel === "alta").length;
  const warnCount = advertencias.filter((a) => a.nivel === "warning").length;

  return (
    <div className="relative mt-4">
      <Card className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-5">
        <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-stone-400">
              Estimado total (con K)
            </p>
            <p className="text-lg font-semibold tracking-tight text-emerald-950">
              {loadingPresupuesto && !presupuesto
                ? "Calculando…"
                : formatCurrency(presupuesto?.costo_total_final ?? 0)}
            </p>
          </div>
          <div className="hidden h-8 w-px bg-stone-200 sm:block" />
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-stone-400">
              Costo directo
            </p>
            <p className="text-sm font-medium text-stone-700">
              {loadingPresupuesto && !presupuesto
                ? "—"
                : formatCurrency(presupuesto?.costo_directo_total ?? 0)}
              {presupuesto && (
                <span className="ml-2 text-xs text-stone-400">
                  (K {formatNumber(presupuesto.factor_k_aplicado, 4)})
                </span>
              )}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            onClick={() => setAlertsOpen((open) => !open)}
            className={cn(
              highCount > 0 && "border-rose-300 bg-rose-50 text-rose-800 hover:bg-rose-100",
              highCount === 0 && warnCount > 0 && "border-amber-300 bg-amber-50 text-amber-800 hover:bg-amber-100",
            )}
          >
            <AlertTriangle className="size-3.5" />
            <span>
              {advertencias.length === 0
                ? "Sin advertencias"
                : `${advertencias.length} ${advertencias.length === 1 ? "advertencia" : "advertencias"}`}
            </span>
          </Button>

          <Button
            type="button"
            size="sm"
            onClick={onRecalculate}
            disabled={disabled || recalculating}
          >
            {recalculating ? (
              <Loader2 className="size-3.5 animate-spin" />
            ) : (
              <RefreshCw className="size-3.5" />
            )}
            <span>{recalculating ? "Recalculando…" : "Recalcular estructura"}</span>
          </Button>

          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/computo`}>
              <ClipboardList className="size-3.5" />
              <span>Cómputo</span>
            </Link>
          </Button>

          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/presupuesto`}>
              <Calculator className="size-3.5" />
              <span>Presupuesto</span>
            </Link>
          </Button>

          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/materiales`}>
              <ShoppingCart className="size-3.5" />
              <span>Materiales</span>
            </Link>
          </Button>
        </div>
      </Card>

      {alertsOpen && (
        <Card className="absolute right-0 z-30 mt-2 w-full max-w-lg border-stone-200 p-4 shadow-lg">
          <div className="flex items-center justify-between border-b border-stone-100 pb-2.5">
            <div className="flex items-center gap-2">
              <AlertTriangle className="size-4 text-amber-700" />
              <h3 className="text-sm font-semibold text-stone-900">
                Advertencias técnicas ({advertencias.length})
              </h3>
            </div>
            <Button
              type="button"
              size="sm"
              variant="ghost"
              className="size-7 p-0"
              onClick={() => setAlertsOpen(false)}
              aria-label="Cerrar panel de advertencias"
            >
              <X className="size-4" />
            </Button>
          </div>
          {advertencias.length === 0 ? (
            <p className="py-4 text-xs text-stone-500">
              No se detectaron advertencias técnicas ni ítems sin precio en este proyecto.
            </p>
          ) : (
            <ul className="mt-3 grid max-h-72 gap-2 overflow-y-auto pr-1">
              {advertencias.map((adv) => {
                const style = severityStyle(adv.nivel);
                const Icon = style.icon;
                return (
                  <li
                    key={adv.id}
                    className={cn("rounded-xl border px-3 py-2.5 text-xs leading-5", style.card)}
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
    </div>
  );
}
