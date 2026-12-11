import React from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Lock, SearchX } from "lucide-react";
import { useAppStore } from "../store/useAppStore";
import { Button } from "../components/ui/Button";
import type { UserRole } from "../types/api";

export const ProtectedRoute: React.FC<{
  children: React.ReactNode;
  allowedRoles?: UserRole[];
}> = ({ children, allowedRoles }) => {
  const { user, accessToken } = useAppStore();
  if (!accessToken || !user) {
    return <Navigate to="/login" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <ForbiddenPage />;
  }
  return <>{children}</>;
};

export const ForbiddenPage: React.FC = () => {
  const navigate = useNavigate();
  return (
    <div className="min-h-[60vh] flex items-center justify-center p-6">
      <div className="card-surface max-w-md w-full p-8 text-center">
        <div className="mx-auto mb-4 w-12 h-12 rounded-2xl bg-danger/10 text-danger flex items-center justify-center">
          <Lock className="w-6 h-6" />
        </div>
        <h1 className="font-display text-xl font-bold">Access Restricted</h1>
        <p className="mt-2 text-sm text-text-muted">
          Your current role does not have permission to view this resource. Contact an administrator if you require access.
        </p>
        <Button className="mt-6" onClick={() => navigate("/dashboard")}>
          Return to Dashboard
        </Button>
      </div>
    </div>
  );
};

export const NotFoundPage: React.FC = () => {
  const navigate = useNavigate();
  return (
    <div className="min-h-[60vh] flex items-center justify-center p-6">
      <div className="card-surface max-w-md w-full p-8 text-center">
        <div className="mx-auto mb-4 w-12 h-12 rounded-2xl bg-surface-2 text-text-muted flex items-center justify-center">
          <SearchX className="w-6 h-6" />
        </div>
        <h1 className="font-display text-xl font-bold">Page Not Found</h1>
        <p className="mt-2 text-sm text-text-muted">
          The page you requested does not exist or has been moved.
        </p>
        <Button className="mt-6" onClick={() => navigate("/dashboard")}>
          Go to Dashboard
        </Button>
      </div>
    </div>
  );
};
