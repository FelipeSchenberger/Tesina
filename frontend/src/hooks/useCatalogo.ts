import { useQuery } from "@tanstack/react-query";
import { catalogoApi } from "@/api/catalogo";

export function useRubros() {
  return useQuery({
    queryKey: ["catalogo", "rubros"],
    queryFn: catalogoApi.rubros,
    staleTime: 30 * 60 * 1000,
    gcTime: 60 * 60 * 1000,
  });
}
