import { api } from "@/lib/axios";
import type { ComponenteCreate, ComponenteResponse, ComponenteUpdate, UUID } from "@/types";

const path = (proyectoId: UUID, construccionId: UUID) =>
  `/api/proyectos/${proyectoId}/construcciones/${construccionId}/componentes`;

export const componentesApi = {
  async list(proyectoId: UUID, construccionId: UUID) {
    const { data } = await api.get<ComponenteResponse[]>(path(proyectoId, construccionId));
    return data;
  },
  async create(proyectoId: UUID, construccionId: UUID, input: ComponenteCreate) {
    const { data } = await api.post<ComponenteResponse>(path(proyectoId, construccionId), input);
    return data;
  },
  async update(proyectoId: UUID, construccionId: UUID, id: UUID, input: ComponenteUpdate) {
    const { data } = await api.put<ComponenteResponse>(`${path(proyectoId, construccionId)}/${id}`, input);
    return data;
  },
  async remove(proyectoId: UUID, construccionId: UUID, id: UUID) {
    await api.delete(`${path(proyectoId, construccionId)}/${id}`);
  },
};
