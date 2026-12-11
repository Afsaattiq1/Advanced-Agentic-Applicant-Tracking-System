import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, Circle, Sparkles } from "lucide-react";
import { authService } from "../services/authService";
import { normalizeApiError } from "../services/api";
import { Button } from "../components/ui/Button";
import { ThemeToggle } from "../components/ui/ThemeToggle";

const registerSchema = z
  .object({
    name: z.string().min(2, "Name must be at least 2 characters"),
    email: z.string().email("Enter a valid email"),
    password: z
      .string()
      .min(8, "At least 8 characters")
      .regex(/[A-Z]/, "Include an uppercase letter")
      .regex(/[a-z]/, "Include a lowercase letter")
      .regex(/\d/, "Include a digit"),
    confirmPassword: z.string(),
  })
  .refine((d) => d.password === d.confirmPassword, {
    message: "Passwords do not match",
    path: ["confirmPassword"],
  });

type RegisterForm = z.infer<typeof registerSchema>;

export const RegisterPage: React.FC = () => {
  const navigate = useNavigate();
  const [apiError, setApiError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterForm>({
    resolver: zodResolver(registerSchema),
    defaultValues: { name: "", email: "", password: "", confirmPassword: "" },
  });

  const pw = watch("password") || "";
  const rules = [
    { label: "8+ characters", ok: pw.length >= 8 },
    { label: "Uppercase letter", ok: /[A-Z]/.test(pw) },
    { label: "Lowercase letter", ok: /[a-z]/.test(pw) },
    { label: "Number", ok: /\d/.test(pw) },
  ];
  const strength = rules.filter((r) => r.ok).length;

  const onSubmit = async (values: RegisterForm) => {
    setApiError(null);
    try {
      await authService.register(values.name, values.email, values.password);
      setSuccess(true);
      setTimeout(() => navigate("/login"), 1200);
    } catch (err) {
      const n = normalizeApiError(err);
      setApiError(n.message);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-between bg-bg text-text p-6">
      <div className="flex items-center justify-between max-w-5xl w-full mx-auto">
        <Link to="/login" className="flex items-center gap-2">
          <div className="h-9 w-9 rounded-xl primary-gradient flex items-center justify-center text-white">
            <Sparkles className="w-4 h-4" />
          </div>
          <span className="font-display font-bold">Indigo ATS</span>
        </Link>
        <ThemeToggle />
      </div>

      <div className="mx-auto w-full max-w-md card-surface p-8 space-y-5">
        <div>
          <h1 className="font-display text-2xl font-bold">Create recruiter account</h1>
          <p className="mt-1 text-sm text-text-muted">
            Self-registered accounts default to the <code className="font-mono">recruiter</code> role.
          </p>
        </div>

        {apiError && (
          <div role="alert" className="rounded-[8px] border border-danger/30 bg-danger/10 p-3 text-sm text-danger">
            {apiError}
          </div>
        )}

        {success && (
          <div className="rounded-[8px] border border-success/30 bg-success/10 p-3 text-sm text-success">
            Account created! Redirecting to login…
          </div>
        )}

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          <div>
            <label htmlFor="name" className="block text-xs font-medium mb-1">Full name</label>
            <input
              id="name"
              {...register("name")}
              className="w-full rounded-[8px] border border-border bg-surface px-3.5 py-2 text-sm"
              placeholder="Alex Rivera"
            />
            {errors.name && <p className="mt-1 text-xs text-danger">{errors.name.message}</p>}
          </div>

          <div>
            <label htmlFor="reg-email" className="block text-xs font-medium mb-1">Work email</label>
            <input
              id="reg-email"
              type="email"
              {...register("email")}
              className="w-full rounded-[8px] border border-border bg-surface px-3.5 py-2 text-sm"
              placeholder="alex@company.local"
            />
            {errors.email && <p className="mt-1 text-xs text-danger">{errors.email.message}</p>}
          </div>

          <div>
            <label htmlFor="reg-pw" className="block text-xs font-medium mb-1">Password</label>
            <input
              id="reg-pw"
              type="password"
              {...register("password")}
              className="w-full rounded-[8px] border border-border bg-surface px-3.5 py-2 text-sm"
            />
            {/* Strength meter */}
            <div className="mt-2 grid grid-cols-4 gap-1.5">
              {[1, 2, 3, 4].map((idx) => (
                <div
                  key={idx}
                  className={`h-1.5 rounded-full transition-colors ${
                    strength >= idx
                      ? strength === 4
                        ? "bg-success"
                        : "bg-warning"
                      : "bg-surface-2"
                  }`}
                />
              ))}
            </div>
            <ul className="mt-2 grid grid-cols-2 gap-1 text-xs text-text-muted">
              {rules.map((r) => (
                <li key={r.label} className="flex items-center gap-1.5">
                  {r.ok ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-success" />
                  ) : (
                    <Circle className="w-3.5 h-3.5" />
                  )}
                  <span>{r.label}</span>
                </li>
              ))}
            </ul>
          </div>

          <div>
            <label htmlFor="confirm-pw" className="block text-xs font-medium mb-1">Confirm password</label>
            <input
              id="confirm-pw"
              type="password"
              {...register("confirmPassword")}
              className="w-full rounded-[8px] border border-border bg-surface px-3.5 py-2 text-sm"
            />
            {errors.confirmPassword && (
              <p className="mt-1 text-xs text-danger">{errors.confirmPassword.message}</p>
            )}
          </div>

          <p className="text-[11px] text-text-muted">
            By registering, you agree to process only authorized synthetic/applicant data in accordance with privacy and retention policies.
          </p>

          <Button type="submit" className="w-full" loading={isSubmitting}>
            Register
          </Button>
        </form>

        <p className="text-center text-xs text-text-muted">
          Already have an account?{" "}
          <Link to="/login" className="text-primary font-medium hover:underline">
            Sign in
          </Link>
        </p>
      </div>

      <div />
    </div>
  );
};
