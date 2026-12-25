import { buildSseUrl, compatAdapter } from '@/config/backend.config';
import type { ModerationCell, ModerationResultPayload, ModerationStrategy, SeverityLevel } from '@/types/domain';
import { getStoredToken } from './http';

export interface ReportStreamHandlers {
  onInit?: (cells: ModerationCell[]) => void;
  onCellStatus?: (msg: { cellId: string; strategyName?: ModerationStrategy }) => void;
  onCellTranscribed?: (msg: { cellId: string; transcriptPreview: string }) => void;
  onCellCompleted?: (msg: {
    cellId: string;
    maxSeverity: SeverityLevel;
    cacheHit: boolean;
    costUsd: number;
    resultPayload: ModerationResultPayload | null;
  }) => void;
  onCellError?: (msg: { cellId: string; errorMessage: string }) => void;
  onError?: (err: Event) => void;
}

const MAX_CONSECUTIVE_ERRORS = 5;

export function openReportEventStream(path: string, handlers: ReportStreamHandlers): () => void {
  const url = buildSseUrl(path, getStoredToken());
  const source = new EventSource(url);
  let consecutiveErrors = 0;
  let closed = false;

  source.onopen = () => {
    consecutiveErrors = 0;
  };

  source.onmessage = (event: MessageEvent<string>) => {
    if (closed) return;
    consecutiveErrors = 0;
    try {
      const msg = JSON.parse(event.data) as Record<string, unknown>;
      const eventName = String(msg.event ?? '');
      const cellId = typeof msg.cell_id === 'string' ? msg.cell_id : '';

      switch (eventName) {
        case 'init': {
          const rawCells = Array.isArray(msg.cells) ? msg.cells : [];
          handlers.onInit?.(rawCells.map((c) => compatAdapter.normalizeCell((c ?? {}) as Record<string, unknown>)));
          break;
        }
        case 'cell_status': {
          if (cellId) {
            handlers.onCellStatus?.({
              cellId,
              strategyName: typeof msg.strategy_name === 'string' ? (msg.strategy_name as ModerationStrategy) : undefined,
            });
          }
          break;
        }
        case 'cell_transcribed': {
          if (cellId && typeof msg.transcript_preview === 'string') {
            handlers.onCellTranscribed?.({
              cellId,
              transcriptPreview: msg.transcript_preview,
            });
          }
          break;
        }
        case 'cell_completed': {
          if (cellId) {
            const resultPayload = compatAdapter.normalizeResultPayload(msg.result_payload);
            const rawSeverity = String(msg.max_severity ?? resultPayload?.maxSeverity ?? 'SAFE').toUpperCase();
            const maxSeverity: SeverityLevel =
              rawSeverity === 'ADMINISTRATIVE' || rawSeverity === 'CRIMINAL' ? rawSeverity : 'SAFE';
            const parsedCost = Number(msg.cost_usd ?? 0);
            const costUsd = Number.isFinite(parsedCost) ? parsedCost : 0;
            handlers.onCellCompleted?.({
              cellId,
              maxSeverity,
              cacheHit: Boolean(msg.cache_hit ?? resultPayload?.cacheHit),
              costUsd,
              resultPayload,
            });
          }
          break;
        }
        case 'cell_error': {
          if (cellId) {
            handlers.onCellError?.({
              cellId,
              errorMessage: typeof msg.error_message === 'string' ? msg.error_message : 'Lỗi kiểm duyệt.',
            });
          }
          break;
        }
        default:
          break;
      }
    } catch {
      // Bỏ qua heartbeat/chuỗi rỗng không phải JSON
    }
  };

  source.onerror = (event) => {
    if (closed) return;
    consecutiveErrors += 1;
    handlers.onError?.(event);
    if (consecutiveErrors >= MAX_CONSECUTIVE_ERRORS) {
      closed = true;
      source.close();
    }
  };

  return () => {
    closed = true;
    source.close();
  };
}
