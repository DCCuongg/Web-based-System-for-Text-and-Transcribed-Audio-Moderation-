
# BACKEND API — AI Content Moderation System (`v2.0.0`)

Backend FastAPI cung cấp REST API và luồng SSE cho hệ thống kiểm duyệt nội dung văn bản & âm thanh tiếng Việt theo pháp luật Việt Nam. Hai file router `apps/api/routers/moderation.py` và `apps/api/routers/upload.py` hiện đang rỗng và chưa được mount.

## 1. Cấu hình kết nối & Quy tắc chung

* **API Prefix:** `/api/v1` (riêng `GET /health` không có prefix)
* **Base URL local (mặc định khi chạy Docker):** `http://localhost:8000`
* **CORS mặc định:** `http://localhost:5173`, `http://localhost:3000`, `[http://127.0.0.1:5173](http://127.0.0.1:5173)` (`allow_credentials=True`, mở toàn bộ method & header; cấu hình qua `CORS_ORIGINS`)
* **Xác thực JWT (`HS256`, hết hạn mặc định `1440` phút):**
* Endpoint thường: header `Authorization: Bearer <access_token>`
* SSE (`/stream`): hỗ trợ header `Authorization` **hoặc** query `?token=<access_token>` (ưu tiên header nếu gửi cả hai)


* **Rate Limit:** tối đa **`30` request/phút/user** (`RATE_LIMIT_PER_MINUTE`) chỉ áp dụng cho `POST /cells/{cell_id}/run` và `POST /reports/{report_id}/run` (miễn cho `ADMIN` hoặc khi cấu hình `<= 0`)
* **Định dạng lỗi chuẩn FastAPI:** `{ "detail": "<thông báo>" }` (riêng `422` trả về mảng chi tiết lỗi Pydantic)



| HTTP Code | Ý nghĩa khi tích hợp FE |
| --- | --- |
| `400` | Tệp audio sai định dạng, rỗng hoặc vượt `50MB` |
| `401` | Thiếu token, token hết hạn/không hợp lệ, tài khoản không tồn tại hoặc bị khóa |
| `402` | `budget_used_usd >= budget_limit_usd` (khi `budget_limit_usd != null`) |
| `403` | Tài khoản bị khóa khi login, không phải `ADMIN`, hoặc truy cập report/cell của người khác |
| `404` | Không tìm thấy `user`, `report` hoặc `cell` |
| `409` | Trùng email khi đăng ký, hoặc sửa/chạy lại cell đang ở trạng thái `RUNNING` |
| `422` | Sai validation input, UUID sai định dạng, hoặc `content_text` rỗng/toàn khoảng trắng |
| `429` | Vượt rate limit lượt kiểm duyệt/phút

 |

---

## 2. Enum & Hằng số nghiệp vụ

* **`role`:** `USER` | `ADMIN`
* **`input_type`:** `TEXT` | `AUDIO`
* **`context_type`:** `post` | `comment` | `livestream_chat` | `ad_voiceover` | `video_script`
* **`strategy_name`:** `zero_shot` | `few_shot` | `cot`
* **`status` (Cell):** `IDLE` | `RUNNING` | `DONE` | `ERROR`
* **`max_severity` / `severity`:** `SAFE` | `ADMINISTRATIVE` | `CRIMINAL`
* **`suggested_action`:** `ALLOW` | `WARNING_BANNER` | `AGE_GATE_18` | `ESCALATE_HUMAN_REVIEW` | `BLOCK_AND_REPORT`
* **`category` (12 mã = `SAFE` + 5 hành chính + 6 hình sự):**
* An toàn: `SAFE`
* Hành chính: `VIOLATION_ADMIN_FAKE_NEWS`, `VIOLATION_ADMIN_DEFAMATION_INSULT`, `VIOLATION_ADMIN_PRIVACY_LEAK`, `VIOLATION_ADMIN_OBSCENE_VIOLENCE`, `VIOLATION_ADMIN_ADVERTISING`
* Hình sự: `CRIME_NATIONAL_SECURITY`, `CRIME_DEFAMATION_HUMILIATION`, `CRIME_ILLEGAL_INFO_NETWORK`, `CRIME_OBSCENE_DISTRIBUTION`, `CRIME_ABUSE_FREEDOM_DEMOCRACY`, `CRIME_FRAUD_DECEPTION`





---

## 3. Bảng tổng hợp Endpoint (21 endpoints)

