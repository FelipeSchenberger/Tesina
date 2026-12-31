import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { calculoApi } from "@/api/calculo";
import { proyectoKeys } from "@/hooks/useProyectos";
import type {
  FactorKUpdate,
  ParametrosObraFactorK,
  ProductoCorralonUpdate,
  UUID,
} from "@/types";

export const calculoKeys = {
  componentesAutomaticos: (proyectoId: UUID, construccionId?: UUID) =>
    ["proyectos", proyectoId, "componentes-automaticos", construccionId ?? "all"] as const,
  advertencias: (proyectoId: UUID) => ["proyectos", proyectoId, "advertencias"] as const,
  presupuesto: (proyectoId: UUID) => ["proyectos", proyectoId, "presupuesto"] as const,
  listaMateriales: (proyectoId: UUID) => ["proyectos", proyectoId, "lista-materiales"] as const,
  factorK: (proyectoId: UUID) => ["proyectos", proyectoId, "factor-k"] as const,
  corralon: (categoria?: string, q?: string) =>
    ["corralon", "productos", categoria ?? "all", q ?? ""] as const,
  shared: (token: string) => ["proyectos", "shared", token] as const,
};

export function useComponentesAutomaticos(proyectoId: UUID, construccionId?: UUID) {
  return useQuery({
    queryKey: calculoKeys.componentesAutomaticos(proyectoId, construccionId),
    queryFn: () => calculoApi.getComponentesAutomaticos(proyectoId, construccionId),
    enabled: Boolean(proyectoId),
  });
}

export function useAdvertencias(proyectoId: UUID) {
  return useQuery({
    queryKey: calculoKeys.advertencias(proyectoId),
    queryFn: () => calculoApi.getAdvertencias(proyectoId),
    enabled: Boolean(proyectoId),
  });
}

export function usePresupuesto(proyectoId: UUID) {
  return useQuery({
    queryKey: calculoKeys.presupuesto(proyectoId),
    queryFn: () => calculoApi.getPresupuesto(proyectoId),
    enabled: Boolean(proyectoId),
  });
}

export function useFactorK(proyectoId: UUID) {
  return useQuery({
    queryKey: calculoKeys.factorK(proyectoId),
    queryFn: () => calculoApi.getFactorK(proyectoId),
    enabled: Boolean(proyectoId),
  });
}

export function useRecalcularEstructura(proyectoId: UUID, construccionId?: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (overrideConstruccionId?: UUID) =>
      calculoApi.recalcularComponentesAutomaticos(
        proyectoId,
        overrideConstruccionId ?? construccionId,
      ),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["proyectos", proyectoId, "componentes-automaticos"] });
      queryClient.invalidateQueries({ queryKey: calculoKeys.advertencias(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.presupuesto(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.listaMateriales(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.factorK(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.detail(proyectoId) });
      if (construccionId) {
        queryClient.invalidateQueries({
          queryKey: ["proyectos", proyectoId, "construcciones", construccionId, "componentes"],
        });
      } else {
        queryClient.invalidateQueries({ queryKey: ["proyectos", proyectoId, "construcciones"] });
      }
    },
  });
}

export function useUpdateFactorK(proyectoId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: FactorKUpdate) => calculoApi.updateFactorK(proyectoId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: calculoKeys.factorK(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.detail(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.all });
      queryClient.invalidateQueries({ queryKey: calculoKeys.presupuesto(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.advertencias(proyectoId) });
    },
  });
}

export function useResetFactorKAutomatico(proyectoId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: ParametrosObraFactorK) =>
      calculoApi.resetFactorKAutomatico(proyectoId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: calculoKeys.factorK(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.detail(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.all });
      queryClient.invalidateQueries({ queryKey: calculoKeys.presupuesto(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.advertencias(proyectoId) });
    },
  });
}

export function useCerrarProyecto(proyectoId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => calculoApi.cerrarProyecto(proyectoId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: proyectoKeys.detail(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.all });
      queryClient.invalidateQueries({ queryKey: calculoKeys.presupuesto(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.listaMateriales(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.factorK(proyectoId) });
      queryClient.invalidateQueries({ queryKey: calculoKeys.advertencias(proyectoId) });
    },
  });
}

export function useListaMateriales(proyectoId: UUID) {
  return useQuery({
    queryKey: calculoKeys.listaMateriales(proyectoId),
    queryFn: () => calculoApi.getListaMateriales(proyectoId),
    enabled: Boolean(proyectoId),
  });
}

export function useProductosCorralon(categoria?: string, q?: string) {
  return useQuery({
    queryKey: calculoKeys.corralon(categoria, q),
    queryFn: () =>
      calculoApi.getProductosCorralon({
        categoria: categoria && categoria !== "all" ? categoria : undefined,
        q: q?.trim() ? q.trim() : undefined,
      }),
  });
}

export function useUpdateProductoCorralon() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ productoId, payload }: { productoId: UUID; payload: ProductoCorralonUpdate }) =>
      calculoApi.updateProductoCorralon(productoId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["corralon", "productos"] });
      queryClient.invalidateQueries({ queryKey: ["proyectos"] });
    },
  });
}

export function useShareToken(proyectoId: UUID) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (regenerar?: boolean) => calculoApi.getOrCreateShareToken(proyectoId, Boolean(regenerar)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: proyectoKeys.detail(proyectoId) });
      queryClient.invalidateQueries({ queryKey: proyectoKeys.all });
    },
  });
}

export function useSharedProyecto(token: string) {
  return useQuery({
    queryKey: calculoKeys.shared(token),
    queryFn: () => calculoApi.getSharedProyecto(token),
    enabled: Boolean(token.trim()),
    retry: false,
  });
}
