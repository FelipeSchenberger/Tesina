import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import {
  ArrowLeft,
  ArrowUpRight,
  Building2,
  Calculator,
  CalendarDays,
  ClipboardList,
  Download,
  FileSpreadsheet,
  Link2,
  Loader2,
  Lock,
  MapPin,
  Percent,
  Plus,
  Ruler,
  ShoppingCart,
} from "lucide-react";
import { ConstruccionForm } from "@/components/forms/ConstruccionForm";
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
import { calculoApi } from "@/api/calculo";
import { getApiErrorMessage } from "@/lib/api-error";
import { formatDate, formatNumber } from "@/lib/utils";
import { useShareToken } from "@/hooks/useCalculo";
import { useConstrucciones, useCrearConstruccion } from "@/hooks/useConstrucciones";
import { useProyecto } from "@/hooks/useProyectos";

export function ProyectoDetailPage() {
  const { proyectoId: routeId } = useParams();
  const proyectoId = routeId ?? "";
  const navigate = useNavigate();
  const [dialogOpen, setDialogOpen] = useState(false);
  const [exportingExcel, setExportingExcel] = useState(false);
  const [exportingPdf, setExportingPdf] = useState(false);
  const projectQuery = useProyecto(proyectoId);
  const constructionQuery = useConstrucciones(proyectoId);
  const createConstruction = useCrearConstruccion(proyectoId);
  const shareTokenMutation = useShareToken(proyectoId);

  async function handleExportExcel() {
    if (!projectQuery.data) return;
    setExportingExcel(true);
    try {
      const filename = await calculoApi.downloadPresupuestoExcel(proyectoId, projectQuery.data.nombre);
      toast.success(`Excel descargado: ${filename}`);
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setExportingExcel(false);
    }
  }

  async function handleExportPdf() {
    if (!projectQuery.data) return;
    setExportingPdf(true);
    try {
      const filename = await calculoApi.downloadPresupuestoPdf(proyectoId, projectQuery.data.nombre);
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
      await navigator.clipboard.writeText(`${window.location.origin}/share/${token}`);
      toast.success("Link público copiado al portapapeles.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  async function handleCreate(input: { nombre: string; tipo?: string | null }) {
    try {
      await createConstruction.mutateAsync(input);
      setDialogOpen(false);
      toast.success("Construcción agregada.");
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    }
  }

  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(proyectoId)) {
    return <p className="text-sm text-stone-500">El identificador del proyecto no es válido.</p>;
  }
  if (projectQuery.isLoading) {
    return <div className="mx-auto h-64 max-w-6xl animate-pulse rounded-2xl bg-stone-200/70" />;
  }
  if (projectQuery.isError || !projectQuery.data) {
    return (
      <Card className="mx-auto max-w-3xl p-8 text-center">
        <p className="font-medium">No pudimos abrir el proyecto</p>
        <p className="mt-2 text-sm text-stone-500">{getApiErrorMessage(projectQuery.error)}</p>
        <Button className="mt-5" variant="outline" onClick={() => navigate("/")}>
          Volver a proyectos
        </Button>
      </Card>
    );
  }

  const project = projectQuery.data;
  const isClosed = project.estado === "cerrado";
  const constructions = constructionQuery.data ?? [];
  const factorK = project.factor_k;

  return (
    <div className="mx-auto max-w-6xl">
      <Link
        to="/"
        className="inline-flex items-center gap-2 text-sm font-medium text-stone-500 transition hover:text-stone-950"
      >
        <ArrowLeft className="size-4" /> Volver a proyectos
      </Link>

      <div className="mt-6 flex flex-col justify-between gap-5 sm:flex-row sm:items-start">
        <div>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-semibold tracking-tight text-stone-950">{project.nombre}</h1>
            <Badge variant={isClosed ? "secondary" : "default"} className="gap-1">
              {isClosed && <Lock className="size-3" />}
              {project.estado}
            </Badge>
          </div>
          <div className="mt-3 flex flex-wrap gap-x-5 gap-y-2 text-sm text-stone-500">
            {project.ubicacion && (
              <span className="inline-flex items-center gap-1.5">
                <MapPin className="size-4" />
                {project.ubicacion}
              </span>
            )}
            <span className="inline-flex items-center gap-1.5">
              <CalendarDays className="size-4" />
              Actualizado {formatDate(project.updated_at)}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button asChild variant="outline">
            <Link to={`/proyectos/${proyectoId}/computo`}>
              <ClipboardList className="size-4" /> Cómputo
            </Link>
          </Button>
          <Button asChild variant="outline">
            <Link to={`/proyectos/${proyectoId}/presupuesto`}>
              <Calculator className="size-4" /> Presupuesto
            </Link>
          </Button>
          <Button asChild variant="outline">
            <Link to={`/proyectos/${proyectoId}/materiales`}>
              <ShoppingCart className="size-4" /> Lista de compras
            </Link>
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={exportingExcel}
            onClick={() => void handleExportExcel()}
          >
            {exportingExcel ? <Loader2 className="size-4 animate-spin" /> : <FileSpreadsheet className="size-4" />}
            Excel (.xlsx)
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={exportingPdf}
            onClick={() => void handleExportPdf()}
          >
            {exportingPdf ? <Loader2 className="size-4 animate-spin" /> : <Download className="size-4" />}
            PDF
          </Button>
          <Button
            type="button"
            variant="outline"
            disabled={shareTokenMutation.isPending}
            onClick={() => void handleCopyShareLink()}
          >
            {shareTokenMutation.isPending ? <Loader2 className="size-4 animate-spin" /> : <Link2 className="size-4" />}
            Copiar link público
          </Button>
          <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
            <DialogTrigger asChild>
              <Button disabled={isClosed}>
                <Plus className="size-4" /> Agregar construcción
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle className="text-xl font-semibold tracking-tight">Nueva construcción</DialogTitle>
                <DialogDescription>
                  Separá las partes de la obra para organizar sus componentes.
                </DialogDescription>
              </DialogHeader>
              <ConstruccionForm
                onSubmit={handleCreate}
                onCancel={() => setDialogOpen(false)}
                loading={createConstruction.isPending}
              />
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Resumen rápido de Factor K y accesos a Cómputo/Presupuesto */}
      {factorK && (
        <Card className="mt-6 flex flex-col justify-between gap-4 border-emerald-900/15 bg-emerald-950/[0.025] p-5 md:flex-row md:items-center">
          <div className="flex items-start gap-3.5">
            <span className="flex size-11 shrink-0 items-center justify-center rounded-xl bg-emerald-900/10 text-emerald-900">
              <Percent className="size-5" />
            </span>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <p className="text-sm font-semibold text-emerald-950">
                  Factor K: <span className="font-mono">{formatNumber(factorK.factor_k_calculado, 4)}</span>
                </p>
                <Badge variant="outline" className="text-[10px]">
                  {factorK.es_automatico ? "Automático" : "Manual"}
                </Badge>
              </div>
              <p className="mt-1 text-xs text-stone-600">
                Gastos grales. {formatNumber(factorK.gastos_generales_pct * 100, 2)}% ·
                Financ./Conting. {formatNumber(factorK.gastos_financieros_pct * 100, 2)}% ·
                Beneficio {formatNumber(factorK.beneficio_pct * 100, 2)}% ·
                Impuestos {formatNumber(factorK.gastos_impositivos_pct * 100, 2)}% ·
                Plazo {factorK.plazo_meses_calculado} meses
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Button asChild size="sm" variant="outline">
              <Link to={`/proyectos/${proyectoId}/computo`}>
                <ClipboardList className="size-4" /> Ver cómputo
              </Link>
            </Button>
            <Button asChild size="sm">
              <Link to={`/proyectos/${proyectoId}/presupuesto`}>
                <Calculator className="size-4" /> Abrir presupuesto
              </Link>
            </Button>
          </div>
        </Card>
      )}

      <div className="mt-10 flex items-center justify-between border-b border-stone-200 pb-3">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">
            Estructura del proyecto
          </p>
          <h2 className="mt-1 text-xl font-semibold tracking-tight">
            Construcciones{" "}
            <span className="ml-1 text-sm font-normal text-stone-400">{constructions.length}</span>
          </h2>
        </div>
      </div>

      {constructionQuery.isLoading ? (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {[0, 1].map((item) => (
            <div key={item} className="h-36 animate-pulse rounded-2xl bg-stone-200/70" />
          ))}
        </div>
      ) : constructionQuery.isError ? (
        <Card className="mt-5 p-7 text-center">
          <p className="text-sm text-stone-500">{getApiErrorMessage(constructionQuery.error)}</p>
        </Card>
      ) : constructions.length ? (
        <div className="mt-5 grid gap-4 md:grid-cols-2">
          {constructions.map((construction) => (
            <Card
              key={construction.id}
              className="flex items-center justify-between gap-5 p-5 transition hover:border-emerald-900/20 hover:shadow-md"
            >
              <div className="flex min-w-0 items-center gap-4">
                <span className="flex size-12 shrink-0 items-center justify-center rounded-xl bg-stone-100 text-stone-700">
                  <Building2 className="size-5" />
                </span>
                <div className="min-w-0">
                  <h3 className="truncate font-semibold">{construction.nombre}</h3>
                  <p className="mt-1 text-sm capitalize text-stone-500">
                    {construction.tipo ?? "Sin tipo"}
                  </p>
                </div>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={() =>
                  navigate(`/proyectos/${proyectoId}/construcciones/${construction.id}/canvas`)
                }
              >
                <Ruler className="size-4" />
                <span className="hidden sm:inline">Abrir Canvas</span>
                <ArrowUpRight className="size-3.5" />
              </Button>
            </Card>
          ))}
        </div>
      ) : (
        <Card className="mt-5 p-8 text-center sm:p-10">
          <span className="mx-auto flex size-12 items-center justify-center rounded-xl bg-emerald-50 text-emerald-900">
            <Building2 className="size-5" />
          </span>
          <h3 className="mt-4 font-semibold">Todavía no hay construcciones</h3>
          <p className="mx-auto mt-1 max-w-sm text-sm leading-6 text-stone-500">
            Agregá una vivienda, un garaje o un quincho para empezar a armar el plano.
          </p>
          <Button
            className="mt-5"
            variant="outline"
            disabled={isClosed}
            onClick={() => setDialogOpen(true)}
          >
            <Plus className="size-4" /> Agregar construcción
          </Button>
        </Card>
      )}
    </div>
  );
}
