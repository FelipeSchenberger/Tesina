import { api } from "@/lib/axios";
import type {
  AdvertenciaResponse,
  CierreProyectoResponse,
  ComponenteAutomaticoResponse,
  FactorKResponse,
  FactorKUpdate,
  ListaMaterialesResponse,
  ParametrosObraFactorK,
  PresupuestoResponse,
  ProductoCorralonResponse,
  ProductoCorralonUpdate,
  RecalculoEstructuraResponse,
  UUID,
} from "@/types";

export const calculoApi = {
  async recalcularComponentesAutomaticos(proyectoId: UUID, construccionId?: UUID) {
    const { data } = await api.post<RecalculoEstructuraResponse>(
      `/api/proyectos/${proyectoId}/componentes-automaticos/recalcular`,
      null,
      { params: construccionId ? { construccion_id: construccionId } : undefined },
    );
    return data;
  },

  async getComponentesAutomaticos(proyectoId: UUID, construccionId?: UUID) {
    const { data } = await api.get<ComponenteAutomaticoResponse[]>(
      `/api/proyectos/${proyectoId}/componentes-automaticos`,
      { params: construccionId ? { construccion_id: construccionId } : undefined },
    );
    return data;
  },

  async getAdvertencias(proyectoId: UUID) {
    const { data } = await api.get<AdvertenciaResponse[]>(
      `/api/proyectos/${proyectoId}/advertencias`,
    );
    return data;
  },

  async getPresupuesto(proyectoId: UUID) {
    const { data } = await api.get<PresupuestoResponse>(
      `/api/proyectos/${proyectoId}/presupuesto`,
    );
    return data;
  },

  async getFactorK(proyectoId: UUID) {
    const { data } = await api.get<FactorKResponse>(
      `/api/proyectos/${proyectoId}/factor-k`,
    );
    return data;
  },

  async updateFactorK(proyectoId: UUID, payload: FactorKUpdate) {
    const { data } = await api.put<FactorKResponse>(
      `/api/proyectos/${proyectoId}/factor-k`,
      payload,
    );
    return data;
  },

  async resetFactorKAutomatico(proyectoId: UUID, payload: ParametrosObraFactorK) {
    const { data } = await api.put<FactorKResponse>(
      `/api/proyectos/${proyectoId}/factor-k/parametros`,
      payload,
    );
    return data;
  },

  async cerrarProyecto(proyectoId: UUID) {
    const { data } = await api.put<CierreProyectoResponse>(
      `/api/proyectos/${proyectoId}/cerrar`,
    );
    return data;
  },

  async getListaMateriales(proyectoId: UUID) {
    const { data } = await api.get<ListaMaterialesResponse>(
      `/api/proyectos/${proyectoId}/lista-materiales`,
    );
    return data;
  },

  async getProductosCorralon(params?: { categoria?: string; q?: string }) {
    const { data } = await api.get<ProductoCorralonResponse[]>(
      "/api/corralon/productos",
      { params },
    );
    return data;
  },

  async updateProductoCorralon(productoId: UUID, payload: ProductoCorralonUpdate) {
    const { data } = await api.put<ProductoCorralonResponse>(
      `/api/corralon/productos/${productoId}`,
      payload,
    );
    return data;
  },
};
