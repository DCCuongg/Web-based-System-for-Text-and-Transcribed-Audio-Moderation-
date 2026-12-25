import { useEffect, useState, type ChangeEvent } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Loader2,
  Play,
  Send,
  ShieldAlert,
  Trash2,
  Upload,
} from 'lucide-react';
import { userApi } from '@/api/user.api';
import { useAuthStore } from '@/store/useAuthStore';
import { useWorkspaceStore } from '@/store/useWorkspaceStore';
import { CONTENT_CONTEXT_OPTIONS, type ModerationCell } from '@/types/domain';

function VerdictBadge({ cell }: { cell: ModerationCell }) {
  if (cell.status === 'RUNNING') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-2.5 py-0.5 text-[11px] font-medium text-blue-700">
        <Loader2 className="h-3 w-3 animate-spin" />
        Đang chạy
      </span>
    );
  }
  if (cell.status === 'ERROR') {
    return (
      <span className="rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-medium text-rose-700">
        Lỗi xử lý
      </span>
    );
  }
  if (cell.status === 'DONE' && cell.maxSeverity === 'CRIMINAL') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-red-100 px-2.5 py-0.5 text-[11px] font-semibold text-red-700">
        <ShieldAlert className="h-3 w-3" />
        Hình sự
      </span>
    );
  }
  if (cell.status === 'DONE' && cell.maxSeverity === 'ADMINISTRATIVE') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-[11px] font-semibold text-amber-700">
        <AlertTriangle className="h-3 w-3" />
        Hành chính
      </span>
    );
  }
  if (cell.status === 'DONE' && cell.maxSeverity === 'SAFE') {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700">
        <CheckCircle2 className="h-3 w-3" />
        An toàn
      </span>
    );
  }
  return (
    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
      Chờ chạy
    </span>
  );
}

