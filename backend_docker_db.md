# HANDOFF — Hướng Dẫn Triển Khai, Vận Hành & Kiểm Thử Backend (Giai Đoạn 2)

Tài liệu này hướng dẫn chi tiết cách khởi tạo cơ sở dữ liệu PostgreSQL (kèm `pgcrypto` và dữ liệu mẫu), vận hành Web Backend (`apps/api` + Celery Worker) theo **3 phương án thực tế**, và kiểm thử toàn bộ luồng nghiệp vụ Giai đoạn 2.

---

## 1. Tổng Quan Kiến Trúc & Các Phương Án Vận Hành Backend

Ở **Giai đoạn 2**, hệ thống Backend bao gồm 5 dịch vụ phối hợp:
1. **`db` (PostgreSQL 16 + `pgcrypto`):** Lưu trữ `users`, `reports`, `evaluation_cells` (`JSONB`) và `evaluation_cache` (`SHA-256`), tự động băm mật khẩu `bcrypt` và cộng dồn chi phí `budget_used_usd` qua Trigger.
2. **`redis` (Redis 7):** Hàng đợi tác vụ (Celery Broker), đếm giới hạn tần suất (Rate Limiting) và kênh Pub/Sub cho **Server-Sent Events (SSE)**.
3. **`minio` & `minio-init` (MinIO S3):** Lưu trữ tệp âm thanh gốc (`.mp3`, `.wav`, `.m4a`...) và văn bản siêu dài ($\ge 5.000$ ký tự).
4. **`api` (FastAPI + Uvicorn):** Cung cấp REST API, xác thực JWT, upload tệp, xuất báo cáo (`CSV`/`JSON`/`PDF`) và luồng SSE thời gian thực.
5. **`worker` (Celery Worker):** Thực thi bất đồng bộ phiên âm giọng nói (STT) và thẩm định pháp lý qua `moderation_core`.

### Bảng so sánh 3 cách chạy Backend

| Phương án | Cách thức vận hành | Khi nào nên sử dụng? |
| :--- | :--- | :--- |
| **Cách 1: Full Docker Compose** (`docker-compose.yml`) | Chạy **100% toàn bộ dịch vụ** (`db`, `redis`, `minio`, `api`, `worker`) trong container Docker. | Demo sản phẩm, kiểm thử tích hợp đầu-cuối (E2E), triển khai server hoặc không muốn cài Python/venv trên máy. |
| **Cách 2: Hybrid Dev** (`docker-compose.dev.yml` + `.venv`) | Chạy hạ tầng (`db`, `redis`, `minio`) bằng Docker; chạy `uvicorn` và `celery` trực tiếp từ Python `.venv` với `--reload`. | **Khuyên dùng khi đang lập trình Backend:** Sửa code tự reload sau 0.5s, dễ đặt breakpoint debug và tận dụng CPU/GPU cục bộ cho STT. |
| **Cách 3: Build & Chạy DB Docker Độc Lập** (`apps/api/db/Dockerfile`) | Build riêng Docker image `moderation_postgres_db:16-alpine` có sẵn script SQL khởi tạo và seed data. | Tích hợp CI/CD, chia sẻ image DB đã nạp sẵn dữ liệu mẫu hoặc chạy kiểm thử độc lập từng thành phần. |

---

## 2. Chuẩn Bị Biến Môi Trường (`.env`)

Tại thư mục gốc dự án, tạo tệp `.env` từ `.env.example` (nếu chưa có) và chuyển định dạng xuống dòng sang `LF` để tránh lỗi trên Git Bash / Docker:

```bash
cp -n .env.example .env
sed -i 's/\r$//' .env
```

Kiểm tra các thông số quan trọng trong `.env`:

