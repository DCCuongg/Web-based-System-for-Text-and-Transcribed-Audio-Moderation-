import type {
  AuthUser,
  CellStatus,
  ContentContext,
  InputType,
  ModerationCell,
  ModerationResultPayload,
  ModerationStrategy,
  ModerationViolation,
  PolicyClause,
  ReportSummary,
  Role,
  SeverityLevel,
  SuggestedAction,
} from '@/types/domain';
import type { AdminUserRecord } from '@/types/admin';

const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').trim();
const rawPrefix = (import.meta.env.VITE_API_PREFIX ?? '/api/v1').trim();

export const BACKEND_CONFIG = {
  baseUrl: rawBaseUrl.replace(/\/+$/, ''),
  apiPrefix: rawPrefix.startsWith('/') ? rawPrefix.replace(/\/+$/, '') : `/${rawPrefix.replace(/\/+$/, '')}`,
  healthPath: '/health',
  useMock: import.meta.env.VITE_USE_MOCK === 'true',
  sseUseQueryToken: import.meta.env.VITE_SSE_USE_QUERY_TOKEN !== 'false',
  requestTimeoutMs: 30_000,
  rateLimitPerMinute: 30,
  authTokenStorageKey: 'modguard.access_token',
  authUserStorageKey: 'modguard.auth_user',
  defaultContext: 'post' as ContentContext,
  defaultStrategy: 'cot' as ModerationStrategy,
  defaultPolicyVersion: '2026.1.0',
  maxAudioBytes: 50 * 1024 * 1024,
  allowedAudioExtensions: ['.mp3', '.wav', '.m4a', '.ogg', '.flac', '.webm'] as const,
} as const;

export const ENDPOINTS = {
  public: {
    health: BACKEND_CONFIG.healthPath,
    register: '/auth/register',
    login: '/auth/login',
  },
  user: {
    me: '/auth/me',
    policies: '/policies',
    reports: '/reports',
    reportDetail: (reportId: string) => `/reports/${encodeURIComponent(reportId)}`,
    reportRun: (reportId: string) => `/reports/${encodeURIComponent(reportId)}/run`,
    reportExport: (reportId: string, format: 'csv' | 'json' | 'pdf') =>
      `/reports/${encodeURIComponent(reportId)}/export?format=${format}`,
    reportStream: (reportId: string) => `/reports/${encodeURIComponent(reportId)}/stream`,
    reportCells: (reportId: string) => `/reports/${encodeURIComponent(reportId)}/cells`,
    uploadAudio: (reportId: string) => `/reports/${encodeURIComponent(reportId)}/cells/audio`,
    cellDetail: (cellId: string) => `/cells/${encodeURIComponent(cellId)}`,
    cellFullContent: (cellId: string) => `/cells/${encodeURIComponent(cellId)}/full-content`,
    cellRun: (cellId: string) => `/cells/${encodeURIComponent(cellId)}/run`,
  },
  admin: {
    users: '/admin/users',
    userDetail: (userId: string) => `/admin/users/${encodeURIComponent(userId)}`,
  },
} as const;

export function buildApiUrl(path: string, isPublicHealth = false): string {
  if (isPublicHealth) {
    return `${BACKEND_CONFIG.baseUrl}${path}`;
  }
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  return `${BACKEND_CONFIG.baseUrl}${BACKEND_CONFIG.apiPrefix}${cleanPath}`;
}

export function buildSseUrl(path: string, token: string | null): string {
  const url = buildApiUrl(path);
  if (!token || !BACKEND_CONFIG.sseUseQueryToken) {
    return url;
  }
  const separator = url.includes('?') ? '&' : '?';
  return `${url}${separator}token=${encodeURIComponent(token)}`;
}

// ---------- Compatibility Adapters ----------

type AnyDict = Record<string, unknown>;

function str(value: unknown, fallback = ''): string {
  return typeof value === 'string' ? value : fallback;
}

function num(value: unknown, fallback = 0): number {
  const n = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(n) ? n : fallback;
}

function bool(value: unknown, fallback = false): boolean {
  return typeof value === 'boolean' ? value : fallback;
}

function normalizeRole(value: unknown): Role {
  return String(value ?? '').toUpperCase() === 'ADMIN' ? 'ADMIN' : 'USER';
}

