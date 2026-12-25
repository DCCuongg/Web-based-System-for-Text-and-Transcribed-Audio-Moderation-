export type Role = 'USER' | 'ADMIN';

export type ContentContext =
  | 'post'
  | 'comment'
  | 'livestream_chat'
  | 'ad_voiceover'
  | 'video_script';

export type ModerationStrategy = 'zero_shot' | 'few_shot' | 'cot';

export type InputType = 'TEXT' | 'AUDIO';

export type CellStatus = 'IDLE' | 'RUNNING' | 'DONE' | 'ERROR';

export type SeverityLevel = 'SAFE' | 'ADMINISTRATIVE' | 'CRIMINAL';

export type SuggestedAction =
  | 'ALLOW'
  | 'WARNING_BANNER'
  | 'AGE_GATE_18'
  | 'ESCALATE_HUMAN_REVIEW'
  | 'BLOCK_AND_REPORT';

export type ActiveView = 'new' | 'report' | 'policies' | 'admin-users';

export interface AuthUser {
  id: string;
  email: string;
  fullName: string;
  role: Role;
  budgetUsedUsd: number;
  budgetLimitUsd: number | null; // null = không giới hạn
  isActive: boolean;
}

export interface PolicyClause {
  id: string;
  code: string;
  title: string;
  description: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  version: string;
}

export interface ReportSummary {
  id: string;
  userId?: string;
  title: string;
  defaultStrategy: ModerationStrategy;
  cellCount: number;
  violationCount: number;
  createdAt?: string;
  updatedAt: string;
}

export interface ModerationViolation {
  category: string;
  severity: SeverityLevel;
  legalReference: string;
  flaggedSnippets: string[];
  reasoning: string;
  confidence: number;
}

export interface ModerationResultPayload {
  isViolation: boolean;
  maxSeverity: SeverityLevel;
  violations: ModerationViolation[];
  suggestedAction?: SuggestedAction;
  analysisSummary: string;
  processingTimeMs?: number;
  totalTokens?: number;
  estimatedCostUsd?: number;
  modelUsed?: string;
  strategyUsed?: ModerationStrategy;
  promptVersion?: string;
  policyVersion?: string;
  cacheHit: boolean;
  piiMaskedCount: number;
}

export interface ModerationCell {
  id: string;
  reportId: string;
  orderIndex: number;
  inputType: InputType;
  contextType: ContentContext;
  contentText: string | null;
  storageUri: string | null;
  contentHash?: string;
  strategyName: ModerationStrategy;
  status: CellStatus;
  maxSeverity: SeverityLevel | null;
  costUsd: number;
  errorMessage: string | null;
  resultPayload: ModerationResultPayload | null;
  transcriptPreview?: string;
  createdAt: string;
  updatedAt: string;
}

export interface ReportDetail extends ReportSummary {
  cells: ModerationCell[];
}

export interface CellRunRequest {
  strategy_name?: ModerationStrategy;
  model_name?: string;
  force_rerun?: boolean;
  mask_pii?: boolean;
}

export interface CellRunAccepted {
  cell_id: string;
  report_id: string;
  status: 'RUNNING';
  task_id?: string;
  message?: string;
}

export interface FullContentResponse {
  cell_id: string;
  input_type: InputType;
  storage_uri: string | null;
  full_text: string;
}

export const CONTENT_CONTEXT_OPTIONS: Array<{ value: ContentContext; label: string }> = [
  { value: 'post', label: 'Bài đăng MXH' },
  { value: 'comment', label: 'Bình luận' },
  { value: 'livestream_chat', label: 'Chat Livestream' },
  { value: 'ad_voiceover', label: 'Lời thoại quảng cáo' },
  { value: 'video_script', label: 'Kịch bản video' },
];

export const STRATEGY_OPTIONS: Array<{ value: ModerationStrategy; label: string }> = [
  { value: 'zero_shot', label: 'Zero-shot: Nhanh' },
  { value: 'few_shot', label: 'Few-shot: Cân bằng' },
  { value: 'cot', label: 'Chain-of-Thought: Cao' },
];
