import React from "react";
import { motion } from "framer-motion";
import { Loader2 } from "lucide-react";
import { clsx } from "clsx";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger" | "accent";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  icon?: React.ReactNode;
}

export const Button: React.FC<ButtonProps> = ({
  variant = "primary",
  size = "md",
  loading = false,
  icon,
  children,
  className,
  disabled,
  ...props
}) => {
  const base =
    "inline-flex items-center justify-center gap-2 whitespace-nowrap font-medium rounded-[8px] transition-colors focus-visible:outline-none disabled:opacity-50 disabled:pointer-events-none select-none";
  const sizes = {
    sm: "text-xs px-3 py-1.5",
    md: "text-sm px-4 py-2",
    lg: "text-sm px-5 py-2.5",
  };
  const variants = {
    primary: "primary-gradient text-white shadow-sm hover:opacity-95",
    secondary:
      "bg-surface-2 text-text border border-border hover:bg-border/40",
    ghost: "bg-transparent text-text-muted hover:text-text hover:bg-surface-2",
    danger: "bg-danger text-white hover:opacity-90",
    accent: "bg-accent text-white hover:opacity-90",
  };

  return (
    <motion.button
      whileTap={{ scale: 0.98 }}
      transition={{ duration: 0.12 }}
      className={clsx(base, sizes[size], variants[variant], className)}
      disabled={disabled || loading}
      {...(props as any)}
    >
      {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : icon}
      {children}
    </motion.button>
  );
};
