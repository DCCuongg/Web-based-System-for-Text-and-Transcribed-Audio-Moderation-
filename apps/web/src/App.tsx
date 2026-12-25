import { lazy, Suspense, useEffect } from 'react';
import { Loader2, X } from 'lucide-react';
import { useAuthStore } from '@/store/useAuthStore';
import { useWorkspaceStore } from '@/store/useWorkspaceStore';
import { LoginView } from '@/components/auth/LoginView';
import { RequireRole } from '@/components/auth/RequireRole';
import { Sidebar } from '@/components/layout/Sidebar';
import { ComposerView } from '@/components/workspace/ComposerView';
import { ReportDetailView } from '@/components/workspace/ReportDetailView';
import { PoliciesView } from '@/components/workspace/PoliciesView';

// Tách chunk riêng: USER thường sẽ KHÔNG tải file JS này
const AdminUsersPage = lazy(() => import('@/features/admin/AdminUsersPage'));

export default function App() {
  const user = useAuthStore((s) => s.user);
  const isHydrated = useAuthStore((s) => s.isHydrated);
  const hydrate = useAuthStore((s) => s.hydrate);

  const activeView = useWorkspaceStore((s) => s.activeView);
  const loadInitialData = useWorkspaceStore((s) => s.loadInitialData);
  const notice = useWorkspaceStore((s) => s.notice);
  const clearNotice = useWorkspaceStore((s) => s.clearNotice);

  useEffect(() => {
    void hydrate();
  }, [hydrate]);

  useEffect(() => {
    if (user) {
      void loadInitialData();
    }
  }, [user, loadInitialData]);

  if (!isHydrated) {
    return (
      <div className="flex h-screen items-center justify-center bg-[#F4F7FC] text-sm text-slate-500">
        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
        Đang khởi tạo ModGuard...
      </div>
    );
  }

  if (!user) {
    return <LoginView />;
  }

  return (
    <div className="flex h-screen w-full overflow-hidden bg-white">
      <Sidebar />

      <main className="relative flex min-w-0 flex-1 flex-col overflow-hidden bg-white">
        {notice && (
          <div
            className={`mx-6 mt-4 flex items-center justify-between rounded-xl px-4 py-2 text-xs font-medium ${
              notice.type === 'error'
                ? 'border border-red-200 bg-red-50 text-red-700'
                : 'border border-emerald-200 bg-emerald-50 text-emerald-700'
            }`}
          >
            <span>{notice.text}</span>
            <button type="button" onClick={clearNotice} className="rounded p-0.5 hover:bg-black/5">
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        <div className="min-h-0 flex-1 overflow-y-auto">
          {activeView === 'new' && <ComposerView />}
          {activeView === 'report' && <ReportDetailView />}
          {activeView === 'policies' && <PoliciesView />}
          {activeView === 'admin-users' && (
            <RequireRole role="ADMIN" fallback={<ComposerView />}>
              <Suspense
                fallback={
                  <div className="flex h-full items-center justify-center text-sm text-slate-500">
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Đang tải module quản trị...
                  </div>
                }
              >
                <AdminUsersPage />
              </Suspense>
            </RequireRole>
          )}
        </div>
      </main>
    </div>
  );
}
