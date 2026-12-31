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
  SharedProyectoResponse,
  ShareTokenResponse,
  UUID,
} from "@/types";

function slugifyFilename(value: string): string {
  const clean = value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9]+/g, "_")
    .replace(/^_+|_+$/g, "")
    .toLowerCase();
  return clean.slice(0, 48) || "proyecto";
}

function extractFilenameFromDisposition(
  header: string | undefined,
  fallback: string,
): string {
  if (!header) return fallback;
  const match = /filename="?([^";]+)"?/i.exec(header);
  return match?.[1]?.trim() || fallback;
}

function triggerBlobDownload(blob: Blob, filename: string): void {
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
}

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

  async downloadPresupuestoExcel(proyectoId: UUID, nombreProyecto: string) {
    const response = await api.get<Blob>(`/api/proyectos/${proyectoId}/exportar/excel`, {
      responseType: "blob",
    });
    const today = new Date().toISOString().slice(0, 10);
    const fallback = `presupuesto_${slugifyFilename(nombreProyecto)}_${today}.xlsx`;
    const filename = extractFilenameFromDisposition(
      response.headers["content-disposition"],
      fallback,
    );
    triggerBlobDownload(response.data, filename);
    return filename;
  },

  async downloadPresupuestoPdf(proyectoId: UUID, nombreProyecto: string) {
    const response = await api.get<Blob>(`/api/proyectos/${proyectoId}/exportar/pdf`, {
      responseType: "blob",
    });
    const today = new Date().toISOString().slice(0, 10);
    const fallback = `presupuesto_${slugifyFilename(nombreProyecto)}_${today}.pdf`;
    const filename = extractFilenameFromDisposition(
      response.headers["content-disposition"],
      fallback,
    );
    triggerBlobDownload(response.data, filename);
    return filename;
  },

  async getOrCreateShareToken(proyectoId: UUID, regenerar = false) {
    const { data } = await api.post<ShareTokenResponse>(
      `/api/proyectos/${proyectoId}/share-token`,
      null,
      { params: regenerar ? { regenerar: true } : undefined },
    );
    return data;
  },

  async getSharedProyecto(token: string) {
    const { data } = await api.get<SharedProyectoResponse>(
      `/api/proyectos/shared/${encodeURIComponent(token)}`,
    );
    return data;
  },
};
