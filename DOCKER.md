# Hướng Dẫn Triển Khai Môi Trường Phát Triển (Dev) Với Docker

Tài liệu này hướng dẫn cách thiết lập môi trường phát triển cho dự án **AI Content Moderation System** theo mô hình **Hybrid Dev (Kết hợp Docker & Local venv)**. Mục tiêu là giúp bạn không cần cài đặt thủ công các dịch vụ hạ tầng (Database, Message Broker, Object Storage) lên máy thật, đồng thời vẫn giữ được tốc độ lặp (iteration) nhanh nhất khi viết code Python, tinh chỉnh Prompt hoặc chạy Benchmark.

---

## 1. Phân Tách Chiến Lược Chạy: Docker vs. Python `venv`

Để tối ưu hiệu suất làm việc trên máy cá nhân, dự án được chia thành 2 nhóm thành phần với cơ chế vận hành khác nhau:

### Nhóm 1: Chạy nhanh bằng Docker (Hạ tầng & Dịch vụ nền)
Đây là các thành phần nặng, khó cài đặt thủ công trên Windows/macOS/Linux, ít thay đổi cấu hình trong quá trình code và cần tính ổn định cao:
* **PostgreSQL (`db`):** Cơ sở dữ liệu chính lưu trữ thông tin báo cáo và kết quả kiểm duyệt (`JSONB`).
* **Redis (`redis`):** Bộ nhớ đệm và hàng đợi trung gian (Broker) cho tác vụ bất đồng bộ.
* **MinIO (`minio`):** Object Storage giả lập chuẩn S3 để lưu trữ tệp âm thanh (`.mp3`, `.wav`) và văn bản siêu dài.
* *(Tùy chọn)* **Web Frontend (`web`):** Có thể chạy qua Docker nếu bạn chỉ tập trung làm Backend/AI mà không muốn cài Node.js lên máy.

### Nhóm 2: Chạy trực tiếp bằng Python `venv` (Nghiên cứu AI & Code Backend)
Đây là các thành phần bạn sẽ sửa đổi mã nguồn liên tục từng phút, cần Debug trực tiếp (đặt breakpoint trên IDE) và tận dụng trực tiếp phần cứng (CPU/GPU):
* **Thư viện lõi & Thực nghiệm (`packages/moderation_core` & `benchmarks`):**
  * Chạy script `run_benchmark.py` trực tiếp bằng `venv` giúp xuất file báo cáo (`.csv`, `.json`) thẳng ra thư mục máy thật mà không cần cấu hình mount volume phức tạp.
  * Khi chạy mô hình Speech-to-Text cục bộ (`faster-whisper`), chạy trực tiếp trên `venv` giúp Python tận dụng tối đa tập lệnh CPU (AVX2) hoặc GPU (CUDA) của máy mà không bị suy giảm hiệu năng qua lớp ảo hóa container.
* **Web Backend & Worker (`apps/api`):**
  * Chạy `uvicorn` và `celery` trực tiếp từ `venv` với cờ `--reload` giúp máy chủ tự động khởi động lại chỉ sau **0.5 giây** mỗi khi bạn lưu file code, nhanh hơn rất nhiều so với việc rebuild Docker image.

---

## 2. Cấu Hình `docker-compose.dev.yml`

Tạo tệp `docker-compose.dev.yml` ở thư mục gốc của dự án để khởi chạy toàn bộ hạ tầng chỉ với một câu lệnh:

```yaml
version: '3.8'

services:
  # 1. Cơ sở dữ liệu PostgreSQL
  db:
    image: postgres:16-alpine
    container_name: moderation_postgres_dev
    restart: unless-stopped
    environment:
      POSTGRES_USER: mod_user
      POSTGRES_PASSWORD: mod_password
      POSTGRES_DB: moderation_db
    ports:
      - "5432:5432"
    volumes:
      - postgres_dev_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U mod_user -d moderation_db"]
      interval: 5s
      timeout: 5s
      retries: 5

  # 2. Redis cho Celery Queue & Cache
  redis:
    image: redis:7-alpine
    container_name: moderation_redis_dev
    restart: unless-stopped
    ports:
      - "6379:6379"
    volumes:
      - redis_dev_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 5

  # 3. MinIO Object Storage (Tương thích S3)
  minio:
    image: minio/minio:latest
    container_name: moderation_minio_dev
    restart: unless-stopped
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    ports:
      - "9000:9000" # Cổng API kết nối từ code Python
      - "9001:9001" # Cổng giao diện quản trị Web UI
    volumes:
      - minio_dev_data:/data

volumes:
  postgres_dev_data:
  redis_dev_data:
  minio_dev_data:
```

