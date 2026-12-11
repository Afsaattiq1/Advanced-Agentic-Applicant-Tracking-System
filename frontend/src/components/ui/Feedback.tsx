import React from "react";
import { AlertTriangle, Inbox, RefreshCw } from "lucide-react";
import { Button } from "./Button";

export const Skeleton: React.FC<{ className?: string }> = ({ className = "h-4 w-full" }) => (
  <div className={`animate-pulse rounded-md bg-surface-2 ${className}`} />
);

export const EmptyState: React.FC<{
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  icon?: React.ReactNode;
}> = ({ title, description, actionLabel, onAction, icon }) => (
  <div className="card-surface flex flex-col items-center justify-center p-10 text-center">
    <div className="mb-3 rounded-2xl bg-surface-2 p-3.5 text-text-muted">
      {icon || <Inbox className="w-6 h-6" />}
    </div>
    <h3 className="font-display text-base font-semibold text-text">{title}</h3>
    <p className="mt-1 max-w-md text-sm text-text-muted">{description}</p>
    {actionLabel && onAction && (
      <Button className="mt-5" onClick={onAction}>
        {actionLabel}
      </Button>
    )}
  </div>
);

export const ErrorState: React.FC<{
  title?: string;
  message: string;
  requestId?: string;
  onRetry?: () => void;
}> = ({ title = "Something went wrong", message, requestId, onRetry }) => (
  <div
    role="alert"
    className="card-surface border-danger/30 bg-danger/5 p-6 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4"
  >
    <div className="flex items-start gap-3">
      <AlertTriangle className="w-5 h-5 text-danger shrink-0 mt-0.5" />
      <div>
        <h3 className="font-display text-sm font-semibold text-text">{title}</h3>
        <p className="mt-0.5 text-sm text-text-muted">{message}</p>
        {requestId && (
          <p className="mt-1 font-mono text-xs text-text-muted">
            Reference: {requestId}
          </p>
        )}
      </div>
    </div>
    {onRetry && (
      <Button variant="secondary" size="sm" onClick={onRetry} icon={<RefreshCw className="w-3.5 h-3.5" />}>
        Retry
      </Button>
    )}
  </div>
);
