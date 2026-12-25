import { create } from 'zustand';
import { BACKEND_CONFIG } from '@/config/backend.config';
import { userApi } from '@/api/user.api';
import type {
  ActiveView,
  CellRunRequest,
  ContentContext,
  ModerationCell,
  ModerationResultPayload,
  ModerationStrategy,
  PolicyClause,
  ReportSummary,
  SeverityLevel,
} from '@/types/domain';

interface ComposerOptions {
  contextType: ContentContext;
  redactPii: boolean;
  autoRun: boolean;
  strategyName: ModerationStrategy;
  inputMode: 'text' | 'audio';
}

function isViolationSeverity(sev: SeverityLevel | null): boolean {
  return sev === 'ADMINISTRATIVE' || sev === 'CRIMINAL';
}

function validateAudioFile(file: File): string | null {
  const lower = file.name.toLowerCase();
  const okExt = BACKEND_CONFIG.allowedAudioExtensions.some((ext) => lower.endsWith(ext));
  if (!okExt) {
    return `Định dạng không hỗ trợ. Chỉ chấp nhận: ${BACKEND_CONFIG.allowedAudioExtensions.join(', ')}.`;
  }
  if (file.size <= 0 || file.size > BACKEND_CONFIG.maxAudioBytes) {
    return 'Tệp âm thanh phải lớn hơn 0 byte và tối đa 50MB.';
  }
  return null;
}

interface WorkspaceState {
  activeView: ActiveView;
  reports: ReportSummary[];
  activeReportId: string | null;
  activeCells: ModerationCell[];
  fullContentByCellId: Record<string, string>;
  policies: PolicyClause[];
  policyVersion: string;
  searchQuery: string;
  onlyViolations: boolean;
  isBusy: boolean;
  notice: { type: 'error' | 'success'; text: string } | null;
  composer: ComposerOptions;

  setActiveView: (view: ActiveView) => void;
  setSearchQuery: (q: string) => void;
  toggleOnlyViolations: () => void;
  clearNotice: () => void;
  updateComposer: (patch: Partial<ComposerOptions>) => void;

  loadInitialData: () => Promise<void>;
  refreshReports: () => Promise<void>;
  selectReport: (reportId: string) => Promise<void>;
  createEmptyReport: () => Promise<void>;
  deleteReport: (reportId: string) => Promise<void>;

  submitText: (content: string, targetReportId?: string) => Promise<boolean>;
  submitAudio: (file: File, targetReportId?: string) => Promise<boolean>;
  runCell: (cellId: string, options?: CellRunRequest) => Promise<void>;
  runAllInReport: (reportId: string, options?: CellRunRequest) => Promise<void>;
  deleteCell: (cellId: string) => Promise<void>;
  loadCellFullContent: (cellId: string) => Promise<void>;
  exportReport: (reportId: string, format: 'csv' | 'json' | 'pdf') => Promise<void>;

  applyStreamInit: (cells: ModerationCell[]) => void;
  applyCellStatus: (cellId: string, strategyName?: ModerationStrategy) => void;
  applyCellTranscribed: (cellId: string, transcriptPreview: string) => void;
  applyCellCompleted: (payload: {
    cellId: string;
    maxSeverity: SeverityLevel;
    cacheHit: boolean;
    costUsd: number;
    resultPayload: ModerationResultPayload | null;
  }) => void;
  applyCellError: (cellId: string, errorMessage: string) => void;
  reset: () => void;
}

const DEFAULT_COMPOSER: ComposerOptions = {
  contextType: BACKEND_CONFIG.defaultContext,
  redactPii: true,
  autoRun: true,
  strategyName: BACKEND_CONFIG.defaultStrategy,
  inputMode: 'text',
};