---

## 3. Quy Trình Khởi Chạy Môi Trường Dev (Từng Bước)

### Bước 1: Khởi động hạ tầng bằng Docker
Mở terminal tại thư mục gốc dự án và chạy lệnh sau để bật PostgreSQL, Redis và MinIO dưới nền:

```bash
docker compose -f docker-compose.dev.yml up -d
```

**Kiểm tra trạng thái các dịch vụ:**
```bash
docker compose -f docker-compose.dev.yml ps
```
* **Truy cập MinIO Web UI:** Mở trình duyệt tại `http://localhost:9001`, đăng nhập bằng `minioadmin` / `minioadmin` và tạo sẵn một Bucket tên là `moderation-assets`.

### Bước 2: Cấu hình tệp `.env` kết nối tới Docker
Đảm bảo tệp `.env` ở thư mục gốc trỏ đúng về `localhost` (vì các port của Docker đã được ánh xạ ra máy thật):

```env
# AI Provider API Keys
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=AIza...

# Kết nối tới các dịch vụ đang chạy trong Docker
DATABASE_URL=postgresql+asyncpg://mod_user:mod_password@localhost:5432/moderation_db
REDIS_URL=redis://localhost:6379/0
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET_NAME=moderation-assets

ENVIRONMENT=development
```

### Bước 3: Kích hoạt Python `venv` và cài đặt gói cục bộ
Chỉ cần làm bước này **1 lần duy nhất** khi mới tải dự án về:

```bash
# Tạo môi trường ảo
python -m venv .venv

# Kích hoạt môi trường ảo (Linux/macOS)
source .venv/bin/activate
# Hoặc trên Windows (PowerShell):
# .venv\Scripts\Activate.ps1

# Cài đặt thư viện lõi ở chế độ editable (-e) để mọi thay đổi có hiệu lực ngay lập tức
pip install -e packages/moderation_core

# Cài đặt các thư viện cho API, Worker và Benchmark
pip install fastapi uvicorn sqlalchemy asyncpg alembic celery redis minio python-multipart
pip install pandas scikit-learn jiwer tiktoken matplotlib faster-whisper
```

---

## 4. Các Kịch Bản Làm Việc Hằng Ngày

Tùy vào công việc bạn đang làm, hãy chọn luồng chạy tương ứng dưới đây (luôn đảm bảo đã bật Docker ở Bước 1 và kích hoạt `.venv`):

### Kịch bản A: Nghiên cứu Prompt & Chạy Benchmark AI
*Không cần bật API server hay Celery worker. Chỉ chạy thẳng script trên Python `venv`.*

```bash
# Chạy thực nghiệm đánh giá chiến lược Chain-of-Thought
python benchmarks/run_benchmark.py --strategy cot --model gpt-4o-mini
```

### Kịch bản B: Phát triển Web Backend API & Xử lý Bất đồng bộ
Mở **2 cửa sổ Terminal** (đều đã kích hoạt `.venv`):

* **Terminal 1 — Chạy FastAPI Server (Tự động reload khi sửa code):**
  ```bash
  uvicorn apps.api.main:app --host 0.0.0.0 --port 8000 --reload
  ```
  *(Truy cập tài liệu API tương tác tại: `http://localhost:8000/docs`)*

* **Terminal 2 — Chạy Celery Worker (Xử lý hàng đợi kiểm duyệt & STT dưới nền):**
  ```bash
  celery -A apps.api.worker.celery_app worker --loglevel=info
  ```
  *(Lưu ý trên Windows: thêm cờ `--pool=solo` vào cuối lệnh Celery để tránh lỗi đa tiến trình).*

---

## 5. Các Lệnh Quản Lý Docker Thường Dùng

| Mục đích | Câu lệnh |
| :--- | :--- |
| **Tắt các dịch vụ hạ tầng** (vẫn giữ nguyên dữ liệu DB/MinIO) | `docker compose -f docker-compose.dev.yml stop` |
| **Bật lại các dịch vụ đã tắt** | `docker compose -f docker-compose.dev.yml start` |
| **Xem log lỗi của PostgreSQL / Redis / MinIO** | `docker compose -f docker-compose.dev.yml logs -f db` |
| **Xóa sạch dữ liệu để làm mới từ đầu (Reset DB)** | `docker compose -f docker-compose.dev.yml down -v` |