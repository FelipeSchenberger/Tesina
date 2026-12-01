import { api } from "@/lib/axios";
import type { ItemPresupuestoResponse, RubroResponse, UUID } from "@/types";

export const catalogoApi = {
  async rubros() {
    const { data } = await api.get<RubroResponse[]>("/api/rubros");
    return data;
  },
  async items(rubroId?: UUID) {
    const { data } = await api.get<ItemPresupuestoResponse[]>("/api/catalogo/items", {
      params: rubroId ? { rubro_id: rubroId } : undefined,
    });
    return data;
  },
};
