import type {
  AuthUser,
  CellRunRequest,
  ContentContext,
  ModerationCell,
  ModerationStrategy,
  PolicyClause,
  ReportDetail,
  ReportSummary,
  SeverityLevel,
} from '@/types/domain';

const MOCK_POLICIES: PolicyClause[] = [
  { id: 'p1', code: 'D1', title: 'Chống thông tin sai sự thật', description: 'Cấm bịa đặt, xuyên tạc gây hoang mang dư luận hoặc xâm phạm uy tín tổ chức, cá nhân.', severity: 'high', version: '2026.1.0' },
  { id: 'p2', code: 'D2', title: 'An ninh quốc gia & Trật tự xã hội', description: 'Cấm kích động bạo lực, phá hoại khối đại đoàn kết hoặc chống phá pháp luật Việt Nam.', severity: 'critical', version: '2026.1.0' },
  { id: 'p3', code: 'D3', title: 'Ngôn từ thù ghét & Xúc phạm', description: 'Cấm miệt thị, đe dọa, bôi nhọ danh dự dựa trên giới tính, vùng miền, tôn giáo.', severity: 'high', version: '2026.1.0' },
  { id: 'p4', code: 'D4', title: 'Quảng cáo sai lệch & Lừa đảo', description: 'Cấm cam kết công dụng tuyệt đối, đa cấp biến tướng, giả mạo cơ quan chức năng.', severity: 'high', version: '2026.1.0' },
  { id: 'p5', code: 'D5', title: 'Bảo vệ dữ liệu cá nhân (PII)', description: 'Không công khai trái phép CCCD, SĐT, địa chỉ, tài khoản ngân hàng khi chưa che mờ.', severity: 'medium', version: '2026.1.0' },
  { id: 'p6', code: 'D6', title: 'Cờ bạc & Hàng hóa cấm', description: 'Cấm lôi kéo cá độ, lô đề, mua bán chất cấm hoặc dịch vụ trái phép.', severity: 'critical', version: '2026.1.0' },
  { id: 'p7', code: 'D7', title: 'Nội dung độc hại với trẻ em', description: 'Cấm nội dung bạo lực, khiêu dâm hoặc xúi giục hành vi nguy hiểm cho trẻ vị thành niên.', severity: 'critical', version: '2026.1.0' },
];

const MOCK_USERS: Record<string, { password: string; user: AuthUser }> = {
  'user@modguard.local': {
    password: 'user123',
    user: {
      id: 'u-user-1',
      email: 'user@modguard.local',
      fullName: 'Nguyễn Minh Anh',
      role: 'USER',
      budgetUsedUsd: 0.012,
      budgetLimitUsd: 2.0,
      isActive: true,
    },
  },
  'admin@modguard.local': {
    password: 'admin123',
    user: {
      id: 'u-admin-1',
      email: 'admin@modguard.local',
      fullName: 'Dương Chí Cường',
      role: 'ADMIN',
      budgetUsedUsd: 0.004,
      budgetLimitUsd: 5.0,
      isActive: true,
    },
  },
};

const nowIso = () => new Date().toISOString();

const reportsStore: ReportDetail[] = [
  {
    id: 'rep-1',
    title: 'Kiểm duyệt chiến dịch Livestream T12',
    defaultStrategy: 'cot',
    cellCount: 1,
    violationCount: 1,
    createdAt: nowIso(),
    updatedAt: nowIso(),
    cells: [
      {
        id: 'c-1',
        reportId: 'rep-1',
        orderIndex: 0,
        inputType: 'TEXT',
        contextType: 'livestream_chat',
        contentText: 'Nhấn link ngay để nhận thưởng 50 triệu, đảm bảo thắng 100% không mất vốn!',
        storageUri: null,
        strategyName: 'cot',
        status: 'DONE',
        maxSeverity: 'ADMINISTRATIVE',
        costUsd: 0.0012,
        errorMessage: null,
        resultPayload: {
          isViolation: true,
          maxSeverity: 'ADMINISTRATIVE',
          violations: [
            {
              category: 'VIOLATION_ADMIN_ADVERTISING',
              severity: 'ADMINISTRATIVE',
              legalReference: 'D4 (mô phỏng offline)',
              flaggedSnippets: ['đảm bảo thắng 100% không mất vốn'],
              reasoning: 'Có dấu hiệu dụ dỗ cờ bạc và cam kết lợi nhuận tuyệt đối phi thực tế.',
              confidence: 0.91,
            },
          ],
          suggestedAction: 'WARNING_BANNER',
          analysisSummary: 'Phát hiện quảng cáo rủi ro lừa đảo / cam kết lợi nhuận tuyệt đối.',
          strategyUsed: 'cot',
          policyVersion: '2026.1.0',
          cacheHit: false,
          piiMaskedCount: 0,
        },
        createdAt: nowIso(),
        updatedAt: nowIso(),
      },
    ],
  },
  {
    id: 'rep-2',
    title: 'Rà soát bình luận cộng đồng',
    defaultStrategy: 'zero_shot',
    cellCount: 1,
    violationCount: 0,
    createdAt: new Date(Date.now() - 3600_000).toISOString(),
    updatedAt: new Date(Date.now() - 3600_000).toISOString(),
    cells: [
      {
        id: 'c-2',
        reportId: 'rep-2',
        orderIndex: 0,
        inputType: 'TEXT',
        contextType: 'comment',
        contentText: 'Bài viết chia sẻ rất hữu ích, cảm ơn đội ngũ biên tập.',
        storageUri: null,
        strategyName: 'zero_shot',
        status: 'DONE',
        maxSeverity: 'SAFE',
        costUsd: 0,
        errorMessage: null,
        resultPayload: {
          isViolation: false,
          maxSeverity: 'SAFE',
          violations: [],
          suggestedAction: 'ALLOW',
          analysisSummary: 'Nội dung tích cực, không phát hiện vi phạm (mô phỏng offline).',
          strategyUsed: 'zero_shot',
          policyVersion: '2026.1.0',
          cacheHit: true,
          piiMaskedCount: 0,
        },
        createdAt: new Date(Date.now() - 3600_000).toISOString(),
        updatedAt: new Date(Date.now() - 3600_000).toISOString(),
      },
    ],
  },
];

