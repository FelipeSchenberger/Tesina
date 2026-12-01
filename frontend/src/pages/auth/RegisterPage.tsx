import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, LoaderCircle } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { authApi } from "@/api/auth";
import { AuthShell } from "@/pages/auth/AuthShell";
import { Button } from "@/components/ui/button";
import { Form, FormItem, FormMessage } from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getApiErrorMessage } from "@/lib/api-error";
import type { UsuarioCreate } from "@/types";

const schema = z.object({
  nombre: z.string().trim().min(2, "Ingresá tu nombre."),
  email: z.string().email("Ingresá un email válido."),
  password: z.string().min(8, "Usá al menos 8 caracteres."),
});
type Values = z.infer<typeof schema>;

export function RegisterPage() {
  const [loading, setLoading] = useState(false);
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { nombre: "", email: "", password: "" } });
  const navigate = useNavigate();

  async function onSubmit(values: UsuarioCreate) {
    setLoading(true);
    try {
      await authApi.register(values);
      toast.success("Cuenta creada. Ya podés iniciar sesión.");
      navigate("/login", { replace: true });
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell heading="Empezá tu próximo proyecto." description="Creá una cuenta para organizar construcciones y preparar estimaciones." footer={<>¿Ya tenés una cuenta? <Link className="font-semibold text-emerald-900 hover:underline" to="/login">Iniciar sesión</Link></>}>
      <Form {...form}>
        <form className="grid gap-4" onSubmit={form.handleSubmit(onSubmit)}>
          <FormItem>
            <Label htmlFor="nombre">Nombre</Label>
            <Input id="nombre" autoComplete="name" placeholder="Tu nombre" {...form.register("nombre")} />
            <FormMessage>{form.formState.errors.nombre?.message}</FormMessage>
          </FormItem>
          <FormItem>
            <Label htmlFor="email">Email</Label>
            <Input id="email" type="email" autoComplete="email" placeholder="nombre@correo.com" {...form.register("email")} />
            <FormMessage>{form.formState.errors.email?.message}</FormMessage>
          </FormItem>
          <FormItem>
            <Label htmlFor="password">Contraseña</Label>
            <Input id="password" type="password" autoComplete="new-password" placeholder="Al menos 8 caracteres" {...form.register("password")} />
            <FormMessage>{form.formState.errors.password?.message}</FormMessage>
          </FormItem>
          <Button className="mt-2 w-full" size="lg" type="submit" disabled={loading}>
            {loading ? <LoaderCircle className="size-4 animate-spin" /> : <>Crear cuenta <ArrowRight className="size-4" /></>}
          </Button>
        </form>
      </Form>
    </AuthShell>
  );
}
