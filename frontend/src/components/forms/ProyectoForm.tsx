import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import type { ProyectoCreate } from "@/types";
import { Button } from "@/components/ui/button";
import { Form, FormItem, FormMessage } from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const schema = z.object({
  nombre: z.string().trim().min(2, "Ingresá al menos 2 caracteres."),
  ubicacion: z.string().trim(),
});

type Values = z.infer<typeof schema>;

export function ProyectoForm({ onSubmit, onCancel, loading = false }: {
  onSubmit: (values: ProyectoCreate) => void | Promise<void>;
  onCancel?: () => void;
  loading?: boolean;
}) {
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { nombre: "", ubicacion: "" } });

  return (
    <Form {...form}>
      <form className="grid gap-5" onSubmit={form.handleSubmit((values) => onSubmit({ nombre: values.nombre, ubicacion: values.ubicacion || null }))}>
        <FormItem>
          <Label htmlFor="proyecto-nombre">Nombre del proyecto</Label>
          <Input id="proyecto-nombre" placeholder="Ej. Vivienda familiar" {...form.register("nombre")} />
          <FormMessage>{form.formState.errors.nombre?.message}</FormMessage>
        </FormItem>
        <FormItem>
          <Label htmlFor="proyecto-ubicacion">Ubicación <span className="font-normal text-stone-400">(opcional)</span></Label>
          <Input id="proyecto-ubicacion" placeholder="Ciudad, provincia" {...form.register("ubicacion")} />
          <FormMessage>{form.formState.errors.ubicacion?.message}</FormMessage>
        </FormItem>
        <div className="flex justify-end gap-2 pt-1">
          {onCancel && <Button type="button" variant="ghost" onClick={onCancel}>Cancelar</Button>}
          <Button type="submit" disabled={loading}>{loading ? "Guardando…" : "Crear proyecto"}</Button>
        </div>
      </form>
    </Form>
  );
}