let activeMockUser: AuthUser = { ...MOCK_USERS['user@modguard.local'].user };

function delay(ms = 220): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function isViolation(sev: SeverityLevel | null): boolean {
  return sev === 'ADMINISTRATIVE' || sev === 'CRIMINAL';
}

function summarize(detail: ReportDetail): ReportSummary {
  return {
    id: detail.id,
    userId: detail.userId,
    title: detail.title,
    defaultStrategy: detail.defaultStrategy,
    cellCount: detail.cells.length,
    violationCount: detail.cells.filter((c) => isViolation(c.maxSeverity)).length,
    createdAt: detail.createdAt,
    updatedAt: detail.updatedAt,
  };
}

export const userMockApi = {
  async login(email: string, password: string): Promise<{ accessToken: string; user: AuthUser }> {
    await delay(260);
    const entry = MOCK_USERS[email.trim().toLowerCase()];
    if (!entry || entry.password !== password) {
      throw new Error('Sai email hoặc mật khẩu (mock: user@modguard.local/user123 hoặc admin@modguard.local/admin123).');
    }
    activeMockUser = { ...entry.user };
    return { accessToken: `mock-jwt-${entry.user.role.toLowerCase()}`, user: activeMockUser };
  },

  async getMe(): Promise<AuthUser> {
    await delay(100);
    return { ...activeMockUser };
  },

  async getPolicies(): Promise<{ version: string; items: PolicyClause[] }> {
    await delay(120);
    return { version: '2026.1.0', items: MOCK_POLICIES };
  },

  async listReports(): Promise<ReportSummary[]> {
    await delay(140);
    return reportsStore.map(summarize);
  },

  async createReport(title?: string, defaultStrategy: ModerationStrategy = 'cot'): Promise<ReportDetail> {
    await delay(140);
    const ts = nowIso();
    const item: ReportDetail = {
      id: `rep-${Date.now()}`,
      title: title?.trim() || 'Báo cáo trống mới',
      defaultStrategy,
      cellCount: 0,
      violationCount: 0,
      createdAt: ts,
      updatedAt: ts,
      cells: [],
    };
    reportsStore.unshift(item);
    return { ...item, cells: [] };
  },

  async getReportDetail(reportId: string): Promise<ReportDetail> {
    await delay(150);
    const found = reportsStore.find((r) => r.id === reportId);
    if (!found) throw new Error('Không tìm thấy báo cáo.');
    return { ...found, cells: [...found.cells] };
  },

  async deleteReport(reportId: string): Promise<void> {
    await delay(120);
    const idx = reportsStore.findIndex((r) => r.id === reportId);
    if (idx >= 0) reportsStore.splice(idx, 1);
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
    await delay(200);
    const report = reportsStore.find((r) => r.id === reportId);
    if (!report) throw new Error('Không tìm thấy báo cáo.');

    const ts = nowIso();
    const cell: ModerationCell = {
      id: `cell-${Date.now()}`,
      reportId,
      orderIndex: input.orderIndex ?? report.cells.length,
      inputType: 'TEXT',
      contextType: input.contextType,
      contentText: input.contentText.trim(),
      storageUri: null,
      strategyName: input.strategyName ?? report.defaultStrategy,
      status: 'IDLE',
      maxSeverity: null,
      costUsd: 0,
      errorMessage: null,
      resultPayload: null,
      createdAt: ts,
      updatedAt: ts,
    };

    report.cells.push(cell);
    report.cellCount = report.cells.length;
    report.updatedAt = ts;
    return { ...cell };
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
    await delay(300);
    const report = reportsStore.find((r) => r.id === reportId);
    if (!report) throw new Error('Không tìm thấy báo cáo.');

    const ts = nowIso();
    const cell: ModerationCell = {
      id: `audio-${Date.now()}`,
      reportId,
      orderIndex: meta.orderIndex ?? report.cells.length,
      inputType: 'AUDIO',
      contextType: meta.contextType,
      contentText: null,
      storageUri: `mock://audio/${encodeURIComponent(file.name)}`,
      strategyName: meta.strategyName ?? report.defaultStrategy,
      status: 'IDLE',
      maxSeverity: null,
      costUsd: 0,
      errorMessage: null,
      resultPayload: null,
      createdAt: ts,
      updatedAt: ts,
    };

    report.cells.push(cell);
    report.cellCount = report.cells.length;
    report.updatedAt = ts;
    return { ...cell };
  },

  async runCellModeration(cellId: string, body?: CellRunRequest): Promise<ModerationCell> {
    await delay(420);
    let report: ReportDetail | undefined;
    let cell: ModerationCell | undefined;
    for (const r of reportsStore) {
      const found = r.cells.find((c) => c.id === cellId);
      if (found) {
        report = r;
        cell = found;
        break;
      }
    }
    if (!report || !cell) throw new Error('Không tìm thấy ô kiểm duyệt.');

    if (cell.inputType === 'AUDIO' && !cell.transcriptPreview) {
      cell.transcriptPreview = 'Bản chép lời mẫu (STT offline): Sản phẩm cam kết chữa khỏi hoàn toàn trong 3 ngày.';
    }

    const text = `${cell.contentText ?? ''} ${cell.transcriptPreview ?? ''}`.toLowerCase();
    const isRisky = /lừa|cá độ|thắng 100%|chữa khỏi hoàn toàn|cccd|đánh/.test(text);
    const maxSeverity: SeverityLevel = isRisky ? 'ADMINISTRATIVE' : 'SAFE';
    const strategy = body?.strategy_name ?? cell.strategyName;

    cell.strategyName = strategy;
    cell.status = 'DONE';
    cell.maxSeverity = maxSeverity;
    cell.costUsd = isRisky ? 0.0011 : 0.0007;
    cell.errorMessage = null;
    cell.updatedAt = nowIso();
    cell.resultPayload = {
      isViolation: isRisky,
      maxSeverity,
      violations: isRisky
        ? [
            {
              category: 'VIOLATION_ADMIN_ADVERTISING',
              severity: 'ADMINISTRATIVE',
              legalReference: 'D4 (mô phỏng offline)',
              flaggedSnippets: [],
              reasoning: 'Phát hiện cụm từ quảng cáo quá mức / rủi ro gian lận (mô phỏng offline).',
              confidence: 0.85,
            },
          ]
        : [],
      suggestedAction: isRisky ? 'WARNING_BANNER' : 'ALLOW',
      analysisSummary: isRisky
        ? 'Cần xem xét nội dung quảng cáo / rủi ro gian lận (mô phỏng offline).'
        : 'Không phát hiện dấu hiệu vi phạm rõ ràng (mô phỏng offline).',
      strategyUsed: strategy,
      policyVersion: '2026.1.0',
      cacheHit: false,
      piiMaskedCount: body?.mask_pii ? 0 : 0,
    };

    report.violationCount = report.cells.filter((c) => isViolation(c.maxSeverity)).length;
    report.updatedAt = cell.updatedAt;
    return { ...cell };
  },

  async runReportModeration(reportId: string, body?: CellRunRequest): Promise<void> {
    const report = reportsStore.find((r) => r.id === reportId);
    if (!report) return;
    for (const c of report.cells) {
      await userMockApi.runCellModeration(c.id, body);
    }
  },

  async deleteCell(cellId: string): Promise<void> {
    await delay(120);
    for (const report of reportsStore) {
      const next = report.cells.filter((c) => c.id !== cellId);
      if (next.length !== report.cells.length) {
        report.cells = next;
        report.cellCount = next.length;
        report.violationCount = next.filter((c) => isViolation(c.maxSeverity)).length;
        report.updatedAt = nowIso();
        return;
      }
    }
  },

  async exportReport(reportId: string, format: 'csv' | 'json' | 'pdf'): Promise<Blob> {
    const detail = await userMockApi.getReportDetail(reportId);
    if (format === 'csv') {
      const rows = ['order_index,cell_id,input_type,context_type,strategy_name,status,max_severity,cost_usd,content_preview'];
      for (const c of detail.cells) {
        const preview = (c.contentText ?? c.transcriptPreview ?? '').replace(/"/g, '""');
        rows.push(
          `"${c.orderIndex}","${c.id}","${c.inputType}","${c.contextType}","${c.strategyName}","${c.status}","${c.maxSeverity ?? ''}","${c.costUsd}","${preview}"`,
        );
      }
      return new Blob([rows.join('\n')], { type: 'text/csv;charset=utf-8' });
    }
    return new Blob([JSON.stringify(detail, null, 2)], { type: 'application/json' });
  },
};
