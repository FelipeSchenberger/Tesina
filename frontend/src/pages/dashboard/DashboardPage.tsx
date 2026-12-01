import { useState } from "react";
import { Link } from "react-router-dom";
import { toast } from "sonner";
import { ArrowUpRight, FolderOpen, MapPin, Plus, Search, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { ProyectoForm } from "@/components/forms/ProyectoForm";
import { getApiErrorMessage } from "@/lib/api-error";
import { formatDate } from "@/lib/utils";
import { useCrearProyecto, useProyectos } from "@/hooks/useProyectos";

export function DashboardPage() {
  const [dialogOpen, setDialogOpen] = useState(false);
  const [search, setSearch] = useState("");
  const { data: proyectos = [], isLoading, isError, error } = useProyectos();
  const createProyecto = useCrearProyecto();
  const filtered = proyectos.filter((project) =>
    `${project.nombre} ${project.ubicacion ?? ""}`.toLocaleLowerCase("es-AR").includes(search.toLocaleLowerCase("es-AR")),
  );

  async function handleCreate(input: { nombre: string; ubicacion?: string | null }) {
    try {
      await createProyecto.mutateAsync(input);
      setDialogOpen(false);
      toast.success("Proyecto creado.");
    } catch (createError) {
      toast.error(getApiErrorMessage(createError));
    }
  }

  return (
    <div className="mx-auto max-w-6xl">
      <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">Panel de trabajo</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-stone-950 sm:text-[34px]">Tus proyectos</h1>
          <p className="mt-2 text-sm text-stone-500">Organizá tus obras y seguí sus construcciones.</p>
        </div>
        <Dialog open={dialogOpen} onOpenChange={setDialogOpen}>
          <DialogTrigger asChild><Button><Plus className="size-4" /> Nuevo proyecto</Button></DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle className="text-xl font-semibold tracking-tight">Crear proyecto</DialogTitle>
              <DialogDescription>Empezá con un nombre y, si querés, agregá su ubicación.</DialogDescription>
            </DialogHeader>
            <ProyectoForm onSubmit={handleCreate} onCancel={() => setDialogOpen(false)} loading={createProyecto.isPending} />
          </DialogContent>
        </Dialog>
      </div>

      <div className="mt-9 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2 text-sm font-medium text-stone-700"><FolderOpen className="size-4 text-emerald-800" /> {proyectos.length} proyectos</div>
        <div className="relative w-full sm:max-w-xs"><Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-stone-400" /><Input className="pl-9" placeholder="Buscar proyectos" value={search} onChange={(event) => setSearch(event.target.value)} /></div>
      </div>

      {isLoading ? (
        <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">{[0, 1, 2].map((item) => <div key={item} className="h-48 animate-pulse rounded-2xl bg-stone-200/70" />)}</div>
      ) : isError ? (
        <Card className="mt-6 p-8 text-center"><p className="font-medium">No pudimos cargar los proyectos</p><p className="mt-2 text-sm text-stone-500">{getApiErrorMessage(error)}</p></Card>
      ) : filtered.length ? (
        <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((project) => (
            <Link to={`/proyectos/${project.id}`} key={project.id} className="group outline-none focus-visible:ring-4 focus-visible:ring-emerald-900/10 rounded-2xl">
              <Card className="h-full p-5 transition duration-200 group-hover:-translate-y-0.5 group-hover:border-emerald-900/25 group-hover:shadow-lg">
                <div className="flex items-start justify-between gap-4">
                  <span className="flex size-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-900"><FolderOpen className="size-5" /></span>
                  <Badge variant={project.estado === "activo" ? "default" : "secondary"}>{project.estado}</Badge>
                </div>
                <h2 className="mt-5 line-clamp-1 text-lg font-semibold tracking-tight text-stone-950">{project.nombre}</h2>
                <div className="mt-2 flex min-h-5 items-center gap-1.5 text-sm text-stone-500">
                  {project.ubicacion ? <><MapPin className="size-3.5" />{project.ubicacion}</> : <span>Sin ubicación</span>}
                </div>
                <div className="mt-6 flex items-center justify-between border-t border-stone-100 pt-4 text-xs text-stone-400">
                  <span>Actualizado {formatDate(project.updated_at)}</span><ArrowUpRight className="size-4 transition group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-emerald-800" />
                </div>
              </Card>
            </Link>
          ))}
        </div>
      ) : search ? (
        <Card className="mt-6 p-10 text-center"><p className="font-medium">No hay coincidencias</p><p className="mt-1 text-sm text-stone-500">Probá con otro nombre o ubicación.</p></Card>
      ) : (
        <Card className="relative mt-6 overflow-hidden p-8 sm:p-12">
          <div className="absolute -right-12 -top-16 size-64 rounded-full bg-emerald-50" />
          <div className="relative mx-auto max-w-md text-center">
            <span className="mx-auto flex size-14 items-center justify-center rounded-2xl bg-emerald-950 text-white"><Sparkles className="size-6" /></span>
            <h2 className="mt-5 text-xl font-semibold tracking-tight">Tu próximo proyecto empieza acá</h2>
            <p className="mt-2 text-sm leading-6 text-stone-500">Creá tu primer proyecto y agregá las construcciones que forman parte de la obra.</p>
            <Button className="mt-6" onClick={() => setDialogOpen(true)}><Plus className="size-4" /> Crear primer proyecto</Button>
          </div>
        </Card>
      )}
    </div>
  );
}
