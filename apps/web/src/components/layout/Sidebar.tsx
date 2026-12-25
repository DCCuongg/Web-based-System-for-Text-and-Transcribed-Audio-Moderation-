import { useEffect, useRef, useState } from 'react';
import {
  BookOpen,
  Filter,
  LogOut,
  PanelLeft,
  Plus,
  RefreshCw,
  Search,
  Settings,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react';
import { useAuthStore } from '@/store/useAuthStore';
import { useWorkspaceStore } from '@/store/useWorkspaceStore';

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'MG';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function Sidebar() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const refreshMe = useAuthStore((s) => s.refreshMe);

  const activeView = useWorkspaceStore((s) => s.activeView);
  const reports = useWorkspaceStore((s) => s.reports);
  const activeReportId = useWorkspaceStore((s) => s.activeReportId);
  const policies = useWorkspaceStore((s) => s.policies);
  const searchQuery = useWorkspaceStore((s) => s.searchQuery);
  const onlyViolations = useWorkspaceStore((s) => s.onlyViolations);

  const setActiveView = useWorkspaceStore((s) => s.setActiveView);
  const setSearchQuery = useWorkspaceStore((s) => s.setSearchQuery);
  const toggleOnlyViolations = useWorkspaceStore((s) => s.toggleOnlyViolations);
  const selectReport = useWorkspaceStore((s) => s.selectReport);
  const createEmptyReport = useWorkspaceStore((s) => s.createEmptyReport);
  const refreshReports = useWorkspaceStore((s) => s.refreshReports);
  const resetWorkspace = useWorkspaceStore((s) => s.reset);

  const [collapsed, setCollapsed] = useState(false);
  const [showSearch, setShowSearch] = useState(false);
  const [showAccountMenu, setShowAccountMenu] = useState(false);
  const accountMenuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const onClickOutside = (e: MouseEvent) => {
      if (accountMenuRef.current && !accountMenuRef.current.contains(e.target as Node)) {
        setShowAccountMenu(false);
      }
    };
    document.addEventListener('mousedown', onClickOutside);
    return () => document.removeEventListener('mousedown', onClickOutside);
  }, []);

  if (!user) return null;

  const isAdmin = user.role === 'ADMIN';
  const filteredReports = reports.filter((r) => {
    const matchesText =
      !searchQuery.trim() || r.title.toLowerCase().includes(searchQuery.trim().toLowerCase());
    const matchesViolation = !onlyViolations || r.violationCount > 0;
    return matchesText && matchesViolation;
  });

  const handleLogout = async () => {
    setShowAccountMenu(false);
    await logout();
    resetWorkspace();
  };

  if (collapsed) {
    return (
      <aside className="flex h-full w-16 shrink-0 flex-col items-center justify-between border-r border-slate-200/80 bg-[#EDF2F9] py-4">
        <div className="flex flex-col items-center gap-3">
          <button
            type="button"
            onClick={() => setCollapsed(false)}
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-blue-600 text-white shadow-sm"
            title="Mở thanh bên"
          >
            <ShieldCheck className="h-5 w-5" />
          </button>
          <button
            type="button"
            onClick={() => setActiveView('new')}
            className={`rounded-xl p-2.5 transition ${activeView === 'new' ? 'bg-blue-100 text-blue-700' : 'text-slate-600 hover:bg-slate-200/70'}`}
            title="Kiểm duyệt mới"
          >
            <Sparkles className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setActiveView('policies')}
            className={`rounded-xl p-2.5 transition ${activeView === 'policies' ? 'bg-blue-100 text-blue-700' : 'text-slate-600 hover:bg-slate-200/70'}`}
            title="Thư viện luật"
          >
            <BookOpen className="h-4 w-4" />
          </button>
          {isAdmin && (
            <button
              type="button"
              onClick={() => setActiveView('admin-users')}
              className={`rounded-xl p-2.5 transition ${activeView === 'admin-users' ? 'bg-blue-100 text-blue-700' : 'text-slate-600 hover:bg-slate-200/70'}`}
              title="Quản trị người dùng"
            >
              <Users className="h-4 w-4" />
            </button>
          )}
        </div>
        <button
          type="button"
          onClick={handleLogout}
          className="rounded-xl p-2.5 text-slate-500 hover:bg-slate-200/70 hover:text-slate-900"
          title="Đăng xuất"
        >
          <LogOut className="h-4 w-4" />
        </button>
      </aside>
    );
  }

  return (
    <aside className="flex h-full w-64 shrink-0 flex-col border-r border-slate-200/80 bg-[#EDF2F9]">
      {/* Header */}
      <div className="flex shrink-0 items-center justify-between px-4 pt-4 pb-3">
        <button
          type="button"
          onClick={() => setActiveView('new')}
          className="flex items-center gap-2.5 text-left"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-blue-600 text-white shadow-sm">
            <ShieldCheck className="h-4 w-4" />
          </span>
          <span className="text-[15px] font-semibold text-slate-900">ModGuard</span>
        </button>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setShowSearch((v) => !v)}
            className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-200/70 hover:text-slate-800"
            title="Tìm kiếm báo cáo"
          >
            <Search className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            className="rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-200/70 hover:text-slate-800"
            title="Thu gọn thanh bên"
          >
            <PanelLeft className="h-4 w-4" />
          </button>
        </div>
      </div>

      {showSearch && (
        <div className="shrink-0 px-3 pb-2">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') void refreshReports();
            }}
            placeholder="Tìm sổ báo cáo..."
            className="w-full rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs outline-none focus:border-blue-500"
          />
        </div>
      )}

      {/* Primary Navigation */}
      <nav className="shrink-0 space-y-0.5 px-2.5">
        <button
          type="button"
          onClick={() => setActiveView('new')}
          className={`flex w-full items-center gap-2.5 rounded-full px-3.5 py-2 text-sm font-medium transition ${
            activeView === 'new'
              ? 'bg-[#DDE7F6] text-slate-900'
              : 'text-slate-700 hover:bg-slate-200/60'
          }`}
        >
          <Sparkles className="h-4 w-4 text-blue-600" />
          <span>Kiểm duyệt mới</span>
        </button>

        <button
          type="button"
          onClick={() => setActiveView('policies')}
          className={`flex w-full items-center gap-2.5 rounded-full px-3.5 py-2 text-sm font-medium transition ${
            activeView === 'policies'
              ? 'bg-[#DDE7F6] text-slate-900'
              : 'text-slate-700 hover:bg-slate-200/60'
          }`}
        >
          <BookOpen className="h-4 w-4 text-slate-500" />
          <span className="truncate">
            {policies.length > 0 ? `Thư viện luật (${policies.length} điều khoản)` : 'Thư viện luật'}
          </span>
        </button>

        {/* CHỈ hiển thị cho role ADMIN */}
        {isAdmin && (
          <button
            type="button"
            onClick={() => setActiveView('admin-users')}
            className={`flex w-full items-center gap-2.5 rounded-full px-3.5 py-2 text-sm font-medium transition ${
              activeView === 'admin-users'
                ? 'bg-[#DDE7F6] text-slate-900'
                : 'text-slate-700 hover:bg-slate-200/60'
            }`}
          >
            <Users className="h-4 w-4 text-slate-500" />
            <span>Quản trị người dùng</span>
          </button>
        )}
      </nav>

      {/* Reports List */}
      <div className="mt-5 flex min-h-0 flex-1 flex-col overflow-hidden px-3">
        <div className="shrink-0 px-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
          Sổ báo cáo
        </div>
        <button
          type="button"
          onClick={() => void createEmptyReport()}
          className="mt-1.5 flex w-full shrink-0 items-center gap-2 rounded-xl px-2 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-200/60"
        >
          <Plus className="h-4 w-4 text-slate-500" />
          <span>Báo cáo trống mới</span>
        </button>

        <div className="mt-4 flex shrink-0 items-center justify-between px-2">
          <span className="text-[11px] font-semibold text-slate-500">
            {onlyViolations ? 'Có vi phạm' : 'Tất cả'}
          </span>
          <button
            type="button"
            onClick={toggleOnlyViolations}
            className={`rounded-md p-1 transition ${
              onlyViolations ? 'bg-red-100 text-red-600' : 'text-slate-400 hover:bg-slate-200/60 hover:text-slate-700'
            }`}
            title="Lọc báo cáo có vi phạm"
          >
            <Filter className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="mt-1.5 min-h-0 flex-1 space-y-0.5 overflow-y-auto pr-1">
          {filteredReports.length === 0 ? (
            <p className="px-2 py-3 text-xs text-slate-400">Chưa có báo cáo phù hợp.</p>
          ) : (
            filteredReports.map((report) => {
              const selected = activeView === 'report' && activeReportId === report.id;
              return (
                <button
                  key={report.id}
                  type="button"
                  onClick={() => void selectReport(report.id)}
                  className={`flex w-full items-center justify-between gap-2 rounded-xl px-2.5 py-2 text-left text-sm transition ${
                    selected
                      ? 'bg-[#DDE7F6] font-medium text-slate-900'
                      : 'text-slate-700 hover:bg-slate-200/60'
                  }`}
                >
                  <span className="truncate">{report.title}</span>
                  {report.violationCount > 0 && (
                    <span className="flex h-5 min-w-5 shrink-0 items-center justify-center rounded-full bg-red-100 px-1.5 text-[11px] font-semibold text-red-600">
                      {report.violationCount}
                    </span>
                  )}
                </button>
              );
            })
          )}
        </div>
      </div>

      {/* Bottom Profile Card — không chứa cấu hình BE/Mock */}
      <div className="relative shrink-0 border-t border-slate-200/80 p-3" ref={accountMenuRef}>
        {showAccountMenu && (
          <div className="absolute right-3 bottom-16 left-3 z-20 rounded-2xl bg-white p-1.5 shadow-popover">
            <button
              type="button"
              onClick={() => {
                setShowAccountMenu(false);
                void refreshMe();
              }}
              className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Làm mới hạn mức
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50"
            >
              <LogOut className="h-3.5 w-3.5" />
              Đăng xuất
            </button>
          </div>
        )}

        <div className="flex items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-2.5">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-sky-200 text-xs font-bold text-sky-900">
              {getInitials(user.fullName)}
            </div>
            <div className="min-w-0">
              <div className="truncate text-sm font-semibold text-slate-900">{user.fullName}</div>
              <div className="truncate text-[11px] text-slate-500">
                {user.role} • ${user.budgetUsedUsd.toFixed(3)} /{' '}
                {user.budgetLimitUsd === null ? '∞' : `$${user.budgetLimitUsd.toFixed(2)}`}
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setShowAccountMenu((v) => !v)}
            className="shrink-0 rounded-lg p-1.5 text-slate-500 transition hover:bg-slate-200/70 hover:text-slate-800"
            title="Tài khoản"
          >
            <Settings className="h-4 w-4" />
          </button>
        </div>
      </div>
    </aside>
  );
}