function normalizeContext(value: unknown): ContentContext {
  const v = str(value, BACKEND_CONFIG.defaultContext);
  if (
    v === 'post' ||
    v === 'comment' ||
    v === 'livestream_chat' ||
    v === 'ad_voiceover' ||
    v === 'video_script'
  ) {
    return v;
  }
  return BACKEND_CONFIG.defaultContext;
}

function normalizeStrategy(value: unknown): ModerationStrategy {
  const v = str(value, BACKEND_CONFIG.defaultStrategy);
  if (v === 'zero_shot' || v === 'few_shot' || v === 'cot') return v;
  return BACKEND_CONFIG.defaultStrategy;
}

function normalizeStatus(value: unknown): CellStatus {
  const v = str(value, 'IDLE').toUpperCase();
  if (v === 'IDLE' || v === 'RUNNING' || v === 'DONE' || v === 'ERROR') return v;
  return 'IDLE';
}

function normalizeSeverity(value: unknown): SeverityLevel | null {
  if (value === null || value === undefined || value === '') return null;
  const v = String(value).toUpperCase();
  if (v === 'SAFE' || v === 'ADMINISTRATIVE' || v === 'CRIMINAL') return v;
  return null;
}

function normalizePolicySeverity(value: unknown): PolicyClause['severity'] {
  const v = str(value, 'high').toLowerCase();
  if (v === 'criminal' || v === 'critical') return 'critical';
  if (v === 'administrative' || v === 'high') return 'high';
  if (v === 'medium') return 'medium';
  if (v === 'safe' || v === 'low') return 'low';
  return 'high';
}