export function ReportDetailView() {
  const activeReportId = useWorkspaceStore((s) => s.activeReportId);
  const reports = useWorkspaceStore((s) => s.reports);
  const cells = useWorkspaceStore((s) => s.activeCells);
  const fullContentByCellId = useWorkspaceStore((s) => s.fullContentByCellId);
  const isBusy = useWorkspaceStore((s) => s.isBusy);

  const submitText = useWorkspaceStore((s) => s.submitText);
  const submitAudio = useWorkspaceStore((s) => s.submitAudio);
  const runCell = useWorkspaceStore((s) => s.runCell);
  const runAllInReport = useWorkspaceStore((s) => s.runAllInReport);
  const deleteCell = useWorkspaceStore((s) => s.deleteCell);
  const deleteReport = useWorkspaceStore((s) => s.deleteReport);
  const loadCellFullContent = useWorkspaceStore((s) => s.loadCellFullContent);
  const exportReport = useWorkspaceStore((s) => s.exportReport);

  const applyStreamInit = useWorkspaceStore((s) => s.applyStreamInit);
  const applyCellStatus = useWorkspaceStore((s) => s.applyCellStatus);
  const applyCellTranscribed = useWorkspaceStore((s) => s.applyCellTranscribed);
  const applyCellCompleted = useWorkspaceStore((s) => s.applyCellCompleted);
  const applyCellError = useWorkspaceStore((s) => s.applyCellError);
  const refreshReports = useWorkspaceStore((s) => s.refreshReports);
  const refreshMe = useAuthStore((s) => s.refreshMe);

  const [quickText, setQuickText] = useState('');
  const report = reports.find((r) => r.id === activeReportId);

  useEffect(() => {
    if (!activeReportId) return;
    return userApi.subscribeReportEvents(activeReportId, {
      onInit: (initCells) => applyStreamInit(initCells),
      onCellStatus: ({ cellId, strategyName }) => applyCellStatus(cellId, strategyName),
      onCellTranscribed: ({ cellId, transcriptPreview }) => applyCellTranscribed(cellId, transcriptPreview),
      onCellCompleted: (payload) => {
        applyCellCompleted(payload);
        void refreshReports();
        void refreshMe();
      },
      onCellError: ({ cellId, errorMessage }) => {
        applyCellError(cellId, errorMessage);
        void refreshReports();
      },
    });
  }, [
    activeReportId,
    applyStreamInit,
    applyCellStatus,
    applyCellTranscribed,
    applyCellCompleted,
    applyCellError,
    refreshReports,
    refreshMe,
  ]);

  if (!activeReportId) {
    return (
      <div className="flex h-full items-center justify-center text-sm text-slate-500">
        Chọn một báo cáo ở thanh bên trái hoặc tạo báo cáo mới.
      </div>
    );
  }

  const violationCount = cells.filter(
    (c) => c.maxSeverity === 'ADMINISTRATIVE' || c.maxSeverity === 'CRIMINAL',
  ).length;

  const handleQuickAdd = async () => {
    if (!quickText.trim()) return;
    const ok = await submitText(quickText, activeReportId);
    if (ok) setQuickText('');
  };

  const handleAudioPick = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    await submitAudio(file, activeReportId);
  };

  return (
    <div className="mx-auto flex h-full max-w-4xl flex-col px-6 py-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 pb-4">
        <div className="min-w-0">
          <h2 className="truncate text-xl font-semibold text-slate-900">
            {report?.title ?? 'Chi tiết báo cáo'}
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            {cells.length} mục • {violationCount} vi phạm
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={isBusy || cells.length === 0}
            onClick={() => void runAllInReport(activeReportId)}
            className="inline-flex items-center gap-1.5 rounded-full bg-blue-600 px-3.5 py-1.5 text-xs font-medium text-white transition hover:bg-blue-700 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5" />
            Chạy tất cả
          </button>
          <button
            type="button"
            onClick={() => void exportReport(activeReportId, 'json')}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            JSON
          </button>
          <button
            type="button"
            onClick={() => void exportReport(activeReportId, 'csv')}
            className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <Download className="h-3.5 w-3.5" />
            CSV
          </button>
          <button
            type="button"
            onClick={() => void deleteReport(activeReportId)}
            className="rounded-full p-2 text-slate-400 transition hover:bg-red-50 hover:text-red-600"
            title="Xóa báo cáo"
          >
            <Trash2 className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-2 rounded-2xl border border-slate-200 bg-white p-2 shadow-sm">
        <input
          type="text"
          value={quickText}
          onChange={(e) => setQuickText(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') void handleQuickAdd();
          }}
          placeholder="Thêm nhanh nội dung vào báo cáo này..."
          className="flex-1 px-2.5 text-sm outline-none"
        />
        <label className="cursor-pointer rounded-xl p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-800" title="Tải tệp âm thanh (STT)">
          <Upload className="h-4 w-4" />
          <input
            type="file"
            accept=".mp3,.wav,.m4a,.ogg,.flac,.webm,audio/*"
            className="hidden"
            onChange={(e) => void handleAudioPick(e)}
          />
        </label>
        <button
          type="button"
          disabled={!quickText.trim() || isBusy}
          onClick={() => void handleQuickAdd()}
          className="inline-flex items-center gap-1 rounded-xl bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-40"
        >
          <Send className="h-3.5 w-3.5" />
          Thêm
        </button>
      </div>

      <div className="mt-4 min-h-0 flex-1 space-y-3 overflow-y-auto pr-1">
        {cells.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-slate-200 bg-slate-50/50 py-14 text-center text-sm text-slate-500">
            Báo cáo đang trống. Thêm văn bản hoặc âm thanh ở ô phía trên để bắt đầu kiểm duyệt.
          </div>
        ) : (
          cells.map((cell) => {
            const contextLabel =
              CONTENT_CONTEXT_OPTIONS.find((o) => o.value === cell.contextType)?.label ?? cell.contextType;
            const fullText = fullContentByCellId[cell.id];
            const displayedText = fullText ?? cell.contentText ?? cell.transcriptPreview ?? null;

            return (
              <div key={cell.id} className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <VerdictBadge cell={cell} />
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] text-slate-600">
                      {contextLabel}
                    </span>
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] text-slate-600">
                      {cell.inputType === 'AUDIO' ? 'Âm thanh (STT)' : 'Văn bản'}
                    </span>
                    {cell.resultPayload?.cacheHit && (
                      <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-medium text-indigo-700">
                        SHA-256 Cache
                      </span>
                    )}
                    {cell.costUsd > 0 && (
                      <span className="text-[11px] text-slate-400">${cell.costUsd.toFixed(5)}</span>
                    )}
                  </div>

                  <div className="flex items-center gap-1">
                    {cell.storageUri && !fullText && (
                      <button
                        type="button"
                        onClick={() => void loadCellFullContent(cell.id)}
                        className="rounded-lg px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-100"
                      >
                        {cell.inputType === 'AUDIO' ? 'Xem bản chép lời' : 'Xem toàn văn'}
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={cell.status === 'RUNNING'}
                      onClick={() => void runCell(cell.id, { force_rerun: cell.status === 'DONE' })}
                      className="rounded-lg px-2.5 py-1 text-xs font-medium text-blue-600 hover:bg-blue-50 disabled:opacity-40"
                    >
                      {cell.status === 'DONE' ? 'Chạy lại' : 'Chạy'}
                    </button>
                    <button
                      type="button"
                      onClick={() => void deleteCell(cell.id)}
                      className="rounded-lg p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600"
                      title="Xóa mục"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>

                {displayedText ? (
                  <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-slate-900">
                    {displayedText}
                  </p>
                ) : cell.inputType === 'AUDIO' && cell.status === 'IDLE' ? (
                  <p className="mt-3 text-xs italic text-slate-500">
                    Đã tải tệp âm thanh — bấm “Chạy” để trích lời thoại STT & kiểm duyệt.
                  </p>
                ) : null}

                {cell.errorMessage && (
                  <div className="mt-2 rounded-xl bg-rose-50 p-2.5 text-xs text-rose-700">
                    {cell.errorMessage}
                  </div>
                )}

                {cell.resultPayload && (
                  <div className="mt-3 space-y-2 border-t border-slate-100 pt-2.5">
                    {cell.resultPayload.analysisSummary && (
                      <p className="text-xs leading-relaxed text-slate-700">
                        {cell.resultPayload.analysisSummary}
                      </p>
                    )}
                    {cell.resultPayload.violations.length > 0 && (
                      <div className="space-y-1.5">
                        {cell.resultPayload.violations.map((v, i) => (
                          <div key={`${v.category}-${i}`} className="rounded-xl bg-red-50/60 p-2.5 text-xs">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="rounded bg-red-100 px-1.5 py-0.5 font-semibold text-red-700">
                                {v.category}
                              </span>
                              {v.legalReference && (
                                <span className="font-medium text-slate-700">{v.legalReference}</span>
                              )}
                              <span className="text-slate-400">
                                {(v.confidence * 100).toFixed(0)}%
                              </span>
                            </div>
                            {v.flaggedSnippets.length > 0 && (
                              <p className="mt-1 text-slate-600">
                                Đoạn trích: {v.flaggedSnippets.map((s) => `“${s}”`).join(', ')}
                              </p>
                            )}
                            {v.reasoning && <p className="mt-1 text-slate-600">{v.reasoning}</p>}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
