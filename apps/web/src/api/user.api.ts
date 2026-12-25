import { BACKEND_CONFIG, compatAdapter, ENDPOINTS } from '@/config/backend.config';
import type {
  AuthUser,
  CellRunAccepted,
  CellRunRequest,
  ContentContext,
  FullContentResponse,
  ModerationCell,
  ModerationStrategy,
  PolicyClause,
  ReportDetail,
  ReportSummary,
} from '@/types/domain';
import { httpRequest } from './http';
import { openReportEventStream, type ReportStreamHandlers } from './sse';

type AnyDict = Record<string, unknown>;

async function loadMock() {
  const mod = await import('./mock/user.mock');
  return mod.userMockApi;
}

export const userApi = {
  async checkHealth(): Promise<boolean> {
    if (BACKEND_CONFIG.useMock) return true;
    await httpRequest(ENDPOINTS.public.health, { isPublicHealth: true, skipAuth: true });
    return true;
  },

  async login(email: string, password: string): Promise<{ accessToken: string; user: AuthUser }> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).login(email, password);

    const res = await httpRequest<AnyDict>(ENDPOINTS.public.login, {
      method: 'POST',
      skipAuth: true,
      body: compatAdapter.buildLoginPayload(email, password),
    });

    const accessToken = compatAdapter.extractAccessToken(res);
    const embeddedUser = res.user && typeof res.user === 'object' ? (res.user as AnyDict) : null;
    if (embeddedUser) {
      return { accessToken, user: compatAdapter.normalizeUser(embeddedUser) };
    }

    localStorage.setItem(BACKEND_CONFIG.authTokenStorageKey, accessToken);
    try {
      const me = await userApi.getMe();
      return { accessToken, user: me };
    } catch (err) {
      localStorage.removeItem(BACKEND_CONFIG.authTokenStorageKey);
      throw err;
    }
  },

  async getMe(): Promise<AuthUser> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).getMe();
    const res = await httpRequest<AnyDict>(ENDPOINTS.user.me);
    return compatAdapter.normalizeUser(res);
  },

  async logout(): Promise<void> {
    // BE JWT stateless, không có POST /auth/logout
  },

  async getPolicies(): Promise<{ version: string; items: PolicyClause[] }> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).getPolicies();
    const res = await httpRequest<unknown>(ENDPOINTS.user.policies);
    return compatAdapter.normalizePoliciesResponse(res);
  },

  async listReports(): Promise<ReportSummary[]> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).listReports();
    const res = await httpRequest<unknown>(ENDPOINTS.user.reports);
    const list = Array.isArray(res) ? res : [];
    return list.map((item) => compatAdapter.normalizeReport((item ?? {}) as AnyDict));
  },

  async createReport(title?: string, defaultStrategy?: ModerationStrategy): Promise<ReportDetail> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).createReport(title);
    const res = await httpRequest<AnyDict>(ENDPOINTS.user.reports, {
      method: 'POST',
      body: {
        title: title?.trim() || 'Báo cáo trống mới',
        ...(defaultStrategy ? { default_strategy: defaultStrategy } : {}),
      },
    });
    return { ...compatAdapter.normalizeReport(res), cells: [] };
  },

  async getReportDetail(reportId: string): Promise<ReportDetail> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).getReportDetail(reportId);
    const res = await httpRequest<AnyDict>(ENDPOINTS.user.reportDetail(reportId));
    const base = compatAdapter.normalizeReport(res);
    const rawCells = Array.isArray(res.cells) ? res.cells : [];
    return {
      ...base,
      cells: rawCells.map((c) => compatAdapter.normalizeCell((c ?? {}) as AnyDict)),
    };
  },

  async deleteReport(reportId: string): Promise<void> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).deleteReport(reportId);
    await httpRequest(ENDPOINTS.user.reportDetail(reportId), { method: 'DELETE' });
  },

  async createTextCell(
    reportId: string,
    input: {
      contentText: string;
      contextType: ContentContext;
      strategyName?: ModerationStrategy;
      orderIndex?: number;
    },
  ): Promise<ModerationCell> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).createTextCell(reportId, input);
    const res = await httpRequest<AnyDict>(ENDPOINTS.user.reportCells(reportId), {
      method: 'POST',
      body: compatAdapter.buildCreateCellPayload(input),
    });
    return compatAdapter.normalizeCell(res);
  },

  async uploadAudioCell(
    reportId: string,
    file: File,
    meta: {
      contextType: ContentContext;
      strategyName?: ModerationStrategy;
      orderIndex?: number;
    },
  ): Promise<ModerationCell> {
    if (BACKEND_CONFIG.useMock) return (await loadMock()).uploadAudioCell(reportId, file, meta);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('context_type', meta.contextType);
    if (meta.strategyName) formData.append('strategy_name', meta.strategyName);
    if (meta.orderIndex !== undefined) formData.append('order_index', String(meta.orderIndex));

    const res = await httpRequest<AnyDict>(ENDPOINTS.user.uploadAudio(reportId), {
      method: 'POST',
      body: formData,
    });
    return compatAdapter.normalizeCell(res);
  },

  async getCellFullContent(cellId: string): Promise<FullContentResponse> {
    return httpRequest<FullContentResponse>(ENDPOINTS.user.cellFullContent(cellId));
  },

  async runCellModeration(cellId: string, body?: CellRunRequest): Promise<CellRunAccepted> {
    return httpRequest<CellRunAccepted>(ENDPOINTS.user.cellRun(cellId), {
      method: 'POST',
      ...(body ? { body } : {}),
    });
  },

  async runReportModeration(reportId: string, body?: CellRunRequest): Promise<void> {
    await httpRequest(ENDPOINTS.user.reportRun(reportId), {
      method: 'POST',
      ...(body ? { body } : {}),
    });
  },

  async deleteCell(cellId: string): Promise<void> {
    await httpRequest(ENDPOINTS.user.cellDetail(cellId), { method: 'DELETE' });
  },

  async exportReport(reportId: string, format: 'csv' | 'json' | 'pdf'): Promise<Blob> {
    return httpRequest<Blob>(ENDPOINTS.user.reportExport(reportId, format), {
      responseType: 'blob',
    });
  },

  subscribeReportEvents(reportId: string, handlers: ReportStreamHandlers): () => void {
    return openReportEventStream(ENDPOINTS.user.reportStream(reportId), handlers);
  },
};