```env
# 1. Khóa API AI (Điền ít nhất 1 khóa)
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxx
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxx
# OPENAI_BASE_URL=http://localhost:20128/v1   # Bỏ comment nếu dùng 9Router cục bộ

# 2. Cấu hình mô hình & STT
DEFAULT_MODERATION_MODEL=gpt-4o-mini
FALLBACK_MODERATION_MODEL=gemini-2.5-flash
STT_MODE=api
STT_MODEL_SIZE=base

# 3. Kết nối Hạ tầng (Dùng cho Cách 2 - Hybrid Dev; Cách 1 tự ghi đè hostname nội bộ Docker)
DATABASE_URL=postgresql+asyncpg://mod_user:mod_password@localhost:5432/moderation_db
REDIS_URL=redis://localhost:6379/0
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=moderation-assets
MINIO_SECURE=false

# 4. Bảo mật & Vận hành
JWT_SECRET_KEY=change-this-super-secret-jwt-key-in-production-2026
RATE_LIMIT_PER_MINUTE=30
PII_MASKING_ENABLED=false
HYBRID_TEXT_THRESHOLD=5000
ENVIRONMENT=development
```

> **Lưu ý đặc biệt nếu dùng `OPENAI_BASE_URL=http://localhost:20128/v1` (9Router trên máy thật) với Cách 1 (Full Docker):**
> Bên trong container Docker, `localhost` trỏ vào chính container đó chứ không phải máy Windows/macOS thật. Hãy đổi thành:
> `OPENAI_BASE_URL=http://host.docker.internal:20128/v1`

---

## 3. Chi Tiết 3 Cách Chạy Backend & Database

### Cách 1: Chạy Toàn Bộ Hệ Thống Bằng Docker (`docker-compose.yml`)

Phương án này tự động build image PostgreSQL (chạy `01_init.sql` & `02_seed.sql`), build image Python Backend (`moderation_core` + `apps/api`), khởi tạo bucket MinIO và bật đồng thời API lẫn Celery Worker.

```bash
# Bước 1: Build và khởi chạy toàn bộ 6 container dưới nền
docker compose up -d --build

# Bước 2: Kiểm tra trạng thái các container (đảm bảo db, redis, minio đều healthy và api, worker đang Up)
docker compose ps

# Bước 3: Kiểm tra kết nối Health Check của FastAPI
curl -s http://localhost:8000/health
```

**Quản lý log và vòng đời ở Cách 1:**
```bash
# Xem log trực tiếp của API và Worker
docker compose logs -f api worker

# Khởi động lại riêng API/Worker sau khi sửa code Python
docker compose up -d --build api worker

# Reset sạch Database và nạp lại seed data từ đầu
docker compose down -v && docker compose up -d --build
```

---

### Cách 2: Chạy Hybrid Dev (Hạ Tầng Docker + Code Python `.venv`)

Phương án này kết hợp `docker-compose.dev.yml` (chỉ chạy DB, Redis, MinIO) với môi trường ảo `.venv` trên máy thật để phát triển nhanh.

#### Bước 2.1: Khởi động hạ tầng Docker (`db`, `redis`, `minio`)
```bash
docker compose -f docker-compose.dev.yml up -d --build
docker compose -f docker-compose.dev.yml ps
```

#### Bước 2.2: Cài đặt thư viện Backend vào `.venv` (chỉ chạy 1 lần đầu)
```bash
export PYTHONIOENCODING=utf-8
source .venv/Scripts/activate      # Trên Linux/macOS dùng: source .venv/bin/activate

pip install -e packages/moderation_core
pip install -r apps/api/requirements.txt
```

#### Bước 2.3: Chạy Unit Test xác nhận tương thích ngược Giai đoạn 1 & 2
```bash
pytest -v
```
*(Kết quả kỳ vọng: toàn bộ test của cả Giai đoạn 1 và Giai đoạn 2 đều `PASSED`).*

#### Bước 2.4: Mở 2 cửa sổ Terminal chạy FastAPI & Celery Worker
* **Terminal 1 — FastAPI Server (Tự động reload khi lưu file):**
  ```bash
  export PYTHONIOENCODING=utf-8
  source .venv/Scripts/activate
  uvicorn apps.api.main:app --host 0.0.0.0 --port 8000 --reload
  ```

