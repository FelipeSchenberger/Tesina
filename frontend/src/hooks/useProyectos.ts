import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { proyectosApi } from "@/api/proyectos";
import type { ProyectoCreate, ProyectoUpdate, UUID } from "@/types";

export const proyectoKeys = {
  all: ["proyectos"] as const,
  detail: (id: UUID) => ["proyectos", id] as const,
};

export function useProyectos() {
  return useQuery({ queryKey: proyectoKeys.all, queryFn: proyectosApi.list });
}

export function useProyecto(id: UUID) {
  return useQuery({ queryKey: proyectoKeys.detail(id), queryFn: () => proyectosApi.get(id), enabled: Boolean(id) });
}

export function useCrearProyecto() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: ProyectoCreate) => proyectosApi.create(input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: proyectoKeys.all }),
  });
}

export function useActualizarProyecto(id: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: ProyectoUpdate) => proyectosApi.update(id, input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: proyectoKeys.all });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.detail(id) });
    },
  });
}

export function useEliminarProyecto() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: UUID) => proyectosApi.remove(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: proyectoKeys.all }),
  });
}