| Method | Path | Quyền | Success | Chức năng |
| --- | --- | --- | --- | --- |
| `GET` | `/health` | Public | `200` | Kiểm tra API & kết nối PostgreSQL |
| `GET` | `/api/v1/policies` | Public | `200` | Lấy registry 11 điều khoản luật, version & chiến lược prompt |
| `POST` | `/api/v1/auth/register` | Public | `201` | Đăng ký tài khoản (`role` mặc định `USER`) |
| `POST` | `/api/v1/auth/login` | Public | `200` | Đăng nhập, nhận JWT |
| `GET` | `/api/v1/auth/me` | Auth | `200` | Lấy thông tin & ngân sách user hiện tại |
| `GET` | `/api/v1/admin/users` | Admin | `200` | Danh sách toàn bộ user (`created_at ASC`) |
| `PATCH` | `/api/v1/admin/users/{user_id}` | Admin | `200` | Đổi role, khóa/mở, cập nhật/xóa hoặc reset ngân sách |
| `GET` | `/api/v1/reports` | Auth | `200` | Danh sách report **của chính user đang đăng nhập** (`updated_at DESC`) |
| `POST` | `/api/v1/reports` | Auth | `201` | Tạo báo cáo mới |
| `GET` | `/api/v1/reports/{report_id}` | Owner/Admin | `200` | Chi tiết báo cáo kèm mảng `cells` (`order_index ASC`) |
| `PATCH` | `/api/v1/reports/{report_id}` | Owner/Admin | `200` | Cập nhật `title`, `default_strategy` |
| `DELETE` | `/api/v1/reports/{report_id}` | Owner/Admin | `204` | Xóa báo cáo (cascade toàn bộ cells) |
| `POST` | `/api/v1/reports/{report_id}/run` | Owner/Admin | `202` | Đẩy tất cả cell không `RUNNING` vào hàng đợi kiểm duyệt *(rate-limited)* |
| `GET` | `/api/v1/reports/{report_id}/stream` | Owner/Admin | `200` | SSE stream tiến độ realtime |
| `GET` | `/api/v1/reports/{report_id}/export` | Owner/Admin | `200` | Tải file báo cáo (`csv` / `json` / `pdf`) |
| `POST` | `/api/v1/reports/{report_id}/cells` | Owner/Admin | `201` | Tạo cell `TEXT` |
| `POST` | `/api/v1/reports/{report_id}/cells/audio` | Owner/Admin | `201` | Upload file âm thanh tạo cell `AUDIO` (`multipart/form-data`) |
| `PATCH` | `/api/v1/cells/{cell_id}` | Owner/Admin | `200` | Sửa cell (chặn khi `RUNNING`) |
| `GET` | `/api/v1/cells/{cell_id}/full-content` | Owner/Admin | `200` | Lấy toàn văn từ MinIO (text `>= 5.000` ký tự) hoặc transcript audio |
| `DELETE` | `/api/v1/cells/{cell_id}` | Owner/Admin | `204` | Xóa cell |
| `POST` | `/api/v1/cells/{cell_id}/run` | Owner/Admin | `202` | Đẩy 1 cell vào hàng đợi kiểm duyệt *(rate-limited)*

 |

---

## 4. Chi tiết Input / Output theo nhóm

### 4.1. System & Policies

* **`GET /health`** → `{ status: "ok" | "degraded", database: "connected" | "unreachable", environment, default_model }`
* **`GET /api/v1/policies`** → `{ policy_version: "2026.1.0", default_model, fallback_model, strategies: [{ name, prompt_version }], policies: <11 mục CYBER_POLICY_REGISTRY> }`



### 4.2. Auth & Admin

* **`POST /api/v1/auth/register`**
* Body: `{ email: EmailStr, password: string (6..128), full_name: string (2..120) }`
* Response `201`: `AuthTokenResponse` (email được `strip().lower()`, `full_name` được `strip()`)


* **`POST /api/v1/auth/login`**
* Body: `{ email: EmailStr, password: string (1..128) }`
* Response `200`: `AuthTokenResponse`


* **`PATCH /api/v1/admin/users/{user_id}`** (tất cả optional)
* Body: `{ role?: "USER" | "ADMIN", is_active?: boolean, budget_limit_usd?: number | string | null (>= 0), reset_budget_used?: boolean (default false) }`
* Lưu ý `budget_limit_usd`: **bỏ qua key** để giữ nguyên giá trị cũ; gửi **`null`** để bỏ giới hạn ngân sách (`model_fields_set`).





