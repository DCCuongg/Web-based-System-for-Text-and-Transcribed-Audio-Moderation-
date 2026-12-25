import { BookOpen } from 'lucide-react';
import { useWorkspaceStore } from '@/store/useWorkspaceStore';

const SEVERITY_STYLE = {
  low: 'bg-slate-100 text-slate-600',
  medium: 'bg-amber-50 text-amber-700',
  high: 'bg-orange-50 text-orange-700',
  critical: 'bg-red-50 text-red-700',
} as const;

export function PoliciesView() {
  const policies = useWorkspaceStore((s) => s.policies);
  const policyVersion = useWorkspaceStore((s) => s.policyVersion);

  return (
    <div className="mx-auto max-w-4xl px-6 py-8">
      <div className="mb-6 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-blue-600">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-xl font-semibold text-slate-900">Thư viện luật kiểm duyệt</h2>
            <p className="text-xs text-slate-500">
              {policies.length} điều khoản đối chiếu • Phiên bản {policyVersion}
            </p>
          </div>
        </div>
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        {policies.map((clause) => (
          <div key={clause.id} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
            <div className="flex items-center justify-between gap-2">
              <span className="rounded-lg bg-slate-900 px-2 py-0.5 text-[11px] font-semibold text-white">
                {clause.code}
              </span>
              <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium uppercase ${SEVERITY_STYLE[clause.severity]}`}>
                {clause.severity}
              </span>
            </div>
            <h3 className="mt-3 text-sm font-semibold text-slate-900">{clause.title}</h3>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{clause.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
