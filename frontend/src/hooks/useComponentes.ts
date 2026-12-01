import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { componentesApi } from "@/api/componentes";
import type { ComponenteCreate, ComponenteUpdate, UUID } from "@/types";

const key = (proyectoId: UUID, construccionId: UUID) =>
  ["proyectos", proyectoId, "construcciones", construccionId, "componentes"] as const;

export function useComponentes(proyectoId: UUID, construccionId: UUID) {
  return useQuery({
    queryKey: key(proyectoId, construccionId),
    queryFn: () => componentesApi.list(proyectoId, construccionId),
    enabled: Boolean(proyectoId && construccionId),
  });
}

export function useCrearComponente(proyectoId: UUID, construccionId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: ComponenteCreate) => componentesApi.create(proyectoId, construccionId, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key(proyectoId, construccionId) }),
  });
}

export function useActualizarComponente(proyectoId: UUID, construccionId: UUID, id: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (input: ComponenteUpdate) => componentesApi.update(proyectoId, construccionId, id, input),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key(proyectoId, construccionId) }),
  });
}

export function useEliminarComponente(proyectoId: UUID, construccionId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: UUID) => componentesApi.remove(proyectoId, construccionId, id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: key(proyectoId, construccionId) }),
  });
}

export const useCreateComponente = useCrearComponente;
export const useUpdateComponente = useActualizarComponente;
export const useDeleteComponente = useEliminarComponente;
