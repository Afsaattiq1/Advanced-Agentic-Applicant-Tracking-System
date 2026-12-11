import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { User } from "../types/api";

type ThemeMode = "light" | "dark" | "system";

interface AppState {
  theme: ThemeMode;
  sidebarCollapsed: boolean;
  activeJobId: string | null;
  user: User | null;
  accessToken: string | null;
  refreshToken: string | null;
  setTheme: (theme: ThemeMode) => void;
  toggleSidebar: () => void;
  setActiveJobId: (jobId: string | null) => void;
  setAuth: (user: User, accessToken: string, refreshToken: string) => void;
  clearAuth: () => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      theme: "system",
      sidebarCollapsed: false,
      activeJobId: null,
      user: null,
      accessToken: null,
      refreshToken: null,
      setTheme: (theme) => set({ theme }),
      toggleSidebar: () => set((s) => ({ sidebarCollapsed: !s.sidebarCollapsed })),
      setActiveJobId: (activeJobId) => set({ activeJobId }),
      setAuth: (user, accessToken, refreshToken) =>
        set({ user, accessToken, refreshToken }),
      clearAuth: () => set({ user: null, accessToken: null, refreshToken: null }),
    }),
    {
      name: "indigo-ats-store",
      partialize: (state) => ({
        theme: state.theme,
        sidebarCollapsed: state.sidebarCollapsed,
        activeJobId: state.activeJobId,
        user: state.user,
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
      }),
    }
  )
);

export function applyTheme(theme: ThemeMode) {
  const root = document.documentElement;
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
  const isDark = theme === "dark" || (theme === "system" && prefersDark);
  root.classList.toggle("dark", isDark);
}