```json
// AuthTokenResponse (UserResponse mặc định budget_limit_usd = "1.0000", budget_used_usd = "0")
{
  "access_token": "<jwt>",
  "token_type": "bearer",
  "user": {
    "id": "uuid",
    "email": "user@example.com",
    "full_name": "Nguyen Van A",
    "role": "USER",
    "is_active": true,
    "budget_limit_usd": "1.0000",
    "budget_used_usd": "0.00000000",
    "created_at": "2026-12-25T03:00:00Z"
  }
}

```

### 4.3. Reports

* **`POST /api/v1/reports`**: `{ title?: string (1..255, default "Báo cáo kiểm duyệt mới"), default_strategy?: Strategy (default "cot") }` → `ReportDetailResponse` (`cells: []`)
* **`PATCH /api/v1/reports/{report_id}`**: `{ title?: string (1..255), default_strategy?: Strategy }` → `ReportDetailResponse`
* **`GET /api/v1/reports`** → mảng `ReportSummaryResponse` (`id`, `user_id`, `title`, `default_strategy`, `cell_count`, `violation_count`, `created_at`, `updated_at`). `violation_count` đếm các cell có `max_severity` là `ADMINISTRATIVE` hoặc `CRIMINAL`.
* **`POST /api/v1/reports/{report_id}/run`** (body optional)
* Body: `CellRunRequest` = `{ strategy_name?: Strategy, model_name?: string, force_rerun?: boolean (default false), mask_pii?: boolean }`
* Response `202`: `{ report_id, queued_count, cell_ids: string[], message }`


* **`GET /api/v1/reports/{report_id}/export?format=csv|json|pdf`** (default `csv`)
* Header trả về `Content-Disposition: attachment; filename="report_{report_id}.{ext}"`.
* `csv`: UTF-8 BOM (`utf-8-sig`) tương thích Excel, gồm các cột: `order_index, cell_id, input_type, context_type, strategy_name, status, max_severity, categories, legal_references, analysis_summary, cost_usd, content_preview`.
* `json`: `ReportDetailResponse`.
* `pdf`: PDF 1.4 tối giản (`Helvetica` thuần ASCII, tối đa 48 dòng, cắt `summary` 100 ký tự).





### 4.4. Evaluation Cells

* **`POST /api/v1/reports/{report_id}/cells`** (tạo cell `TEXT`)
* Body: `{ content_text: string (bắt buộc sau trim), context_type?: ContextType (default "post"), strategy_name?: Strategy, order_index?: int (>= 0), input_type?: "TEXT" }` (endpoint luôn ép lưu `input_type="TEXT"`)
* Response `201`: `CellResponse`


* **`POST /api/v1/reports/{report_id}/cells/audio`** (`multipart/form-data`)
* Fields: `file` *(bắt buộc; đuôi `.mp3`, `.wav`, `.m4a`, `.ogg`, `.flac`, `.webm`; `0 < size <= 50MB`)*, `context_type` *(default `"ad_voiceover"`)*, `strategy_name` *(optional)*, `order_index` *(optional)*
* Response `201`: `CellResponse` (`content_text: null`, `status: "IDLE"` — chưa chạy STT lúc upload)


* **`PATCH /api/v1/cells/{cell_id}`** (tất cả optional)
* Body: `{ order_index?: int (>= 0), context_type?: ContextType, strategy_name?: Strategy, content_text?: string (min 1) }`
* Nếu gửi `content_text`, backend tự reset `status = "IDLE"`, `max_severity = null`, `result_payload = null`, `error_message = null`.


* **`GET /api/v1/cells/{cell_id}/full-content`** → `{ cell_id, input_type, storage_uri, full_text }`
* **`POST /api/v1/cells/{cell_id}/run`** (body optional: `CellRunRequest`)
* Response `202`: `{ cell_id, report_id, status: "RUNNING", task_id, message }`





