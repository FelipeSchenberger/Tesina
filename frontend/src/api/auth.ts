import { api } from "@/lib/axios";
import type { TokenResponse, UsuarioCreate, UsuarioLogin, UsuarioMeResponse, UsuarioResponse } from "@/types";

export const authApi = {
  async register(data: UsuarioCreate) {
    const { data: user } = await api.post<UsuarioResponse>("/api/register", data);
    return user;
  },
  async login(data: UsuarioLogin) {
    const { data: token } = await api.post<TokenResponse>("/api/login", data);
    return token;
  },
  async me() {
    const { data } = await api.get<UsuarioMeResponse>("/api/me");
    return data;
  },
};
