import { BACKEND_CONFIG, compatAdapter, ENDPOINTS } from '@/config/backend.config';
import type { AdminUserRecord, CreateUserPayload, UpdateUserPayload } from '@/types/admin';
import { httpRequest } from './http';

type AnyDict = Record<string, unknown>;

async function loadAdminMock() {
  const mod = await import('@/features/admin/admin.mock');
  return mod.adminMockApi;
}

export const adminApi = {
  async listUsers(): Promise<AdminUserRecord[]> {
    if (BACKEND_CONFIG.useMock) return (await loadAdminMock()).listUsers();
    const res = await httpRequest<unknown>(ENDPOINTS.admin.users);
    const items = Array.isArray(res) ? res : [];
    return items.map((entry) => compatAdapter.normalizeAdminUser((entry ?? {}) as AnyDict));
  },

  async createUser(payload: CreateUserPayload): Promise<AdminUserRecord> {
    if (BACKEND_CONFIG.useMock) return (await loadAdminMock()).createUser(payload);

    // BE không có POST /admin/users -> tạo qua /auth/register (skipAuth không gửi/ghi đè token ADMIN)
    const reg = await httpRequest<AnyDict>(ENDPOINTS.public.register, {
      method: 'POST',
      skipAuth: true,
      body: {
        email: payload.email.trim().toLowerCase(),
        password: payload.password,
        full_name: payload.fullName.trim(),
      },
    });
    const created = compatAdapter.normalizeAdminUser((reg.user ?? reg) as AnyDict);

    if (payload.role === 'ADMIN' || payload.budgetLimitUsd !== 1) {
      return adminApi.updateUser(created.id, {
        role: payload.role,
        budgetLimitUsd: payload.budgetLimitUsd,
      });
    }
    return created;
  },

  async updateUser(userId: string, payload: UpdateUserPayload): Promise<AdminUserRecord> {
    if (BACKEND_CONFIG.useMock) return (await loadAdminMock()).updateUser(userId, payload);

    const body: AnyDict = {};
    if (payload.role !== undefined) body.role = payload.role;
    if (payload.isActive !== undefined) body.is_active = payload.isActive;
    // Giữ nguyên semantics model_fields_set: bỏ key = không đổi, null = bỏ giới hạn
    if ('budgetLimitUsd' in payload && payload.budgetLimitUsd !== undefined) {
      body.budget_limit_usd = payload.budgetLimitUsd;
    }
    if (payload.resetBudgetUsed !== undefined) body.reset_budget_used = payload.resetBudgetUsed;

    const res = await httpRequest<AnyDict>(ENDPOINTS.admin.userDetail(userId), {
      method: 'PATCH',
      body,
    });
    return compatAdapter.normalizeAdminUser(res);
  },
};
