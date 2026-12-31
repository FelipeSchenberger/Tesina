import { NavLink } from "react-router-dom";
import { LayoutDashboard, Store } from "lucide-react";
import { cn } from "@/lib/utils";

const links = [
  { to: "/", label: "Resumen y proyectos", icon: LayoutDashboard, end: true },
  { to: "/corralon", label: "Precios de corralón", icon: Store, end: false },
];

export function Sidebar() {
  return (
    <aside className="hidden w-60 shrink-0 border-r border-stone-200/80 bg-[#fbfbf8] px-4 py-7 lg:block">
      <p className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[0.16em] text-stone-400">Espacio de trabajo</p>
      <nav className="grid gap-1">
        {links.map(({ to, label, icon: Icon, end }, index) => (
          <NavLink
            key={`${label}-${index}`}
            to={to}
            end={end}
            className={({ isActive }) => cn(
              "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition",
              isActive ? "bg-emerald-950 text-white shadow-sm" : "text-stone-600 hover:bg-stone-100 hover:text-stone-950",
            )}
          >
            <Icon className="size-4" />{label}
          </NavLink>
        ))}
      </nav>
      <div className="mt-8 rounded-2xl border border-emerald-900/10 bg-emerald-950/[0.035] p-4">
        <p className="text-xs font-semibold text-emerald-950">Estimaciones claras</p>
        <p className="mt-1.5 text-xs leading-5 text-stone-500">Organizá tus obras y consultá sus cómputos desde un mismo lugar.</p>
      </div>
    </aside>
  );
}
