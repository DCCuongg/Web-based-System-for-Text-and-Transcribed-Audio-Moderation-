import { useEffect, useState, type FormEvent } from 'react';
import { Loader2, Plus, RotateCcw, Users } from 'lucide-react';
import { adminApi } from '@/api/admin.api';
import type { AdminUserRecord } from '@/types/admin';
import type { Role } from '@/types/domain';

function parseBudgetInput(raw: string): { ok: true; value: number | null } | { ok: false } {
  const trimmed = raw.trim();
  if (trimmed === '') {
    return { ok: true, value: null };
  }
  const parsed = Number(trimmed);
  if (!Number.isFinite(parsed) || parsed < 0) {
    return { ok: false };
  }
  return { ok: true, value: parsed };
}

export default function AdminUsersPage() {
  const [users, setUsers] = useState<AdminUserRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<Role>('USER');
  const [budgetLimitUsd, setBudgetLimitUsd] = useState('1.00');

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await adminApi.listUsers();
      setUsers(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không tải được danh sách người dùng.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);

    const trimmedName = fullName.trim();
    const trimmedEmail = email.trim();
    if (trimmedName.length < 2) {
      setError('Họ tên phải có ít nhất 2 ký tự.');
      return;
    }
    if (password.length < 6) {
      setError('Mật khẩu phải có ít nhất 6 ký tự.');
      return;
    }
    const parsedBudget = parseBudgetInput(budgetLimitUsd);
    if (!parsedBudget.ok) {
      setError('Hạn mức ngân sách không hợp lệ (nhập số >= 0 hoặc để trống để bỏ giới hạn).');
      return;
    }

    setIsCreating(true);
    try {
      const created = await adminApi.createUser({
        email: trimmedEmail,
        fullName: trimmedName,
        password,
        role,
        budgetLimitUsd: parsedBudget.value,
      });
      setUsers((prev) => [...prev, created]);
      setEmail('');
      setFullName('');
      setPassword('');
      setRole('USER');
      setBudgetLimitUsd('1.00');
      setShowCreate(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Tạo người dùng thất bại.');
    } finally {
      setIsCreating(false);
    }
  };

  const handleToggleActive = async (target: AdminUserRecord) => {
    setError(null);
    try {
      const updated = await adminApi.updateUser(target.id, { isActive: !target.isActive });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cập nhật trạng thái thất bại.');
    }
  };

  const handleChangeRole = async (target: AdminUserRecord, nextRole: Role) => {
    setError(null);
    try {
      const updated = await adminApi.updateUser(target.id, { role: nextRole });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Đổi quyền thất bại.');
    }
  };

  const handleBudgetUpdate = async (target: AdminUserRecord) => {
    setError(null);
    const current = target.budgetLimitUsd === null ? '' : String(target.budgetLimitUsd);
    const raw = window.prompt(
      `Nhập hạn mức ngân sách mới (USD) cho ${target.email}.\nĐể trống để đặt Không giới hạn (∞):`,
      current,
    );
    if (raw === null) return;

    const parsedBudget = parseBudgetInput(raw);
    if (!parsedBudget.ok) {
      setError('Hạn mức không hợp lệ (nhập số >= 0 hoặc để trống để bỏ giới hạn).');
      return;
    }

    try {
      const updated = await adminApi.updateUser(target.id, { budgetLimitUsd: parsedBudget.value });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cập nhật hạn mức thất bại.');
    }
  };

  const handleResetBudget = async (target: AdminUserRecord) => {
    setError(null);
    try {
      const updated = await adminApi.updateUser(target.id, { resetBudgetUsed: true });
      setUsers((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Đặt lại ngân sách đã dùng thất bại.');
    }
  };

  return (
    <div className="mx-auto max-w-5xl px-6 py-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-600">
            <Users className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Quản trị người dùng</h2>
            <p className="text-xs text-slate-500">Chỉ dành cho tài khoản quyền ADMIN</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setShowCreate((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-full bg-slate-900 px-4 py-2 text-xs font-medium text-white hover:bg-slate-800"
        >
          <Plus className="h-3.5 w-3.5" />
          Thêm người dùng
        </button>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </div>
      )}

      {showCreate && (
        <form
          onSubmit={(e) => void handleCreate(e)}
          className="mb-6 grid gap-3 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-5"
        >
          <input
            type="text"
            required
            minLength={2}
            maxLength={120}
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Họ tên"
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-blue-500"
          />
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-blue-500"
          />
          <input
            type="password"
            required
            minLength={6}
            maxLength={128}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Mật khẩu (>= 6 ký tự)"
            className="rounded-xl border border-slate-200 px-3 py-2 text-xs outline-none focus:border-blue-500"
          />
          <div className="flex gap-2">
            <select
              value={role}
              onChange={(e) => setRole(e.target.value as Role)}
              className="w-24 rounded-xl border border-slate-200 px-2 py-2 text-xs outline-none"
            >
              <option value="USER">USER</option>
              <option value="ADMIN">ADMIN</option>
            </select>
            <input
              type="number"
              step="0.5"
              min="0"
              value={budgetLimitUsd}
              onChange={(e) => setBudgetLimitUsd(e.target.value)}
              placeholder="USD (trống = ∞)"
              className="w-full rounded-xl border border-slate-200 px-2.5 py-2 text-xs outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={isCreating}
            className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-blue-600 px-4 py-2 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            {isCreating && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            Tạo tài khoản
          </button>
        </form>
      )}

      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white shadow-sm">
        {loading ? (
          <div className="flex items-center justify-center gap-2 py-12 text-sm text-slate-500">
            <Loader2 className="h-4 w-4 animate-spin" />
            Đang tải danh sách...
          </div>
        ) : (
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-slate-500">
              <tr>
                <th className="px-4 py-3 font-medium">Người dùng</th>
                <th className="px-4 py-3 font-medium">Quyền</th>
                <th className="px-4 py-3 font-medium">Ngân sách (USD)</th>
                <th className="px-4 py-3 font-medium">Trạng thái</th>
                <th className="px-4 py-3 text-right font-medium">Thao tác</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50/70">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-900">{u.fullName}</div>
                    <div className="text-slate-500">{u.email}</div>
                  </td>
                  <td className="px-4 py-3">
                    <select
                      value={u.role}
                      onChange={(e) => void handleChangeRole(u, e.target.value as Role)}
                      className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs font-medium"
                    >
                      <option value="USER">USER</option>
                      <option value="ADMIN">ADMIN</option>
                    </select>
                  </td>
                  <td className="px-4 py-3">
                    ${u.budgetUsedUsd.toFixed(3)} /{' '}
                    <button
                      type="button"
                      onClick={() => void handleBudgetUpdate(u)}
                      className="font-semibold text-blue-600 underline decoration-dotted"
                      title="Nhấn để chỉnh hạn mức (để trống = không giới hạn)"
                    >
                      {u.budgetLimitUsd === null ? '∞' : `$${u.budgetLimitUsd.toFixed(2)}`}
                    </button>
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 font-medium ${
                        u.isActive ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'
                      }`}
                    >
                      {u.isActive ? 'Hoạt động' : 'Đã khóa'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      {u.budgetUsedUsd > 0 && (
                        <button
                          type="button"
                          onClick={() => void handleResetBudget(u)}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-600 hover:bg-slate-100"
                          title="Đặt lại budget_used_usd về 0"
                        >
                          <RotateCcw className="h-3 w-3" />
                          Reset
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={() => void handleToggleActive(u)}
                        className="rounded-lg border border-slate-200 px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-100"
                      >
                        {u.isActive ? 'Khóa' : 'Mở khóa'}
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
