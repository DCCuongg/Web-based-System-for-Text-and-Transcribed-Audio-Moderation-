# HANDOFF — Hướng Dẫn Chạy & Kiểm Thử Giai Đoạn 1 (`moderation_core` & `benchmarks`)

## 1. Môi Trường Chạy: Dùng `.venv` Python hay Docker?

Ở **Giai đoạn 1**, hệ thống **chạy trực tiếp bằng Python `.venv` trên Git Bash (MINGW64)** và **không cần bật Docker**.

| Thành phần | Công cụ chạy ở Giai đoạn 1 | Lý do kỹ thuật |
| --- | --- | --- |
| **`packages/moderation_core`** | Python `.venv` (Local) | Cài ở chế độ editable (`pip install -e`), sửa code Prompt hoặc luật có hiệu lực ngay lập tức mà không phải rebuild container.

 |
| **`benchmarks/run_benchmark.py`** | Python `.venv` (Local) | Xuất thẳng file kết quả `.csv` và `.json` vào `benchmarks/reports/` trên ổ đĩa thật và tận dụng trực tiếp CPU/GPU khi chạy STT.

 |
| **PostgreSQL, Redis, MinIO** | **Chưa sử dụng** | Chỉ khởi chạy qua `docker-compose.dev.yml` khi bước sang **Giai đoạn 2** (xây dựng Web Backend API & Celery Worker).

 |

---

## 2. Điền API Key Vào Đâu & Cách Nạp Vào Hệ Thống

### Bước 2.1: Tạo tệp `.env` ở thư mục gốc dự án

Tại thư mục gốc `Web-based-System-for-Text-and-Transcribed-Audio-Moderation-/`, sao chép tệp mẫu `.env.example` thành `.env`:

```bash
cp .env.example .env

```

Mở tệp `.env` vừa tạo và điền **1 trong 2** (hoặc cả 2) khóa API tùy theo mô hình bạn muốn dùng để benchmark:

```env
# Điền OpenAI key nếu chạy --model gpt-4o-mini / gpt-4o
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxx

# Điền Gemini key nếu chạy --model gemini-2.5-flash / gemini-2.0-flash
GEMINI_API_KEY=AIzaSyxxxxxxxxxxxxxxxxxxxxxxxxx

# Các biến bên dưới giữ nguyên (chỉ dùng ở Giai đoạn 2)
REDIS_URL=redis://localhost:6379/0
ENVIRONMENT=development

```

> **Lưu ý quan trọng:** Thư viện `openai` và `ModerationEngine` đọc API key trực tiếp từ biến môi trường hệ điều hành (`os.environ`). Do đó, trước khi chạy benchmark trên Git Bash, bạn cần nạp tệp `.env` vào phiên terminal (hoặc thêm `load_dotenv()` vào đầu `benchmarks/run_benchmark.py`).

---

## 3. Quy Trình Chạy Từng Bước Trên Git Bash (`.venv`)

Mở **Git Bash (MINGW64)** tại thư mục gốc dự án và thực hiện tuần tự 5 bước sau:

### Bước 1: Thiết lập bảng mã UTF-8 cho terminal Windows

Tránh lỗi `UnicodeEncodeError` khi hiển thị tiếng Việt và thanh tiến trình `tqdm` trên Git Bash:

```bash
export PYTHONIOENCODING=utf-8

```

### Bước 2: Tạo và kích hoạt môi trường ảo `.venv`

Trên Windows Git Bash, tệp kích hoạt nằm trong thư mục `Scripts/` (khác với `bin/` trên Linux):

```bash
# Tạo môi trường ảo (chỉ chạy 1 lần đầu)
python -m venv .venv

# Kích hoạt môi trường ảo trong Git Bash
source .venv/Scripts/activate

```

*(Khi thấy dấu nhắc terminal chuyển thành `(.venv)` ở đầu dòng là kích hoạt thành công).*

### Bước 3: Cài đặt thư viện lõi và các gói phục vụ Benchmark

Cài `moderation_core` ở chế độ editable (`-e`) kèm nhóm phụ thuộc `[dev]` và `python-dotenv`:

```bash
python -m pip install --upgrade pip setuptools wheel
pip install -e "packages/moderation_core[dev]" python-dotenv

```

*(Nếu chạy STT cục bộ trên máy không cần gọi API Whisper, cài thêm: `pip install -e "packages/moderation_core[stt]"`).*

