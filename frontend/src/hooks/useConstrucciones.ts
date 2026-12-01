import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { construccionesApi } from "@/api/construcciones";
import type { ConstruccionCreate, ConstruccionUpdate, UUID } from "@/types";

const key = (proyectoId: UUID) => ["proyectos", proyectoId, "construcciones"] as const;

export function useConstrucciones(proyectoId: UUID) {
  return useQuery({ queryKey: key(proyectoId), queryFn: () => construccionesApi.list(proyectoId), enabled: Boolean(proyectoId) });
}

export function useCrearConstruccion(proyectoId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: ConstruccionCreate) => construccionesApi.create(proyectoId, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key(proyectoId) }),
  });
}

export function useActualizarConstruccion(proyectoId: UUID, id: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: ConstruccionUpdate) => construccionesApi.update(proyectoId, id, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key(proyectoId) }),
  });
}

export function useEliminarConstruccion(proyectoId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: UUID) => construccionesApi.remove(proyectoId, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key(proyectoId) }),
  });
}
