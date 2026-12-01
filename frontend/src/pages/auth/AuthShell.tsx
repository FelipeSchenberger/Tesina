import { ArrowUpRight, PanelsTopLeft, Ruler, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

export function AuthShell({ children, heading, description, footer }: {
  children: ReactNode;
  heading: string;
  description: string;
  footer: ReactNode;
}) {
  return (
    <main className="grid min-h-screen bg-[#f7f7f4] lg:grid-cols-[1fr_0.95fr]">
      <section className="relative hidden overflow-hidden bg-emerald-950 px-12 py-10 text-white lg:flex lg:flex-col lg:justify-between xl:px-20">
        <div className="absolute -right-40 -top-32 size-[520px] rounded-full border border-white/10" />
        <div className="absolute -right-16 -top-8 size-[360px] rounded-full border border-white/10" />
        <div className="absolute bottom-0 left-0 right-0 h-1/2 bg-gradient-to-t from-black/15 to-transparent" />
        <Link to="/login" className="relative z-10 flex w-fit items-center gap-3 font-semibold tracking-tight">
          <span className="flex size-10 items-center justify-center rounded-xl bg-white/10"><PanelsTopLeft className="size-5" /></span>
          Tesina<span className="font-normal text-emerald-200">/ Obras</span>
        </Link>
        <div className="relative z-10 max-w-xl pb-12">
          <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3 py-1.5 text-xs text-emerald-100">
            <Sparkles className="size-3.5" /> Planificá con más claridad
          </div>
          <h1 className="max-w-lg text-4xl font-medium leading-[1.12] tracking-tight xl:text-5xl">Cada obra empieza con una buena estimación.</h1>
          <p className="mt-5 max-w-md text-base leading-7 text-emerald-100/75">Organizá construcciones, dimensiones y cómputos métricos en un espacio simple para tomar mejores decisiones.</p>
          <div className="mt-10 grid max-w-md grid-cols-2 gap-3">
            <div className="rounded-2xl border border-white/10 bg-white/[0.06] p-4"><Ruler className="size-4 text-emerald-200" /><p className="mt-3 text-sm font-medium">Medidas en metros</p><p className="mt-1 text-xs text-emerald-100/60">Unidades consistentes en el plano.</p></div>
            <div className="rounded-2xl border border-white/10 bg-white/[0.06] p-4"><ArrowUpRight className="size-4 text-emerald-200" /><p className="mt-3 text-sm font-medium">Proyectos ordenados</p><p className="mt-1 text-xs text-emerald-100/60">Toda la información, en un lugar.</p></div>
          </div>
        </div>
        <p className="relative z-10 text-xs text-emerald-100/50">Tesina · Cómputos métricos y presupuestos</p>
      </section>
      <section className="flex min-h-screen items-center justify-center px-5 py-12 sm:px-10">
        <div className="w-full max-w-[420px]">
          <Link to="/login" className="mb-10 flex items-center gap-2 font-semibold text-emerald-950 lg:hidden"><PanelsTopLeft className="size-5" /> Tesina / Obras</Link>
          <p className="text-xs font-bold uppercase tracking-[0.16em] text-emerald-800">Tu espacio de trabajo</p>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight text-stone-950">{heading}</h2>
          <p className="mt-2 text-sm leading-6 text-stone-500">{description}</p>
          <div className="mt-8">{children}</div>
          <div className="mt-7 text-center text-sm text-stone-500">{footer}</div>
        </div>
      </section>
    </main>
  );
}