export const useWorkspaceStore = create<WorkspaceState>((set, get) => ({
  activeView: 'new',
  reports: [],
  activeReportId: null,
  activeCells: [],
  fullContentByCellId: {},
  policies: [],
  policyVersion: BACKEND_CONFIG.defaultPolicyVersion,
  searchQuery: '',
  onlyViolations: false,
  isBusy: false,
  notice: null,
  composer: { ...DEFAULT_COMPOSER },

  setActiveView: (view) => set({ activeView: view, notice: null }),
  setSearchQuery: (q) => set({ searchQuery: q }),
  toggleOnlyViolations: () => set((s) => ({ onlyViolations: !s.onlyViolations })),
  clearNotice: () => set({ notice: null }),
  updateComposer: (patch) => set((s) => ({ composer: { ...s.composer, ...patch } })),

  loadInitialData: async () => {
    set({ isBusy: true });
    try {
      const [policiesRes, reports] = await Promise.all([
        userApi.getPolicies(),
        userApi.listReports(),
      ]);
      set({
        policies: policiesRes.items,
        policyVersion: policiesRes.version,
        reports,
        isBusy: false,
      });
    } catch (err) {
      set({
        isBusy: false,
        notice: { type: 'error', text: err instanceof Error ? err.message : 'Không tải được dữ liệu khởi đầu.' },
      });
    }
  },

  refreshReports: async () => {
    const reports = await userApi.listReports();
    set({ reports });
  },

  selectReport: async (reportId) => {
    set({ isBusy: true, activeReportId: reportId, activeView: 'report', notice: null });
    try {
      const detail = await userApi.getReportDetail(reportId);
      set({ activeCells: detail.cells, isBusy: false });
    } catch (err) {
      set({
        isBusy: false,
        notice: { type: 'error', text: err instanceof Error ? err.message : 'Không mở được báo cáo.' },
      });
    }
  },

  createEmptyReport: async () => {
    set({ isBusy: true, notice: null });
    try {
      const created = await userApi.createReport('Báo cáo trống mới', get().composer.strategyName);
      await get().refreshReports();
      set({ activeReportId: created.id, activeCells: created.cells, activeView: 'report', isBusy: false });
    } catch (err) {
      set({
        isBusy: false,
        notice: { type: 'error', text: err instanceof Error ? err.message : 'Không tạo được báo cáo.' },
      });
    }
  },

  deleteReport: async (reportId) => {
    try {
      await userApi.deleteReport(reportId);
      const nextReports = get().reports.filter((r) => r.id !== reportId);
      const isCurrent = get().activeReportId === reportId;
      set({
        reports: nextReports,
        ...(isCurrent ? { activeReportId: null, activeCells: [], activeView: 'new' as ActiveView } : {}),
        notice: { type: 'success', text: 'Đã xóa báo cáo.' },
      });
    } catch (err) {
      set({ notice: { type: 'error', text: err instanceof Error ? err.message : 'Xóa báo cáo thất bại.' } });
    }
  },

  submitText: async (content, targetReportId) => {
    const trimmed = content.trim();
    if (!trimmed) {
      set({ notice: { type: 'error', text: 'Nội dung văn bản không được rỗng.' } });
      return false;
    }

    set({ isBusy: true, notice: null });
    try {
      let reportId = targetReportId ?? null;
      const { contextType, redactPii, strategyName, autoRun } = get().composer;

      if (!reportId) {
        const title = trimmed.length > 42 ? `${trimmed.slice(0, 42)}...` : trimmed;
        const created = await userApi.createReport(title, strategyName);
        reportId = created.id;
      }

      const cell = await userApi.createTextCell(reportId, {
        contentText: trimmed,
        contextType,
        strategyName,
      });

      if (autoRun) {
        try {
          await userApi.runCellModeration(cell.id, { strategy_name: strategyName, mask_pii: redactPii });
        } catch (runErr) {
          set({
            notice: {
              type: 'error',
              text: runErr instanceof Error ? `Đã lưu mục nhưng chưa thể chạy tự động: ${runErr.message}` : 'Không chạy tự động được.',
            },
          });
        }
      }

      const [detail, reports] = await Promise.all([
        userApi.getReportDetail(reportId),
        userApi.listReports(),
      ]);

      set({
        reports,
        activeReportId: reportId,
        activeView: 'report',
        activeCells: detail.cells.length > 0 ? detail.cells : [cell],
        isBusy: false,
      });
      return true;
    } catch (err) {
      set({
        isBusy: false,
        notice: { type: 'error', text: err instanceof Error ? err.message : 'Gửi kiểm duyệt thất bại.' },
      });
      return false;
    }
  },

  submitAudio: async (file, targetReportId) => {
    const validationErr = validateAudioFile(file);
    if (validationErr) {
      set({ notice: { type: 'error', text: validationErr } });
      return false;
    }

    set({ isBusy: true, notice: null });
    try {
      let reportId = targetReportId ?? null;
      const { contextType, redactPii, strategyName, autoRun } = get().composer;

      if (!reportId) {
        const created = await userApi.createReport(`Âm thanh: ${file.name}`, strategyName);
        reportId = created.id;
      }

      const cell = await userApi.uploadAudioCell(reportId, file, {
        contextType,
        strategyName,
      });

      if (autoRun) {
        try {
          await userApi.runCellModeration(cell.id, { strategy_name: strategyName, mask_pii: redactPii });
        } catch (runErr) {
          set({
            notice: {
              type: 'error',
              text: runErr instanceof Error ? `Đã tải audio nhưng chưa thể chạy STT: ${runErr.message}` : 'Không chạy STT được.',
            },
          });
        }
      }

      const [detail, reports] = await Promise.all([
        userApi.getReportDetail(reportId),
        userApi.listReports(),
      ]);

      set({
        reports,
        activeReportId: reportId,
        activeView: 'report',
        activeCells: detail.cells.length > 0 ? detail.cells : [cell],
        isBusy: false,
      });
      return true;
    } catch (err) {
      set({
        isBusy: false,
        notice: { type: 'error', text: err instanceof Error ? err.message : 'Tải âm thanh thất bại.' },
      });
      return false;
    }
  },

  runCell: async (cellId, options) => {
    const { strategyName, redactPii } = get().composer;
    try {
      await userApi.runCellModeration(cellId, {
        strategy_name: options?.strategy_name ?? strategyName,
        mask_pii: options?.mask_pii ?? redactPii,
        force_rerun: options?.force_rerun ?? false,
        ...(options?.model_name ? { model_name: options.model_name } : {}),
      });
      set((s) => ({
        activeCells: s.activeCells.map((c) =>
          c.id === cellId ? { ...c, status: 'RUNNING', errorMessage: null } : c,
        ),
      }));
    } catch (err) {
      set({ notice: { type: 'error', text: err instanceof Error ? err.message : 'Không chạy được kiểm duyệt.' } });
    }
  },

  runAllInReport: async (reportId, options) => {
    const { strategyName, redactPii } = get().composer;
    set({ isBusy: true, notice: null });
    try {
      await userApi.runReportModeration(reportId, {
        strategy_name: options?.strategy_name ?? strategyName,
        mask_pii: options?.mask_pii ?? redactPii,
        force_rerun: options?.force_rerun ?? false,
      });
      const [detail, reports] = await Promise.all([
        userApi.getReportDetail(reportId),
        userApi.listReports(),
      ]);
      set({
        activeCells: detail.cells,
        reports,
        isBusy: false,
        notice: { type: 'success', text: 'Đã kích hoạt kiểm duyệt toàn báo cáo.' },
      });
    } catch (err) {
      set({ isBusy: false, notice: { type: 'error', text: err instanceof Error ? err.message : 'Không chạy được toàn bộ báo cáo.' } });
    }
  },

  deleteCell: async (cellId) => {
    try {
      await userApi.deleteCell(cellId);
      set((s) => {
        const nextFull = { ...s.fullContentByCellId };
        delete nextFull[cellId];
        return {
          activeCells: s.activeCells.filter((c) => c.id !== cellId),
          fullContentByCellId: nextFull,
        };
      });
      await get().refreshReports();
    } catch (err) {
      set({ notice: { type: 'error', text: err instanceof Error ? err.message : 'Không xóa được mục này.' } });
    }
  },

  loadCellFullContent: async (cellId) => {
    try {
      const data = await userApi.getCellFullContent(cellId);
      set((s) => ({
        fullContentByCellId: { ...s.fullContentByCellId, [cellId]: data.full_text },
      }));
    } catch (err) {
      set({ notice: { type: 'error', text: err instanceof Error ? err.message : 'Không tải được toàn văn nội dung.' } });
    }
  },

  exportReport: async (reportId, format) => {
    try {
      const blob = await userApi.exportReport(reportId, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `report_${reportId}.${format}`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      set({ notice: { type: 'error', text: err instanceof Error ? err.message : 'Xuất báo cáo thất bại.' } });
    }
  },

  applyStreamInit: (cells) => {
    set((s) => {
      const violationCount = cells.filter((c) => isViolationSeverity(c.maxSeverity)).length;
      const reports = s.reports.map((r) =>
        r.id === s.activeReportId ? { ...r, cellCount: cells.length, violationCount } : r,
      );
      return { activeCells: cells, reports };
    });
  },

  applyCellStatus: (cellId, strategyName) => {
    set((s) => ({
      activeCells: s.activeCells.map((c) =>
        c.id === cellId
          ? { ...c, status: 'RUNNING', errorMessage: null, ...(strategyName ? { strategyName } : {}) }
          : c,
      ),
    }));
  },

  applyCellTranscribed: (cellId, transcriptPreview) => {
    set((s) => ({
      activeCells: s.activeCells.map((c) =>
        c.id === cellId ? { ...c, transcriptPreview } : c,
      ),
    }));
  },

  applyCellCompleted: ({ cellId, maxSeverity, cacheHit, costUsd, resultPayload }) => {
    set((s) => {
      const activeCells = s.activeCells.map((c) =>
        c.id === cellId
          ? {
              ...c,
              status: 'DONE' as const,
              maxSeverity,
              costUsd,
              errorMessage: null,
              resultPayload: resultPayload
                ? { ...resultPayload, cacheHit }
                : c.resultPayload,
            }
          : c,
      );
      const violationCount = activeCells.filter((c) => isViolationSeverity(c.maxSeverity)).length;
      const reports = s.reports.map((r) =>
        r.id === s.activeReportId ? { ...r, cellCount: activeCells.length, violationCount } : r,
      );
      return { activeCells, reports };
    });
  },

  applyCellError: (cellId, errorMessage) => {
    set((s) => ({
      activeCells: s.activeCells.map((c) =>
        c.id === cellId ? { ...c, status: 'ERROR', errorMessage } : c,
      ),
    }));
  },

  reset: () =>
    set({
      activeView: 'new',
      reports: [],
      activeReportId: null,
      activeCells: [],
      fullContentByCellId: {},
      policies: [],
      searchQuery: '',
      onlyViolations: false,
      isBusy: false,
      notice: null,
      composer: { ...DEFAULT_COMPOSER },
    }),
}));
