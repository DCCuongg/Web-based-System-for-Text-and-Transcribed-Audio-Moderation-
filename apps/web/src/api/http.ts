import { BACKEND_CONFIG, buildApiUrl } from '@/config/backend.config';

export class ApiError extends Error {
  status: number;
  detail?: unknown;

  constructor(message: string, status: number, detail?: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

let unauthorizedHandler: (() => void) | null = null;

export function registerUnauthorizedHandler(handler: () => void): void {
  unauthorizedHandler = handler;
}

export function getStoredToken(): string | null {
  try {
    return localStorage.getItem(BACKEND_CONFIG.authTokenStorageKey);
  } catch {
    return null;
  }
}

function mapStatusMessage(status: number, serverMsg: string): string {
  if (status === 401) return serverMsg || 'Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.';
  if (status === 402) return serverMsg || 'Đã vượt hạn mức ngân sách kiểm duyệt (budget_limit_usd).';
  if (status === 403) return serverMsg || 'Bạn không có quyền truy cập chức năng này.';
  if (status === 404) return serverMsg || 'Không tìm thấy tài nguyên yêu cầu.';
  if (status === 409) return serverMsg || 'Dữ liệu xung đột hoặc mục đang ở trạng thái chạy.';
  if (status === 429) {
    return serverMsg || `Đã chạm giới hạn tốc độ (${BACKEND_CONFIG.rateLimitPerMinute} request/phút). Vui lòng thử lại sau ít giây.`;
  }
  return serverMsg || `Lỗi máy chủ (${status}).`;
}

export interface HttpOptions extends Omit<RequestInit, 'body'> {
  body?: unknown;
  isPublicHealth?: boolean;
  responseType?: 'json' | 'blob';
  skipAuth?: boolean;
}

export async function httpRequest<T>(path: string, options: HttpOptions = {}): Promise<T> {
  const { body, isPublicHealth = false, responseType = 'json', skipAuth = false, headers, ...rest } = options;

  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), BACKEND_CONFIG.requestTimeoutMs);

  const reqHeaders = new Headers(headers);
  if (!skipAuth) {
    const token = getStoredToken();
    if (token) {
      reqHeaders.set('Authorization', `Bearer ${token}`);
    }
  }

  let fetchBody: BodyInit | undefined;
  if (body instanceof FormData) {
    fetchBody = body;
  } else if (body !== undefined) {
    if (!reqHeaders.has('Content-Type')) {
      reqHeaders.set('Content-Type', 'application/json');
    }
    fetchBody = JSON.stringify(body);
  }

  try {
    const response = await fetch(buildApiUrl(path, isPublicHealth), {
      ...rest,
      headers: reqHeaders,
      body: fetchBody,
      signal: controller.signal,
    });

    if (!response.ok) {
      let detail: unknown;
      let serverMsg = '';
      try {
        const errJson = (await response.json()) as Record<string, unknown>;
        detail = errJson;
        if (typeof errJson.detail === 'string') {
          serverMsg = errJson.detail;
        } else if (Array.isArray(errJson.detail)) {
          serverMsg = errJson.detail
            .map((item) => {
              const e = (item ?? {}) as Record<string, unknown>;
              const loc = Array.isArray(e.loc)
                ? (e.loc.length > 1 ? e.loc.slice(1) : e.loc).join('.')
                : '';
              const msg = typeof e.msg === 'string' ? e.msg : JSON.stringify(e);
              return loc ? `${loc}: ${msg}` : msg;
            })
            .join(' | ');
        } else if (typeof errJson.message === 'string') {
          serverMsg = errJson.message;
        }
      } catch {
        // Bỏ qua nếu body lỗi không phải JSON
      }

      if (response.status === 401 && !skipAuth && unauthorizedHandler) {
        unauthorizedHandler();
      }
      throw new ApiError(mapStatusMessage(response.status, serverMsg), response.status, detail);
    }

    if (response.status === 204) {
      return undefined as T;
    }

    if (responseType === 'blob') {
      return (await response.blob()) as T;
    }

    return (await response.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Hết thời gian chờ phản hồi từ máy chủ.', 408);
    }
    throw new ApiError('Không thể kết nối tới backend API.', 0, err);
  } finally {
    window.clearTimeout(timeoutId);
  }
}
