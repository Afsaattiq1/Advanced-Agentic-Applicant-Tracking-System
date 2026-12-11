import React, { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Cpu } from "lucide-react";

export const ScoreRing: React.FC<{
  score: number;
  size?: number;
  strokeWidth?: number;
}> = ({ score, size = 48, strokeWidth = 5 }) => {
  const clamped = Math.max(0, Math.min(100, score));
  const r = (size - strokeWidth) / 2;
  const circ = 2 * Math.PI * r;
  const offset = circ - (clamped / 100) * circ;

  const strokeColor =
    clamped >= 75
      ? "var(--accent)"
      : clamped >= 50
      ? "var(--primary)"
      : "var(--warning)";

  return (
    <div
      className="relative inline-flex items-center justify-center"
      style={{ width: size, height: size }}
      aria-label={`Score ${clamped.toFixed(1)} out of 100`}
    >
      <svg width={size} height={size} className="-rotate-90">
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="var(--border)"
          strokeWidth={strokeWidth}
        />
        <motion.circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={strokeColor}
          strokeWidth={strokeWidth}
          strokeLinecap="round"
          strokeDasharray={circ}
          initial={{ strokeDashoffset: circ }}
          animate={{ strokeDashoffset: offset }}
          transition={{ duration: 0.55, ease: "easeOut" }}
        />
      </svg>
      <span className="absolute font-mono text-xs font-semibold text-text">
        {Math.round(clamped)}
      </span>
    </div>
  );
};

export const ModelChip: React.FC<{ modelId: string }> = ({ modelId }) => (
  <span
    title={`Registered model: ${modelId}`}
    className="inline-flex items-center gap-1 rounded-md border border-primary/25 bg-primary/10 px-2 py-0.5 font-mono text-[11px] font-medium text-primary"
  >
    <Cpu className="w-3 h-3" />
    {modelId}
  </span>
);

export const KpiCard: React.FC<{
  label: string;
  value: number;
  icon: React.ReactNode;
  hint?: string;
}> = ({ label, value, icon, hint }) => {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    let frame = 0;
    const totalFrames = 18;
    const timer = setInterval(() => {
      frame += 1;
      setDisplay(Math.round((value * frame) / totalFrames));
      if (frame >= totalFrames) {
        setDisplay(value);
        clearInterval(timer);
      }
    }, 18);
    return () => clearInterval(timer);
  }, [value]);

  return (
    <div className="card-surface p-5 flex items-start justify-between gap-4">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-text-muted">
          {label}
        </p>
        <p className="mt-2 font-display text-3xl font-bold text-text tabular-nums">
          {display}
        </p>
        {hint && <p className="mt-1 text-xs text-text-muted">{hint}</p>}
      </div>
      <div className="rounded-xl bg-primary/10 p-2.5 text-primary">{icon}</div>
    </div>
  );
};
