import { api } from "@/lib/axios";
import type {
  FactorKResponse,
  FactorKUpdate,
  ProyectoCreate,
  ProyectoListResponse,
  ProyectoResponse,
  ProyectoUpdate,
  SharedProyectoResponse,
  UUID,
} from "@/types";

export const proyectosApi = {
  async list() {
    const { data } = await api.get<ProyectoListResponse[]>("/api/proyectos");
    return data;
  },
  async get(id: UUID) {
    const { data } = await api.get<ProyectoResponse>(`/api/proyectos/${id}`);
    return data;
  },
  async create(input: ProyectoCreate) {
    const { data } = await api.post<ProyectoResponse>("/api/proyectos", input);
    return data;
  },
  async update(id: UUID, input: ProyectoUpdate) {
    const { data } = await api.put<ProyectoResponse>(`/api/proyectos/${id}`, input);
    return data;
  },
  async remove(id: UUID) {
    await api.delete(`/api/proyectos/${id}`);
  },
  async getShared(token: string) {
    const { data } = await api.get<SharedProyectoResponse>(`/api/proyectos/shared/${token}`);
    return data;
  },
  async getFactorK(id: UUID) {
    const { data } = await api.get<FactorKResponse>(`/api/proyectos/${id}/factor-k`);
    return data;
  },
  async updateFactorK(id: UUID, input: FactorKUpdate) {
    const { data } = await api.put<FactorKResponse>(`/api/proyectos/${id}/factor-k`, input);
    return data;
  },
};
