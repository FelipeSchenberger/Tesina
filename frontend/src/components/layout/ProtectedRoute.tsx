import { Navigate, Outlet, useLocation } from "react-router-dom";
import { useStore } from "zustand";
import { authStore } from "@/stores/authStore";

export function ProtectedRoute() {
  const token = useStore(authStore, (state) => state.token);
  const location = useLocation();
  if (!token) return <Navigate to="/login" replace state={{ from: location }} />;
  return <Outlet />;
}
