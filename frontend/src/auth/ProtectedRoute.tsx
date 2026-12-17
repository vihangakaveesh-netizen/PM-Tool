import { Navigate, Outlet, useLocation } from "react-router-dom";

import type { UserRole } from "../types";
import { useAuth } from "./auth-context";

type Props = {
  roles?: UserRole[];
};

export function ProtectedRoute({ roles }: Props) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return <div className="page-center muted">Loading session…</div>;
  }

  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  }

  if (roles && !roles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
