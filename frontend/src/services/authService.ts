import { api } from "./api";
import type { TokenResponse, User } from "../types/api";

export const authService = {
  async login(email: string, password: string): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>("/auth/login", { email, password });
    return data;
  },
  async register(name: string, email: string, password: string): Promise<User> {
    const { data } = await api.post<User>("/auth/register", { name, email, password });
    return data;
  },
  async logout(): Promise<void> {
    await api.post("/auth/logout");
  },
  async me(): Promise<User> {
    const { data } = await api.get<User>("/users/me");
    return data;
  },
  async dashboard() {
    const { data } = await api.get("/dashboard");
    return data;
  },
};
