import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import type { ConstruccionCreate } from "@/types";
import { Button } from "@/components/ui/button";
import { Form, FormItem, FormMessage } from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const schema = z.object({ nombre: z.string().trim().min(2, "Ingresá un nombre."), tipo: z.string().min(1) });
type Values = z.infer<typeof schema>;

export function ConstruccionForm({ onSubmit, onCancel, loading = false }: {
  onSubmit: (values: ConstruccionCreate) => void | Promise<void>;
  onCancel?: () => void;
  loading?: boolean;
}) {
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { nombre: "", tipo: "vivienda" } });

  return (
    <Form {...form}>
      <form className="grid gap-5" onSubmit={form.handleSubmit(onSubmit)}>
        <FormItem>
          <Label htmlFor="construccion-nombre">Nombre</Label>
          <Input id="construccion-nombre" placeholder="Ej. Casa principal" {...form.register("nombre")} />
          <FormMessage>{form.formState.errors.nombre?.message}</FormMessage>
        </FormItem>
        <FormItem>
          <Label>Tipo de construcción</Label>
          <Select value={form.watch("tipo")} onValueChange={(value) => form.setValue("tipo", value, { shouldValidate: true })}>
            <SelectTrigger><SelectValue placeholder="Elegir tipo" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="vivienda">Vivienda</SelectItem>
              <SelectItem value="garaje">Garaje</SelectItem>
              <SelectItem value="quincho">Quincho</SelectItem>
              <SelectItem value="otro">Otro</SelectItem>
            </SelectContent>
          </Select>
        </FormItem>
        <div className="flex justify-end gap-2 pt-1">
          {onCancel && <Button type="button" variant="ghost" onClick={onCancel}>Cancelar</Button>}
          <Button type="submit" disabled={loading}>{loading ? "Guardando…" : "Agregar construcción"}</Button>
        </div>
      </form>
    </Form>
  );
}
