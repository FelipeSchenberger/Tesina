import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import type { UsuarioMeResponse } from "@/types";

interface AuthState {
  user: UsuarioMeResponse | null;
  token: string | null;
  login: (token: string, user?: UsuarioMeResponse | null) => void;
  logout: () => void;
}

export const authStore = create<AuthState>()(
  persist(
    (set) => ({
      user: null,
      token: null,
      login: (token, user = null) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
    }),
    { name: "tesina-auth", storage: createJSONStorage(() => localStorage) },
  ),
);