export const compatAdapter = {
  extractAccessToken(raw: AnyDict): string {
    return str(raw.access_token ?? raw.accessToken ?? raw.token);
  },

  normalizeUser(raw: AnyDict): AuthUser {
    const email = str(raw.email);
    const fullName = str(raw.full_name ?? raw.fullName, email.split('@')[0] || 'Người dùng');
    const rawLimit = raw.budget_limit_usd ?? raw.budgetLimitUsd;
    return {
      id: str(raw.id ?? raw.user_id),
      email,
      fullName,
      role: normalizeRole(raw.role),
      budgetUsedUsd: num(raw.budget_used_usd ?? raw.budgetUsedUsd, 0),
      budgetLimitUsd:
        rawLimit === null || rawLimit === undefined || rawLimit === '' ? null : num(rawLimit, 1),
      isActive: bool(raw.is_active ?? raw.isActive, true),
    };
  },

  normalizeAdminUser(raw: AnyDict): AdminUserRecord {
    const base = compatAdapter.normalizeUser(raw);
    return {
      ...base,
      createdAt: str(raw.created_at ?? raw.createdAt, ''),
      reportCount: num(raw.report_count ?? raw.reportCount, 0),
    };
  },

  normalizePoliciesResponse(raw: unknown): { version: string; items: PolicyClause[] } {
    const obj = (raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {}) as AnyDict;
    const version = str(obj.policy_version ?? obj.version, BACKEND_CONFIG.defaultPolicyVersion);
    const rawPolicies = obj.policies ?? obj.items ?? (Array.isArray(raw) ? raw : []);

    let entries: Array<[string, AnyDict]> = [];
    if (Array.isArray(rawPolicies)) {
      entries = rawPolicies.map((item, idx) => {
        const d = (item ?? {}) as AnyDict;
        return [str(d.category ?? d.code ?? d.id, `D${idx + 1}`), d];
      });
    } else if (rawPolicies && typeof rawPolicies === 'object') {
      entries = Object.entries(rawPolicies as AnyDict).map(([key, val]) => [
        key,
        (val && typeof val === 'object' ? val : { description: String(val ?? '') }) as AnyDict,
      ]);
    }

    const items: PolicyClause[] = entries.map(([key, e], idx) => ({
      id: str(e.id ?? e.category ?? e.code, key || `clause-${idx + 1}`),
      code: str(e.code ?? e.law_code ?? e.category, key || `D${idx + 1}`),
      title: str(e.title ?? e.name ?? e.label ?? e.legal_reference, key || `Điều khoản ${idx + 1}`),
      description: str(e.description ?? e.summary ?? e.detail ?? e.legal_reference),
      severity: normalizePolicySeverity(e.severity ?? e.default_severity),
      version: str(e.version, version),
    }));

    return { version, items };
  },

  normalizeReport(raw: AnyDict): ReportSummary {
    return {
      id: str(raw.id ?? raw.report_id),
      userId: typeof raw.user_id === 'string' ? raw.user_id : undefined,
      title: str(raw.title, 'Báo cáo trống mới'),
      defaultStrategy: normalizeStrategy(raw.default_strategy),
      cellCount: num(raw.cell_count, 0),
      violationCount: num(raw.violation_count, 0),
      createdAt: typeof raw.created_at === 'string' ? raw.created_at : undefined,
      updatedAt: str(raw.updated_at ?? raw.created_at, new Date().toISOString()),
    };
  },

  normalizeResultPayload(raw: unknown): ModerationResultPayload | null {
    if (!raw || typeof raw !== 'object') return null;
    const p = raw as AnyDict;
    const rawViolations = Array.isArray(p.violations) ? p.violations : [];
    const violations: ModerationViolation[] = rawViolations.map((entry) => {
      const v = (entry ?? {}) as AnyDict;
      return {
        category: str(v.category),
        severity: normalizeSeverity(v.severity) ?? 'ADMINISTRATIVE',
        legalReference: str(v.legal_reference),
        flaggedSnippets: Array.isArray(v.flagged_snippets) ? v.flagged_snippets.map(String) : [],
        reasoning: str(v.reasoning),
        confidence: num(v.confidence, 0),
      };
    });

    const tokenUsage = (p.token_usage && typeof p.token_usage === 'object' ? p.token_usage : {}) as AnyDict;

    return {
      isViolation: bool(p.is_violation, violations.length > 0),
      maxSeverity: normalizeSeverity(p.max_severity) ?? 'SAFE',
      violations,
      suggestedAction: typeof p.suggested_action === 'string' ? (p.suggested_action as SuggestedAction) : undefined,
      analysisSummary: str(p.analysis_summary),
      processingTimeMs: p.processing_time_ms !== undefined ? num(p.processing_time_ms) : undefined,
      totalTokens: tokenUsage.total_tokens !== undefined ? num(tokenUsage.total_tokens) : undefined,
      estimatedCostUsd: tokenUsage.estimated_cost_usd !== undefined ? num(tokenUsage.estimated_cost_usd) : undefined,
      modelUsed: typeof p.model_used === 'string' ? p.model_used : undefined,
      strategyUsed: typeof p.strategy_used === 'string' ? normalizeStrategy(p.strategy_used) : undefined,
      promptVersion: typeof p.prompt_version === 'string' ? p.prompt_version : undefined,
      policyVersion: typeof p.policy_version === 'string' ? p.policy_version : undefined,
      cacheHit: bool(p.cache_hit, false),
      piiMaskedCount: num(p.pii_masked_count, 0),
    };
  },

  normalizeCell(raw: AnyDict): ModerationCell {
    const inputType: InputType = str(raw.input_type, 'TEXT').toUpperCase() === 'AUDIO' ? 'AUDIO' : 'TEXT';
    const resultPayload = compatAdapter.normalizeResultPayload(raw.result_payload);

    return {
      id: str(raw.id ?? raw.cell_id),
      reportId: str(raw.report_id),
      orderIndex: num(raw.order_index, 0),
      inputType,
      contextType: normalizeContext(raw.context_type),
      contentText: typeof raw.content_text === 'string' ? raw.content_text : null,
      storageUri: typeof raw.storage_uri === 'string' ? raw.storage_uri : null,
      contentHash: typeof raw.content_hash === 'string' ? raw.content_hash : undefined,
      strategyName: normalizeStrategy(raw.strategy_name),
      status: normalizeStatus(raw.status),
      maxSeverity: normalizeSeverity(raw.max_severity) ?? resultPayload?.maxSeverity ?? null,
      costUsd: num(raw.cost_usd, 0),
      errorMessage: typeof raw.error_message === 'string' ? raw.error_message : null,
      resultPayload,
      createdAt: str(raw.created_at, new Date().toISOString()),
      updatedAt: str(raw.updated_at ?? raw.created_at, new Date().toISOString()),
    };
  },

  buildLoginPayload(email: string, password: string): AnyDict {
    return { email: email.trim().toLowerCase(), password };
  },

  buildCreateCellPayload(input: {
    contentText: string;
    contextType: ContentContext;
    strategyName?: ModerationStrategy;
    orderIndex?: number;
  }): AnyDict {
    return {
      content_text: input.contentText.trim(),
      context_type: input.contextType,
      ...(input.strategyName ? { strategy_name: input.strategyName } : {}),
      ...(input.orderIndex !== undefined ? { order_index: input.orderIndex } : {}),
      input_type: 'TEXT',
    };
  },
};
