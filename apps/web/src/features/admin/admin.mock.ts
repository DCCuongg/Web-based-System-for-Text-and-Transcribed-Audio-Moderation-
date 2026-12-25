import type { AdminUserRecord, CreateUserPayload, UpdateUserPayload } from '@/types/admin';

const adminUsersStore: AdminUserRecord[] = [
  {
    id: 'u-admin-1',
    email: 'admin@modguard.local',
    fullName: 'Dương Chí Cường',
    role: 'ADMIN',
    budgetUsedUsd: 0.004,
    budgetLimitUsd: 5.0,
    isActive: true,
    createdAt: '2026-12-01T08:00:00Z',
    reportCount: 4,
  },
  {
    id: 'u-user-1',
    email: 'user@modguard.local',
    fullName: 'Nguyễn Minh Anh',
    role: 'USER',
    budgetUsedUsd: 0.012,
    budgetLimitUsd: 2.0,
    isActive: true,
    createdAt: '2026-12-10T09:30:00Z',
    reportCount: 2,
  },
];

export const adminMockApi = {
  async listUsers(): Promise<AdminUserRecord[]> {
    return adminUsersStore.map((u) => ({ ...u }));
  },

  async createUser(payload: CreateUserPayload): Promise<AdminUserRecord> {
    const created: AdminUserRecord = {
      id: `u-${Date.now()}`,
      email: payload.email.trim().toLowerCase(),
      fullName: payload.fullName.trim(),
      role: payload.role,
      budgetUsedUsd: 0,
      budgetLimitUsd: payload.budgetLimitUsd,
      isActive: true,
      createdAt: new Date().toISOString(),
      reportCount: 0,
    };
    adminUsersStore.push(created);
    return { ...created };
  },

  async updateUser(userId: string, payload: UpdateUserPayload): Promise<AdminUserRecord> {
    const found = adminUsersStore.find((u) => u.id === userId);
    if (!found) throw new Error('Không tìm thấy tài khoản.');
    if (payload.role !== undefined) found.role = payload.role;
    if ('budgetLimitUsd' in payload && payload.budgetLimitUsd !== undefined) {
      found.budgetLimitUsd = payload.budgetLimitUsd;
    }
    if (payload.isActive !== undefined) found.isActive = payload.isActive;
    if (payload.resetBudgetUsed) found.budgetUsedUsd = 0;
    return { ...found };
  },
};