### Bước 4: Chạy Unit Test ngoại tuyến (0 tốn phí API)

Kiểm tra nhanh toàn bộ 11 nhóm luật, 3 chiến lược Prompt (`v1.0`), cấu trúc dataset 36 mẫu và logic hậu kiểm tất định trước khi gọi LLM thật:

```bash
pytest -v

```

Kết quả kỳ vọng: `4 passed` màu xanh lá.

### Bước 5: Nạp `.env` và chạy thực nghiệm Benchmark

Nạp biến môi trường từ `.env` vào phiên Git Bash hiện tại, sau đó chạy `run_benchmark.py`:

```bash
# Nạp toàn bộ biến từ .env vào shell hiện tại
set -a && source .env && set +a

# Phương án A: Chạy đối chứng cả 3 chiến lược (zero_shot, few_shot, cot) với OpenAI
python benchmarks/run_benchmark.py --strategy all --model gpt-4o-mini

# Phương án B: Chạy đối chứng cả 3 chiến lược với Google Gemini Flash
python benchmarks/run_benchmark.py --strategy all --model gemini-2.5-flash

# Phương án C: Chỉ chạy riêng chiến lược Chain-of-Thought (CoT)
python benchmarks/run_benchmark.py --strategy cot --model gpt-4o-mini

```

*(Mẹo để không phải chạy lại lệnh `source .env` mỗi lần mở terminal mới: thêm 2 dòng `from dotenv import load_dotenv` và `load_dotenv()` ngay đầu tệp `benchmarks/run_benchmark.py`).*

---

## 4. Đọc Kết Quả & Mở Rộng Sau Giai Đoạn 1

* **Vị trí xuất báo cáo:** Sau khi chạy xong, kiểm tra thư mục `benchmarks/reports/`:


* `benchmark_<strategy>_<timestamp>.csv`: Chi tiết từng mẫu (`expected_category`, `pred_category`, `is_correct_category`, `latency_ms`, `prompt_tokens`, `completion_tokens`, `cost_usd`).


* `summary_<strategy>_<timestamp>.json`: Tổng hợp `binary_macro_f1`, `category_macro_f1`, `overall_fpr`, `hard_negative_fpr`, độ trễ $P_{50}/P_{95}$ và chi phí ước tính trên 1.000 lượt kiểm duyệt.




* **Cách thêm Dataset thực tế mới:** Lưu tệp JSON mới theo đúng định dạng của `benchmarks/datasets/ground_truth.json` (ví dụ `benchmarks/datasets/real_social_v1.json`) và truyền cờ `--dataset`:
```bash
python benchmarks/run_benchmark.py --strategy all --model gpt-4o-mini --dataset benchmarks/datasets/real_social_v1.json

```


* **Cách thêm phiên bản Prompt mới (`v2.0`):** Tạo lớp mới kế thừa `BasePromptStrategy` trong `packages/moderation_core/moderation_core/strategies/`, ghi đè thuộc tính `prompt_version` trả về `"v2.0"`, sau đó đăng ký tên chiến lược vào từ điển `STRATEGY_REGISTRY` tại `strategies/__init__.py` để `run_benchmark.py` nhận diện tự động.

---

## 5. Khắc Phục Nhanh Lỗi Thường Gặp Trên Git Bash

| Hiện tượng lỗi | Nguyên nhân | Cách xử lý |
| --- | --- | --- |
| `bash: .venv/bin/activate: No such file or directory` | Dùng nhầm đường dẫn Linux trên Windows Git Bash. | Đổi thành `source .venv/Scripts/activate`. |
| `ValueError: Thiếu biến môi trường GEMINI_API_KEY` hoặc lỗi auth OpenAI | Đã điền key vào `.env` nhưng chưa nạp vào phiên Git Bash. | Chạy `set -a && source .env && set +a` trước khi chạy Python. |
| `source .env` báo lỗi `\r': command not found` | Tệp `.env` được lưu theo định dạng xuống dòng Windows (`CRLF`). | Chạy `sed -i 's/\r$//' .env` trên Git Bash để chuyển về `LF`. |
| `ModuleNotFoundError: No module named 'moderation_core'` | Chưa kích hoạt `.venv` hoặc chưa cài editable package. | Chạy `source .venv/Scripts/activate` rồi `pip install -e "packages/moderation_core[dev]"`. |