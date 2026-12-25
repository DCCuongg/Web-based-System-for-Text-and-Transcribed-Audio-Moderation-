import type { AuthUser, Role } from './domain';

export interface AdminUserRecord extends AuthUser {
  createdAt: string;
  reportCount: number;
}

export interface CreateUserPayload {
  email: string;
  fullName: string;
  password: string;
  role: Role;
  budgetLimitUsd: number | null;
}

export interface UpdateUserPayload {
  role?: Role;
  budgetLimitUsd?: number | null; // bỏ key = giữ nguyên; null = bỏ giới hạn
  isActive?: boolean;
  resetBudgetUsed?: boolean;
}
