import { useStore } from "zustand";
import { useQueryClient } from "@tanstack/react-query";
import { LogOut, PanelsTopLeft } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { authStore } from "@/stores/authStore";

export function Header() {
  const queryClient = useQueryClient();
  const user = useStore(authStore, (state) => state.user);
  const logout = useStore(authStore, (state) => state.logout);

  return (
    <header className="flex h-[72px] items-center justify-between border-b border-stone-200/80 bg-white/85 px-5 backdrop-blur sm:px-8">
      <Link to="/" className="flex items-center gap-3 text-stone-950">
        <span className="flex size-9 items-center justify-center rounded-xl bg-emerald-950 text-white"><PanelsTopLeft className="size-4" /></span>
        <span className="font-semibold tracking-tight">Tesina<span className="ml-1 text-emerald-800">/</span><span className="ml-1 font-normal text-stone-500">Obras</span></span>
      </Link>
      <div className="flex items-center gap-3">
        <span className="hidden text-sm text-stone-500 sm:block">{user?.nombre ?? "Sesión iniciada"}</span>
        <Button variant="ghost" size="sm" onClick={() => { logout(); queryClient.clear(); }} aria-label="Cerrar sesión">
          <LogOut className="size-4" /><span className="hidden sm:inline">Salir</span>
        </Button>
      </div>
    </header>
  );
}
