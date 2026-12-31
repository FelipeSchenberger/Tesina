import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Navigate, Route, Routes } from "react-router-dom";
import { AppLayout } from "@/components/layout/AppLayout";
import { ProtectedRoute } from "@/components/layout/ProtectedRoute";
import { CanvasPage } from "@/pages/canvas/CanvasPage";
import { DashboardPage } from "@/pages/dashboard/DashboardPage";
import { CorralonPage } from "@/pages/corralon/CorralonPage";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { ComputoPage } from "@/pages/proyectos/ComputoPage";
import { ListaMaterialesPage } from "@/pages/proyectos/ListaMaterialesPage";
import { PresupuestoPage } from "@/pages/proyectos/PresupuestoPage";
import { ProyectoDetailPage } from "@/pages/proyectos/ProyectoDetailPage";
import { SharedProyectoPage } from "@/pages/share/SharedProyectoPage";
import { Toaster } from "@/components/ui/sonner";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30_000, retry: 1, refetchOnWindowFocus: false },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/registro" element={<RegisterPage />} />
        <Route path="/share/:token" element={<SharedProyectoPage />} />
        <Route element={<ProtectedRoute />}>
          <Route element={<AppLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="corralon" element={<CorralonPage />} />
            <Route path="proyectos/:proyectoId" element={<ProyectoDetailPage />} />
            <Route path="proyectos/:proyectoId/computo" element={<ComputoPage />} />
            <Route path="proyectos/:proyectoId/presupuesto" element={<PresupuestoPage />} />
            <Route path="proyectos/:proyectoId/materiales" element={<ListaMaterialesPage />} />
            <Route path="proyectos/:proyectoId/construcciones/:construccionId/canvas" element={<CanvasPage />} />
            <Route path="proyectos/:proyectoId/canvas/:construccionId" element={<CanvasPage />} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      <Toaster />
    </QueryClientProvider>
  );
}
