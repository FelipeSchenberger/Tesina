import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import {
  AlertTriangle,
  ArrowLeft,
  CalendarDays,
  ChevronDown,
  ChevronUp,
  ClipboardList,
  Download,
  FileSpreadsheet,
  Info,
  Link2,
  Loader2,
  Lock,
  Percent,
  RefreshCw,
  RotateCcw,
  Ruler,
  ShieldAlert,
  ShoppingCart,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { calculoApi } from "@/api/calculo";
import {
  useCerrarProyecto,
  usePresupuesto,
  useRecalcularEstructura,
  useResetFactorKAutomatico,
  useShareToken,
  useUpdateFactorK,
} from "@/hooks/useCalculo";
import { useConstrucciones } from "@/hooks/useConstrucciones";
import { useProyecto } from "@/hooks/useProyectos";
import { getApiErrorMessage } from "@/lib/api-error";
import { cn, formatCurrency, formatDate, formatNumber } from "@/lib/utils";
import type {
  CondicionFiscal,
  ModalidadEjecucion,
  ModalidadFinanciamiento,
  TipoUbicacion,
} from "@/types";

const isUuid = (value: string) =>
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(value);

interface FactorKFormState {
  cioc_porcentaje: number;
  ciop_porcentaje: number;
  contingencias_porcentaje: number;
  financiamiento_porcentaje: number;
  utilidad_porcentaje: number;
  impuestos_porcentaje: number;
}

function computeChainedFactorK(form: FactorKFormState) {
  const gg = (form.cioc_porcentaje + form.ciop_porcentaje) / 100;
  const gf = (form.contingencias_porcentaje + form.financiamiento_porcentaje) / 100;
  const ben = form.utilidad_porcentaje / 100;
  const imp = form.impuestos_porcentaje / 100;
  return (1 + gg) * (1 + gf) * (1 + ben) * (1 + imp);
}

function severityBadge(nivel: string) {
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

export function PresupuestoPage() {
  const { proyectoId: routeId } = useParams();
  const proyectoId = routeId ?? "";
  const validId = isUuid(proyectoId);
  const navigate = useNavigate();

  const projectQuery = useProyecto(validId ? proyectoId : "");
  const constructionsQuery = useConstrucciones(validId ? proyectoId : "");
  const presupuestoQuery = usePresupuesto(validId ? proyectoId : "");
  const recalcularMutation = useRecalcularEstructura(proyectoId);
  const updateFactorK = useUpdateFactorK(proyectoId);
  const resetFactorK = useResetFactorKAutomatico(proyectoId);
  const cerrarProyecto = useCerrarProyecto(proyectoId);
  const shareTokenMutation = useShareToken(proyectoId);

  const [factorKOpen, setFactorKOpen] = useState(true);
  const [closeDialogOpen, setCloseDialogOpen] = useState(false);
  const [exportingExcel, setExportingExcel] = useState(false);
  const [exportingPdf, setExportingPdf] = useState(false);
  const [fkForm, setFkForm] = useState<FactorKFormState>({
    cioc_porcentaje: 0,
    ciop_porcentaje: 4.5,
    contingencias_porcentaje: 1,
    financiamiento_porcentaje: 0,
    utilidad_porcentaje: 0,
    impuestos_porcentaje: 0,
  });

  const desglose = presupuestoQuery.data?.desglose_factor_k;
  useEffect(() => {
    if (!desglose) return;
    setFkForm({
      cioc_porcentaje: desglose.cioc_porcentaje,
      ciop_porcentaje: desglose.ciop_porcentaje,
      contingencias_porcentaje: desglose.contingencias_porcentaje,
      financiamiento_porcentaje: desglose.financiamiento_porcentaje,
      utilidad_porcentaje: desglose.utilidad_porcentaje,
      impuestos_porcentaje: desglose.impuestos_porcentaje,
    });
  }, [desglose]);

  const previewK = useMemo(() => computeChainedFactorK(fkForm), [fkForm]);

  function updateField(field: keyof FactorKFormState, raw: string) {
    const num = Number.parseFloat(raw);
    setFkForm((prev) => ({ ...prev, [field]: Number.isFinite(num) && num >= 0 ? num : 0 }));
  }

  async function handleSaveFactorK(event: React.FormEvent) {
    event.preventDefault();
    try {
      const updated = await updateFactorK.mutateAsync(fkForm);
      toast.success(`Factor K actualizado a ${formatNumber(updated.factor_k_calculado, 4)}.`);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleResetFactorK() {
    const project = projectQuery.data;
    if (!project) return;
    try {
      const updated = await resetFactorK.mutateAsync({
        modalidad_ejecucion: (project.modalidad_ejecucion || "autoconstruccion") as ModalidadEjecucion,
        tipo_ubicacion: (project.tipo_ubicacion || "urbana_local") as TipoUbicacion,
        modalidad_financiamiento: (project.modalidad_financiamiento || "propietario_anticipo") as ModalidadFinanciamiento,
        condicion_fiscal: (project.condicion_fiscal || "consumidor_final") as CondicionFiscal,
        plazo_meses_manual: project.plazo_meses_manual,
      });
      toast.success(`Factor K restablecido a modo automático (${formatNumber(updated.factor_k_calculado, 4)}).`);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleCloseProject() {
    try {
      const res = await cerrarProyecto.mutateAsync();
      setCloseDialogOpen(false);
      toast.success(
        `Proyecto cerrado. Se congelaron ${res.materiales_congelados} precios de insumos con K ${formatNumber(res.factor_k_snapshot, 4)}.`,
      );
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleRecalculate() {
    try {
      await recalcularMutation.mutateAsync(undefined);
      toast.success("Estructura y presupuesto recalculados.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleExportExcel() {
    if (!presupuestoQuery.data) return;
    setExportingExcel(true);
    try {
      const filename = await calculoApi.downloadPresupuestoExcel(
        proyectoId,
        presupuestoQuery.data.proyecto_nombre,
      );
      toast.success(`Excel descargado: ${filename}`);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setExportingExcel(false);
    }
  }

  async function handleExportPdf() {
    if (!presupuestoQuery.data) return;
    setExportingPdf(true);
    try {
      const filename = await calculoApi.downloadPresupuestoPdf(
        proyectoId,
        presupuestoQuery.data.proyecto_nombre,
      );
      toast.success(`PDF descargado: ${filename}`);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setExportingPdf(false);
    }
  }

  async function handleCopyShareLink() {
    try {
      let token = projectQuery.data?.share_token ?? null;
      if (!token) {
        const res = await shareTokenMutation.mutateAsync(false);
        token = res.share_token;
      }
      const shareUrl = `${window.location.origin}/share/${token}`;
      await navigator.clipboard.writeText(shareUrl);
      toast.success("Link público copiado al portapapeles.");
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

  if (projectQuery.isError || !projectQuery.data || presupuestoQuery.isError || !presupuestoQuery.data) {
    return (
      <Card className="mx-auto max-w-3xl p-8 text-center">
        <p className="font-medium">No pudimos cargar el presupuesto del proyecto</p>
        <p className="mt-2 text-sm text-stone-500">
          {getApiErrorMessage(projectQuery.error ?? presupuestoQuery.error)}
        </p>
        <Button className="mt-5" variant="outline" onClick={() => navigate("/")}>
          Volver a proyectos
        </Button>
      </Card>
    );
  }

  const project = projectQuery.data;
  const presupuesto = presupuestoQuery.data;
  const isClosed = presupuesto.estado === "cerrado" || project.estado === "cerrado";
  const firstConstruction = constructionsQuery.data?.[0];

  return (
    <div className="mx-auto max-w-6xl">
      <Link
        to={`/proyectos/${proyectoId}`}
        className="inline-flex items-center gap-2 text-sm font-medium text-stone-500 transition hover:text-stone-950"
      >
        <ArrowLeft className="size-4" /> Volver al detalle del proyecto
      </Link>

      {/* Encabezado y acciones principales */}
      <div className="mt-5 flex flex-col justify-between gap-4 lg:flex-row lg:items-end">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">
            Presupuesto de obra
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950">
              {presupuesto.proyecto_nombre}
            </h1>
            <Badge variant={isClosed ? "secondary" : "default"} className="gap-1">
              {isClosed && <Lock className="size-3" />}
              {presupuesto.estado}
            </Badge>
          </div>
          <p className="mt-1.5 text-sm text-stone-500">
            Detalle agrupado por rubro con despiece de insumos, estructura inferida y Factor K aplicado.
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
          {firstConstruction && (
            <Button asChild size="sm" variant="outline">
              <Link to={`/proyectos/${proyectoId}/construcciones/${firstConstruction.id}/canvas`}>
                <Ruler className="size-4" />
                <span>Canvas</span>
              </Link>
            </Button>
          )}
          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/computo`}>
              <ClipboardList className="size-4" />
              <span>Cómputo</span>
            </Link>
          </Button>
          <Button asChild size="sm" variant="outline">
            <Link to={`/proyectos/${proyectoId}/materiales`}>
              <ShoppingCart className="size-4" />
              <span>Lista de Compras</span>
            </Link>
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={exportingPdf}
            onClick={() => void handleExportPdf()}
          >
            {exportingPdf ? <Loader2 className="size-4 animate-spin" /> : <Download className="size-4" />}
            <span>Exportar PDF</span>
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={exportingExcel}
            onClick={() => void handleExportExcel()}
          >
            {exportingExcel ? <Loader2 className="size-4 animate-spin" /> : <FileSpreadsheet className="size-4" />}
            <span>Exportar Excel (.xlsx)</span>
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            disabled={shareTokenMutation.isPending}
            onClick={() => void handleCopyShareLink()}
          >
            {shareTokenMutation.isPending ? <Loader2 className="size-4 animate-spin" /> : <Link2 className="size-4" />}
            <span>Copiar link público</span>
          </Button>

          {!isClosed && (
            <Dialog open={closeDialogOpen} onOpenChange={setCloseDialogOpen}>
              <DialogTrigger asChild>
                <Button type="button" size="sm">
                  <Lock className="size-4" />
                  <span>Cerrar proyecto</span>
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Cerrar proyecto y congelar precios</DialogTitle>
                  <DialogDescription>
                    Al cerrar <strong>{presupuesto.proyecto_nombre}</strong>, se guardará un snapshot de los precios vigentes en los materiales calculados y se bloqueará la edición del plano y del Factor K.
                  </DialogDescription>
                </DialogHeader>
                <div className="rounded-xl bg-stone-50 p-4 text-sm">
                  <div className="flex justify-between">
                    <span className="text-stone-500">Costo directo total</span>
                    <span className="font-medium">{formatCurrency(presupuesto.costo_directo_total)}</span>
                  </div>
                  <div className="mt-1.5 flex justify-between">
                    <span className="text-stone-500">Factor K aplicado</span>
                    <span className="font-mono font-medium">{formatNumber(presupuesto.factor_k_aplicado, 4)}</span>
                  </div>
                  <div className="mt-2 flex justify-between border-t border-stone-200 pt-2 font-semibold text-emerald-950">
                    <span>Presupuesto final</span>
                    <span>{formatCurrency(presupuesto.costo_total_final)}</span>
                  </div>
                </div>
                <div className="mt-2 flex justify-end gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => setCloseDialogOpen(false)}
                    disabled={cerrarProyecto.isPending}
                  >
                    Cancelar
                  </Button>
                  <Button
                    type="button"
                    onClick={() => void handleCloseProject()}
                    disabled={cerrarProyecto.isPending}
                  >
                    {cerrarProyecto.isPending ? (
                      <Loader2 className="size-4 animate-spin" />
                    ) : (
                      <Lock className="size-4" />
                    )}
                    <span>Confirmar cierre</span>
                  </Button>
                </div>
              </DialogContent>
            </Dialog>
          )}
        </div>
      </div>

      {/* Tarjetas de resumen superior */}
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
              {presupuesto.desglose_factor_k.es_automatico ? "Automático" : "Manual"}
            </Badge>
          </div>
          <p className="mt-2 font-mono text-2xl font-semibold tracking-tight text-stone-950">
            {formatNumber(presupuesto.factor_k_aplicado, 4)}
          </p>
          <p className="mt-1 text-xs text-stone-500">
            Plazo estimado: {presupuesto.desglose_factor_k.plazo_meses_calculado} meses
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
            Fecha de precios
          </p>
          <p className="mt-2 inline-flex items-center gap-2 text-lg font-semibold text-stone-900">
            <CalendarDays className="size-4 text-emerald-800" />
            {formatDate(presupuesto.fecha_precios)}
          </p>
          <p className="mt-1 text-xs text-stone-500">
            {isClosed ? "Precios congelados al cierre" : "Precios de referencia vigentes"}
          </p>
        </Card>
      </div>

      {/* Advertencias técnicas */}
      {presupuesto.advertencias.length > 0 && (
        <Card className="mt-5 p-5">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <AlertTriangle className="size-4 text-amber-700" />
              <h2 className="font-semibold text-stone-900">
                Advertencias técnicas y de precios ({presupuesto.advertencias.length})
              </h2>
            </div>
          </div>
          <ul className="mt-3 grid gap-2 sm:grid-cols-2">
            {presupuesto.advertencias.map((adv) => {
              const style = severityBadge(adv.nivel);
              const Icon = style.icon;
              return (
                <li
                  key={adv.id}
                  className={cn("rounded-xl border px-3.5 py-2.5 text-xs leading-5", style.container)}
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
        </Card>
      )}

      {/* Panel de Factor K editable (colapsable) */}
      <Card className="mt-5 overflow-hidden">
        <button
          type="button"
          onClick={() => setFactorKOpen((open) => !open)}
          className="flex w-full items-center justify-between px-5 py-4 text-left transition hover:bg-stone-50/70"
        >
          <div className="flex items-center gap-2.5">
            <SlidersHorizontal className="size-4 text-emerald-800" />
            <div>
              <h2 className="font-semibold text-stone-900">Desglose y ajuste de Factor K</h2>
              <p className="text-xs text-stone-500">
                Gastos generales ({formatNumber(presupuesto.desglose_factor_k.gastos_generales_pct * 100, 2)}%) ·
                Financieros/Conting. ({formatNumber(presupuesto.desglose_factor_k.gastos_financieros_pct * 100, 2)}%) ·
                Beneficio ({formatNumber(presupuesto.desglose_factor_k.beneficio_pct * 100, 2)}%) ·
                Impuestos ({formatNumber(presupuesto.desglose_factor_k.gastos_impositivos_pct * 100, 2)}%)
              </p>
            </div>
          </div>
          {factorKOpen ? <ChevronUp className="size-4 text-stone-400" /> : <ChevronDown className="size-4 text-stone-400" />}
        </button>

        {factorKOpen && (
          <div className="border-t border-stone-200 px-5 py-5">
            <form onSubmit={(event) => void handleSaveFactorK(event)} className="grid gap-5">
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <PercentField
                  id="fk-cioc"
                  label="Gastos oficina central (CIOC %)"
                  value={fkForm.cioc_porcentaje}
                  disabled={isClosed}
                  onChange={(v) => updateField("cioc_porcentaje", v)}
                />
                <PercentField
                  id="fk-ciop"
                  label="Gastos de obra / obrador (CIOP %)"
                  value={fkForm.ciop_porcentaje}
                  disabled={isClosed}
                  onChange={(v) => updateField("ciop_porcentaje", v)}
                />
                <PercentField
                  id="fk-contingencias"
                  label="Imprevistos / Contingencias (%)"
                  value={fkForm.contingencias_porcentaje}
                  max={30}
                  disabled={isClosed}
                  onChange={(v) => updateField("contingencias_porcentaje", v)}
                />
                <PercentField
                  id="fk-financiamiento"
                  label="Gastos financieros (%)"
                  value={fkForm.financiamiento_porcentaje}
                  max={30}
                  disabled={isClosed}
                  onChange={(v) => updateField("financiamiento_porcentaje", v)}
                />
                <PercentField
                  id="fk-utilidad"
                  label="Beneficio / Utilidad (%)"
                  value={fkForm.utilidad_porcentaje}
                  disabled={isClosed}
                  onChange={(v) => updateField("utilidad_porcentaje", v)}
                />
                <PercentField
                  id="fk-impuestos"
                  label="Gastos impositivos (%)"
                  value={fkForm.impuestos_porcentaje}
                  disabled={isClosed}
                  onChange={(v) => updateField("impuestos_porcentaje", v)}
                />
              </div>

              {presupuesto.desglose_factor_k.desglose_justificacion && (
                <div className="rounded-xl bg-stone-50 p-3.5 text-xs text-stone-600">
                  <p className="font-semibold text-stone-800">Justificación actual</p>
                  <ul className="mt-1.5 grid gap-1">
                    {Object.entries(presupuesto.desglose_factor_k.desglose_justificacion).map(([key, value]) => (
                      <li key={key}>
                        <span className="font-medium capitalize text-stone-700">{key}:</span>{" "}
                        {String(value)}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-stone-100 pt-4">
                <div className="flex items-center gap-2 text-sm">
                  <Percent className="size-4 text-emerald-800" />
                  <span className="text-stone-500">Vista previa K encadenado:</span>
                  <span className="font-mono font-semibold text-emerald-950">
                    {formatNumber(previewK, 4)}
                  </span>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="outline"
                    disabled={isClosed || resetFactorK.isPending}
                    onClick={() => void handleResetFactorK()}
                  >
                    {resetFactorK.isPending ? (
                      <Loader2 className="size-3.5 animate-spin" />
                    ) : (
                      <RotateCcw className="size-3.5" />
                    )}
                    <span>Volver a valores estándar</span>
                  </Button>
                  <Button
                    type="submit"
                    size="sm"
                    disabled={isClosed || updateFactorK.isPending}
                  >
                    {updateFactorK.isPending && <Loader2 className="size-3.5 animate-spin" />}
                    <span>Guardar Factor K</span>
                  </Button>
                </div>
              </div>
            </form>
          </div>
        )}
      </Card>

      {/* Tabla de presupuesto agrupada por rubro */}
      <div className="mt-6 grid gap-5">
        {presupuesto.rubros.length === 0 ? (
          <Card className="p-10 text-center">
            <p className="font-medium text-stone-800">Todavía no hay ítems valuados en el presupuesto</p>
            <p className="mt-1 text-sm text-stone-500">
              Agregá componentes desde el canvas y asignales un ítem del catálogo para calcular el presupuesto.
            </p>
          </Card>
        ) : (
          presupuesto.rubros.map((rubro) => (
            <Card key={rubro.rubro_id ?? rubro.codigo} className="overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-stone-200 bg-stone-50/80 px-5 py-3">
                <div className="flex items-center gap-2.5">
                  <Badge variant="outline" className="font-mono text-xs">
                    Rubro {rubro.codigo}
                  </Badge>
                  <h3 className="font-semibold text-stone-900">{rubro.nombre}</h3>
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
                      <th className="px-3 py-3 text-right">C. Unit. Directo</th>
                      <th className="px-3 py-3 text-right">Costo Directo</th>
                      <th className="px-5 py-3 text-right">Costo Final (K)</th>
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
                            {item.codigo_item && (
                              <span className="font-mono text-xs text-stone-400">
                                {item.codigo_item}
                              </span>
                            )}
                            <span className="font-medium text-stone-900">{item.descripcion}</span>
                            {item.cantidad_elementos > 1 && (
                              <Badge
                                variant="secondary"
                                className="font-mono text-[10px]"
                              >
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
                            {item.origen_precio === "sin_precio" && (
                              <Badge
                                variant="outline"
                                className="border-amber-200 bg-amber-50 text-[10px] text-amber-800"
                              >
                                Sin precio
                              </Badge>
                            )}
                            {item.origen_precio === "despiece_insumos" && (
                              <Badge
                                variant="outline"
                                className="border-sky-200 bg-sky-50 text-[10px] text-sky-800"
                              >
                                Despiece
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

        {/* Total general */}
        {presupuesto.rubros.length > 0 && (
          <Card className="flex flex-col justify-between gap-4 border-emerald-900/20 bg-emerald-950 text-white sm:flex-row sm:items-center p-5">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-emerald-200">
                Total general del proyecto
              </p>
              <p className="mt-1 text-xs text-emerald-100/80">
                Costo directo {formatCurrency(presupuesto.costo_directo_total)} × Factor K{" "}
                {formatNumber(presupuesto.factor_k_aplicado, 4)}
              </p>
            </div>
            <p className="font-mono text-2xl font-semibold tracking-tight sm:text-3xl">
              {formatCurrency(presupuesto.costo_total_final)}
            </p>
          </Card>
        )}
      </div>
    </div>
  );
}

function PercentField({
  id,
  label,
  value,
  max = 50,
  disabled,
  onChange,
}: {
  id: string;
  label: string;
  value: number;
  max?: number;
  disabled: boolean;
  onChange: (value: string) => void;
}) {
  return (
    <div className="grid gap-1.5">
      <Label htmlFor={id} className="text-xs text-stone-600">
        {label}
      </Label>
      <Input
        id={id}
        type="number"
        min="0"
        max={max}
        step="0.1"
        disabled={disabled}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}