* **Terminal 2 — Celery Worker (Xử lý hàng đợi bất đồng bộ):**
  ```bash
  export PYTHONIOENCODING=utf-8
  source .venv/Scripts/activate
  # Trên Windows Git Bash bắt buộc dùng --pool=solo:
  celery -A apps.api.worker.celery_app worker --loglevel=info --pool=solo
  # Trên Linux/macOS có thể dùng đa tiến trình:
  # celery -A apps.api.worker.celery_app worker --loglevel=info --concurrency=4
  ```

---

### Cách 3: Build & Chạy Riêng Docker Image Cơ Sở Dữ Liệu

Nếu bạn chỉ muốn build đóng gói riêng Database PostgreSQL đã tích hợp sẵn extension `pgcrypto`, schema, triggers và 4 tài khoản test:

```bash
# Bước 1: Build image PostgreSQL từ thư mục apps/api/db
docker build -t moderation_postgres_db:16-alpine ./apps/api/db

# Bước 2: Chạy container DB độc lập
docker run -d \
  --name moderation_db_standalone \
  -e POSTGRES_USER=mod_user \
  -e POSTGRES_PASSWORD=mod_password \
  -e POSTGRES_DB=moderation_db \
  -p 5432:5432 \
  moderation_postgres_db:16-alpine

# Bước 3: Kiểm tra danh sách user và mã hóa bcrypt trong DB
docker exec -it moderation_db_standalone psql -U mod_user -d moderation_db -c \
  "SELECT email, role, budget_limit_usd, budget_used_usd, LEFT(password_hash, 7) AS hash_prefix FROM users;"
```

> **Mẹo nạp lại SQL thủ công vào bất kỳ container PostgreSQL nào đang chạy:**
> Sử dụng script tiện ích đã chuẩn bị sẵn tại `scripts/init_db.sh`:
> ```bash
> chmod +x scripts/init_db.sh
> ./scripts/init_db.sh moderation_postgres_dev   # hoặc tên container DB của bạn
> ```

---

## 4. Danh Sách Tài Khoản Test & Dữ Liệu Mẫu (Seed Data)

Khi khởi tạo DB lần đầu, script `apps/api/db/initdb/02_seed.sql` tự động tạo **4 tài khoản** sử dụng hàm `crypt(..., gen_salt('bf', 10))` của PostgreSQL:

| Email đăng nhập | Mật khẩu | Vai trò (`role`) | Hạn mức (`budget_limit_usd`) | Mục đích kiểm thử |
| :--- | :--- | :--- | :--- | :--- |
| **`admin@moderation.vn`** | `Admin@123456` | `ADMIN` | `NULL` (Không giới hạn) | Quản trị toàn hệ thống, xem/sửa quota user khác, không bị rate-limit. |
| **`moderator@moderation.vn`** | `Mod@123456` | `USER` | `$5.0000` | Tài khoản kiểm duyệt chính, có sẵn 1 Báo cáo mẫu gồm 3 ô (`DONE` & `IDLE`). |
| **`reviewer@moderation.vn`** | `User@123456` | `USER` | `$1.0000` | Tài khoản người dùng tiêu chuẩn, có sẵn 1 Báo cáo kiểm thử `few_shot`. |
| **`quota_test@moderation.vn`** | `Quota@123456` | `USER` | `$0.0010` (Đã dùng hết) | Kiểm thử cơ chế chặn lỗi `402 Payment Required` khi chạm trần ngân sách. |

---

## 5. Kịch Bản Kiểm Thử Nhanh Backend (Swagger UI & `curl`)

Sau khi khởi động thành công (theo Cách 1 hoặc Cách 2):

1. **Truy cập tài liệu API tương tác (Swagger UI):**
   Mở trình duyệt tại `http://localhost:8000/docs`.
2. **Truy cập giao diện quản trị lưu trữ MinIO:**
   Mở trình duyệt tại `http://localhost:9001` (đăng nhập `minioadmin` / `minioadmin`, kiểm tra bucket `moderation-assets`).
