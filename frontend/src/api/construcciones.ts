import { api } from "@/lib/axios";
import type { ConstruccionCreate, ConstruccionResponse, ConstruccionUpdate, UUID } from "@/types";

const path = (proyectoId: UUID) => `/api/proyectos/${proyectoId}/construcciones`;

export const construccionesApi = {
  async list(proyectoId: UUID) {
    const { data } = await api.get<ConstruccionResponse[]>(path(proyectoId));
    return data;
  },
  async create(proyectoId: UUID, input: ConstruccionCreate) {
    const { data } = await api.post<ConstruccionResponse>(path(proyectoId), input);
    return data;
  },
  async update(proyectoId: UUID, id: UUID, input: ConstruccionUpdate) {
    const { data } = await api.put<ConstruccionResponse>(`${path(proyectoId)}/${id}`, input);
    return data;
  },
  async remove(proyectoId: UUID, id: UUID) {
    await api.delete(`${path(proyectoId)}/${id}`);
  },
};
