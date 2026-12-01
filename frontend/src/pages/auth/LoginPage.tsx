import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, LoaderCircle } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { z } from "zod";
import { authApi } from "@/api/auth";
import { AuthShell } from "@/pages/auth/AuthShell";
import { Button } from "@/components/ui/button";
import { Form, FormItem, FormMessage } from "@/components/ui/form";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { getApiErrorMessage } from "@/lib/api-error";
import { authStore } from "@/stores/authStore";
import type { UsuarioLogin } from "@/types";

const schema = z.object({ email: z.string().email("Ingresá un email válido."), password: z.string().min(1, "Ingresá tu contraseña.") });
type Values = z.infer<typeof schema>;

export function LoginPage() {
  const [loading, setLoading] = useState(false);
  const form = useForm<Values>({ resolver: zodResolver(schema), defaultValues: { email: "", password: "" } });
  const navigate = useNavigate();
  const location = useLocation();

  async function onSubmit(values: UsuarioLogin) {
    setLoading(true);
    try {
      const token = await authApi.login(values);
      authStore.getState().login(token.access_token);
      const user = await authApi.me();
      authStore.getState().login(token.access_token, user);
      const destination = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname ?? "/";
      navigate(destination, { replace: true });
    } catch (error) {
      toast.error(getApiErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }

  return (
    <AuthShell heading="Qué bueno verte." description="Ingresá para continuar con tus proyectos de obra." footer={<>¿Todavía no tenés una cuenta? <Link className="font-semibold text-emerald-900 hover:underline" to="/registro">Crear cuenta</Link></>}>
      <Form {...form}>
        <form className="grid gap-5" onSubmit={form.handleSubmit(onSubmit)}>
          <FormItem>
            <Label htmlFor="email">Email</Label>
            <Input id="email" type="email" autoComplete="email" placeholder="nombre@correo.com" {...form.register("email")} />
            <FormMessage>{form.formState.errors.email?.message}</FormMessage>
          </FormItem>
          <FormItem>
            <div className="flex items-center justify-between"><Label htmlFor="password">Contraseña</Label></div>
            <Input id="password" type="password" autoComplete="current-password" placeholder="Tu contraseña" {...form.register("password")} />
            <FormMessage>{form.formState.errors.password?.message}</FormMessage>
          </FormItem>
          <Button className="mt-2 w-full" size="lg" type="submit" disabled={loading}>
            {loading ? <LoaderCircle className="size-4 animate-spin" /> : <>Ingresar <ArrowRight className="size-4" /></>}
          </Button>
        </form>
      </Form>
    </AuthShell>
  );
}