3. **Kiểm thử luồng đăng nhập & chạy kiểm duyệt bằng `curl`:**

```bash
# 1. Đăng nhập lấy JWT Access Token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "moderator@moderation.vn", "password": "Mod@123456"}' \
  | python -c "import sys, json; print(json.load(sys.stdin)['access_token'])")

echo "Token: ${TOKEN:0:30}..."

# 2. Lấy danh sách báo cáo của user
curl -s http://localhost:8000/api/v1/reports \
  -H "Authorization: Bearer $TOKEN"

# 3. Kích hoạt chạy kiểm duyệt ô IDLE có sẵn (ID: cccccccc-3333-3333-3333-333333333333)
curl -s -X POST http://localhost:8000/api/v1/cells/cccccccc-3333-3333-3333-333333333333/run \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"strategy_name": "cot"}'

# 4. Đợi 3-5 giây và xem chi tiết báo cáo (kết quả JSONB + trigger tự cộng budget_used_usd)
sleep 4
curl -s http://localhost:8000/api/v1/reports/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa \
  -H "Authorization: Bearer $TOKEN"
```

### Danh sách Endpoint chính đã sẵn sàng cho Giai đoạn 3 (Frontend)
* **Xác thực & Quản trị:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `GET /api/v1/admin/users`, `PATCH /api/v1/admin/users/{user_id}`
* **Danh mục Luật & Chiến lược:** `GET /api/v1/policies`
* **Quản lý Báo cáo:** `GET /api/v1/reports`, `POST /api/v1/reports`, `GET /api/v1/reports/{id}`, `PATCH /api/v1/reports/{id}`, `DELETE /api/v1/reports/{id}`
* **Thực thi & Realtime & Xuất tệp:** `POST /api/v1/reports/{id}/run`, `GET /api/v1/reports/{id}/stream` (SSE), `GET /api/v1/reports/{id}/export?format=csv|json|pdf`
* **Quản lý Ô kiểm duyệt:** `POST /api/v1/reports/{id}/cells`, `POST /api/v1/reports/{id}/cells/audio` (Multipart Upload), `PATCH /api/v1/cells/{id}`, `GET /api/v1/cells/{id}/full-content`, `DELETE /api/v1/cells/{id}`, `POST /api/v1/cells/{id}/run`

---

## 6. Khắc Phục Sự Cố Thường Gặp

| Hiện tượng lỗi | Nguyên nhân | Cách khắc phục |
| :--- | :--- | :--- |
| Đăng nhập tài khoản seed báo `401` hoặc bảng `users` trống | Volume Docker PostgreSQL cũ đã tồn tại từ trước nên `docker-entrypoint-initdb.d` bỏ qua bước chạy SQL. | Chạy `docker compose -f docker-compose.dev.yml down -v` rồi `up -d --build`, hoặc chạy `./scripts/init_db.sh`. |
| Cổng `5432`, `6379`, `8000` hoặc `9000` báo `address already in use` | Đang bật đồng thời cả Cách 1 (`docker-compose.yml`) và Cách 2 (`docker-compose.dev.yml` + `uvicorn`). | Tắt cụm đang chạy trước (`docker compose down` hoặc dừng terminal `uvicorn`) trước khi chuyển phương án. |
| Celery Worker trên Windows treo hoặc báo lỗi `ValueError: not enough values to unpack` | Celery mặc định dùng `prefork` không tương thích tiến trình Windows. | Luôn thêm cờ `--pool=solo` khi chạy Celery trực tiếp trên Windows Git Bash. |
| Upload audio hoặc text dài ($\ge 5.000$ ký tự) báo lỗi kết nối MinIO | Service `minio` chưa khởi động xong hoặc sai `MINIO_ENDPOINT`. | Kiểm tra `docker compose ps`; đảm bảo dùng `localhost:9000` khi chạy `.venv` và `minio:9000` khi chạy trong Docker. |