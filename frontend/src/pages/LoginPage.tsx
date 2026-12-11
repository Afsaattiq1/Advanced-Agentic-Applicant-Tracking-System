import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import {
  ArrowLeft,
  Eye,
  EyeOff,
  GitBranch,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { motion } from "framer-motion";
import { authService } from "../services/authService";
import { normalizeApiError } from "../services/api";
import { useAppStore } from "../store/useAppStore";
import { Button } from "../components/ui/Button";
import { ThemeToggle } from "../components/ui/ThemeToggle";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
  remember: z.boolean().optional(),
});

type LoginForm = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const navigate = useNavigate();
  const setAuth = useAppStore((s) => s.setAuth);
  const [showPw, setShowPw] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "", remember: true },
  });

  const onSubmit = async (values: LoginForm) => {
    setApiError(null);
    try {
      const res = await authService.login(values.email, values.password);
      setAuth(res.user, res.access_token, res.refresh_token);
      navigate("/dashboard");
    } catch (err) {
      const n = normalizeApiError(err);
      setApiError(`${n.message} (${n.code})`);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2 bg-bg text-text">
      {/* Left Brand Panel */}
      <div className="hidden lg:flex flex-col justify-between p-12 primary-gradient text-white relative overflow-hidden">
        <div className="relative z-10 flex items-center gap-3">
          <div className="h-10 w-10 rounded-xl bg-white/15 backdrop-blur flex items-center justify-center">
            <Sparkles className="w-5 h-5" />
          </div>
          <span className="font-display font-bold text-xl tracking-tight">
            Indigo ATS
          </span>
        </div>

        <motion.div
          initial={{ opacity: 0, y: 12 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="relative z-10 max-w-lg space-y-6"
        >
          <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-medium backdrop-blur">
            <GitBranch className="w-3.5 h-3.5" />
            <span>BM25 + BGE-M3 + RRF + Cross-Encoder + 6-Agent State Machine</span>
          </div>
          <h1 className="font-display text-4xl font-extrabold leading-tight">
            Retrieve broadly. Rank carefully. Explain with evidence.
          </h1>
          <p className="text-white/85 text-base leading-relaxed">
            A candidate ranking is a recommendation, not a verdict. Every claim resolves to a stored resume span, every model is registered, and consequential decisions remain human-approved.
          </p>
        </motion.div>

        <div className="relative z-10 flex items-center gap-2 text-xs text-white/80">
          <ShieldCheck className="w-4 h-4" />
          <span>Offline-capable · RBAC & Audit · Evidence-First Explanations</span>
        </div>
      </div>

      {/* Right Login Form */}
      <div className="flex flex-col justify-between p-6 sm:p-12">
        <div className="flex items-center justify-between">
          <Link
            to="/"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-text-muted hover:text-text transition-colors"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back to Welcome</span>
          </Link>
          <ThemeToggle />
        </div>

        <div className="mx-auto w-full max-w-md space-y-6">
          <div>
            <h2 className="font-display text-2xl font-bold text-text">
              Sign in to Indigo ATS
            </h2>
            <p className="mt-1 text-sm text-text-muted">
              Enter your credentials to access your recruiting workspace.
            </p>
          </div>

          {apiError && (
            <div
              role="alert"
              className="rounded-[8px] border border-danger/30 bg-danger/10 px-4 py-3 text-sm text-danger"
            >
              {apiError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            <div>
              <label htmlFor="email" className="block text-xs font-medium text-text mb-1.5">
                Email address
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                {...register("email")}
                className="w-full rounded-[8px] border border-border bg-surface px-3.5 py-2.5 text-sm text-text placeholder:text-text-muted focus:border-primary"
                placeholder="recruiter@ats.local"
              />
              {errors.email && (
                <p className="mt-1 text-xs text-danger">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="block text-xs font-medium text-text mb-1.5">
                Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPw ? "text" : "password"}
                  autoComplete="current-password"
                  {...register("password")}
                  className="w-full rounded-[8px] border border-border bg-surface px-3.5 py-2.5 pr-10 text-sm text-text placeholder:text-text-muted focus:border-primary"
                  placeholder="••••••••"
                />
                <button
                  type="button"
                  onClick={() => setShowPw((v) => !v)}
                  aria-label={showPw ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-text-muted hover:text-text"
                >
                  {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1 text-xs text-danger">{errors.password.message}</p>
              )}
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 text-text-muted cursor-pointer">
                <input type="checkbox" {...register("remember")} className="rounded border-border" />
                Remember me
              </label>
              <Link to="/register" className="font-medium text-primary hover:underline">
                Create account
              </Link>
            </div>

            <Button type="submit" className="w-full" size="lg" loading={isSubmitting}>
              Sign In
            </Button>
          </form>
        </div>

        <p className="text-center text-xs text-text-muted">
          Synthetic & anonymized demo environment.
        </p>
      </div>
    </div>
  );
};
