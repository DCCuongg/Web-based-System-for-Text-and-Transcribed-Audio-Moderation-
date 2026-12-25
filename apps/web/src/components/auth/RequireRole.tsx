import type { ReactNode } from 'react';
import { useAuthStore } from '@/store/useAuthStore';
import type { Role } from '@/types/domain';

interface RequireRoleProps {
  role: Role;
  fallback?: ReactNode;
  children: ReactNode;
}

export function RequireRole({ role, fallback = null, children }: RequireRoleProps) {
  const user = useAuthStore((s) => s.user);
  if (!user || user.role !== role) {
    return <>{fallback}</>;
  }
  return <>{children}</>;
}
