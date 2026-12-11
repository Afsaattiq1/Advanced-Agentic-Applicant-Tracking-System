import React from "react";
import { Moon, Sun } from "lucide-react";
import { applyTheme, useAppStore } from "../../store/useAppStore";

export const ThemeToggle: React.FC = () => {
  const { theme, setTheme } = useAppStore();

  const toggle = () => {
    const isDarkNow = document.documentElement.classList.contains("dark");
    const next = isDarkNow ? "light" : "dark";
    setTheme(next);
    applyTheme(next);
  };

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label="Toggle color theme"
      title={`Theme: ${theme}`}
      className="inline-flex h-9 w-9 items-center justify-center rounded-[8px] border border-border bg-surface text-text-muted hover:text-text hover:bg-surface-2 transition-colors"
    >
      <Sun className="h-4 w-4 hidden dark:block" />
      <Moon className="h-4 w-4 block dark:hidden" />
    </button>
  );
};