```json
// CellResponse kèm cấu trúc đầy đủ của result_payload khi status = "DONE"
{
  "id": "uuid",
  "report_id": "uuid",
  "order_index": 0,
  "input_type": "TEXT",
  "context_type": "post",
  "content_text": "Nội dung mẫu...",
  "storage_uri": null,
  "content_hash": "<sha256-64-hex>",
  "strategy_name": "cot",
  "status": "DONE",
  "max_severity": "ADMINISTRATIVE",
  "cost_usd": "0.00012000",
  "error_message": null,
  "created_at": "2026-12-25T03:00:00Z",
  "updated_at": "2026-12-25T03:00:05Z",
  "result_payload": {
    "is_violation": true,
    "max_severity": "ADMINISTRATIVE",
    "violations": [
      {
        "category": "VIOLATION_ADMIN_ADVERTISING",
        "severity": "ADMINISTRATIVE",
        "legal_reference": "Điều ...",
        "flagged_snippets": ["đoạn vi phạm"],
        "reasoning": "Phân tích ngữ cảnh...",
        "confidence": 0.92
      }
    ],
    "suggested_action": "WARNING_BANNER",
    "analysis_summary": "Tóm tắt lập luận kiểm duyệt...",
    "processing_time_ms": 1450.5,
    "token_usage": {
      "prompt_tokens": 500,
      "completion_tokens": 180,
      "total_tokens": 680,
      "estimated_cost_usd": 0.00012
    },
    "model_used": "gpt-4o-mini",
    "strategy_used": "cot",
    "prompt_version": "v1.0",
    "policy_version": "2026.1.0",
    "cache_hit": false,
    "pii_masked_count": 0
  }
}

```

---

## 5. Luồng SSE Realtime (`GET /api/v1/reports/{report_id}/stream`)

Tất cả message đều gửi qua `data: <JSON>\n\n` (không dùng custom SSE `event:` header), vì vậy FE lắng nghe bằng `eventSource.onmessage` và phân nhánh theo trường `payload.event`. Khi rảnh mỗi 15 giây server gửi comment `: keepalive`.

```js
const es = new EventSource(`${API_BASE}/api/v1/reports/${reportId}/stream?token=${encodeURIComponent(token)}`);
es.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  // msg.event: "init" | "cell_status" | "cell_transcribed" | "cell_completed" | "cell_error"
};

```

| `msg.event` | Các trường dữ liệu chính |
| --- | --- |
| `init` | `report_id`, `cells: CellResponse[]` *(không có `timestamp`)* |
| `cell_status` | `report_id`, `timestamp`, `cell_id`, `status: "RUNNING"`, `strategy_name?` |
| `cell_transcribed` | `report_id`, `timestamp`, `cell_id`, `transcript_preview` *(chỉ 200 ký tự đầu, khi audio vừa STT xong)* |
| `cell_completed` | `report_id`, `timestamp`, `cell_id`, `status: "DONE"`, `max_severity`, `cache_hit`, `cost_usd` *(number)*, `result_payload` |
| `cell_error` | `report_id`, `timestamp`, `cell_id`, `status: "ERROR"`, `error_message`

 |

---

## 6. Lưu ý thực tế khi code Frontend

* **Kiểu số `Decimal`:** `budget_limit_usd`, `budget_used_usd` và `cost_usd` trong REST JSON trả về dưới dạng **chuỗi** (riêng trong SSE `cell_completed`, `cost_usd` là float); hãy ép `Number(...)` trước khi tính toán hoặc format tiền.
* **Hybrid Text (`>= 5.000` ký tự):** `cell.content_text` lúc này chỉ chứa 500 ký tự đầu kèm hậu tố `\n...[Văn bản dài lưu trên Object Storage]`; kiểm tra `cell.storage_uri && cell.input_type === "TEXT"` để tự gọi `GET /cells/{cell_id}/full-content` khi mở xem/chỉnh sửa.
* **Upload Audio:** không tự chạy STT khi upload; FE cần cho user bấm **Run** (hoặc tự động gọi `/cells/{id}/run` sau khi nhận `201`) để trích lời thoại và kiểm duyệt.
* **Cache SHA-256 & Ngân sách:** chạy lại nội dung giống hệt cùng `context_type`, `strategy`, `model`, `prompt_version`, `policy_version` với `force_rerun: false` sẽ trả `cache_hit: true` và `cost_usd = 0`; bật `force_rerun: true` khi muốn gọi LLM lại trực tiếp.
* **Export PDF:** `format=pdf` ép ASCII nên ký tự tiếng Việt có dấu sẽ bị thay bằng `?`; nên ưu tiên nút tải `CSV` hoặc `JSON` làm mặc định cho nội dung tiếng Việt.
* **Phân quyền `GET /reports`:** hiện chỉ trả về báo cáo do chính user đang đăng nhập tạo, kể cả tài khoản `ADMIN`.
* **Validate khoảng trắng ở FE:** `POST /reports` chỉ validate `min_length=1` trước khi `strip()`, nên hãy `.trim()` và chặn chuỗi rỗng ở client cho `title`, `full_name`, `content_text` (cả khi `PATCH /cells/{id}`).



Bạn có muốn mình tạo luôn file TypeScript types (`api.types.ts`) hoặc `axios`/API client wrapper khớp với spec này không?