import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router";

import type { Role } from "../api/types";
import { useAuth } from "../auth/useAuth";
import { Loading } from "./ui";

export function RequireAuth({ role, children }: { role?: Role; children: ReactNode }) {
  const { user, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) return <Loading />;
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />;
  if (role && user.role !== role) {
    return <p className="alert alert-error">You do not have access to this page.</p>;
  }
  return children;
}
