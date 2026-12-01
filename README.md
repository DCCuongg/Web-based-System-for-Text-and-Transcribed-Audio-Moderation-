# Hệ Thống Kiểm Duyệt Nội Dung Văn Bản & Âm Thanh Trực Tuyến (AI Content Moderation System)

Hệ thống ứng dụng trí tuệ nhân tạo (LLM & Speech-to-Text) nhằm tự động hóa quy trình thẩm định, phân loại và cảnh báo rủi ro pháp lý cho nội dung văn bản và lời thoại âm thanh dựa trên hệ thống pháp luật Việt Nam (Luật An ninh mạng 2018, Nghị định 15/2020/NĐ-CP, Nghị định 147/2024/NĐ-CP, Luật Quảng cáo 2012, Bộ luật Hình sự 2015).

---

## 1. Bộ Câu Hỏi Kiến Trúc Cốt Lõi

Tài liệu thiết kế này tập trung giải quyết 6 bài toán kỹ thuật xuyên suốt vòng đời sản phẩm:

1. **Phân tách kiến trúc:** Làm thế nào để tách biệt hoàn toàn logic nghiên cứu Prompt và điều luật khỏi mã nguồn Web, cho phép thay đổi thuật toán AI mà không làm gián đoạn dịch vụ?
2. **Kiểm soát đầu ra AI:** Làm sao ràng buộc mô hình ngôn ngữ lớn (LLM) luôn trả về cấu trúc dữ liệu chuẩn xác và không tự mâu thuẫn giữa các trường phân tích?
3. **Lưu trữ dữ liệu lai (Hybrid Storage):** Với mô hình **1 Báo cáo chứa nhiều Ô văn bản (Cells)**, nên thiết kế cơ sở dữ liệu như thế nào để vừa đảm bảo tính toàn vẹn ACID, vừa lưu trữ hiệu quả văn bản dài và kết quả giải thích mở rộng?
4. **Chiến lược Lưu trữ hay Chạy lại (Persist vs. Re-evaluate):** Nên lưu cố định kết quả vào cơ sở dữ liệu hay gọi lại AI mỗi lần mở báo cáo? Làm sao tránh lãng phí chi phí API khi nội dung không thay đổi?
5. **Xử lý bất đồng bộ:** Khi người dùng kích hoạt kiểm duyệt đồng loạt nhiều ô văn bản dài hoặc tệp âm thanh, hệ thống vận hành thế nào để không gây treo (timeout) giao diện?
6. **Đánh giá khoa học:** Dựa vào bộ thước đo định lượng nào để chứng minh hiệu quả của từng phương pháp Prompting (*Zero-shot*, *Few-shot*, *Chain-of-Thought*) thay vì đánh giá cảm tính?

---

## 2. Tư Duy & Quyết Định Kiến Trúc Hiện Tại (Current State)

Hệ thống được xây dựng theo hướng **lấy lõi nghiệp vụ làm trung tâm (Domain-Centric)**, giải quyết triệt để sự phụ thuộc giữa nghiên cứu AI và phát triển ứng dụng Web:

### Kiến trúc Monorepo tách lớp độc lập
* **Bài toán:** Nếu viết trực tiếp mã gọi API của OpenAI/Gemini và các điều luật vào trong Web Backend, mỗi lần tinh chỉnh Prompt đều phải sửa đổi máy chủ API, dễ gây lỗi dây chuyền và không thể chạy đánh giá hàng loạt độc lập.
* **Giải pháp:** Đóng gói toàn bộ logic lõi thành thư viện Python cài đặt cục bộ (`moderation_core`), tách biệt hoàn toàn với không gian thực nghiệm (`benchmarks`) và ứng dụng Web (`apps/api`, `apps/web`). Nhờ đó, lõi AI có thể được kiểm thử và nâng cấp độc lập trước khi tích hợp.

### Chuẩn hóa Pháp lý thành Dữ liệu (Policy-as-Code)
* **Bài toán:** Hệ thống văn bản quy phạm pháp luật Việt Nam rất dài và có ranh giới tinh tế; việc đưa nguyên văn điều luật vào Prompt gây tốn token và làm giảm độ tập trung của mô hình.
* **Giải pháp:** Các quy định pháp luật được trích xuất và hệ thống hóa thành từ điển chuẩn (`CYBER_POLICY_REGISTRY`), phân tách rạch ròi 3 cấp độ: An toàn (`SAFE`), Vi phạm Hành chính (`ADMINISTRATIVE`) và Tội phạm Hình sự (`CRIMINAL`) kèm căn cứ điều khoản cụ thể. AI đối chiếu nội dung đầu vào với bộ khung nhãn cố định này thay vì tự suy diễn luật.

### Mẫu thiết kế Strategy cho các phương pháp Prompting
* **Bài toán:** Hệ thống cần đối sánh nhiều kỹ thuật đặt câu hỏi cho AI (*Zero-shot*, *Few-shot*, *Chain-of-Thought*), nhưng việc rẽ nhánh bằng `if-else` sẽ làm mã nguồn cồng kềnh và khó mở rộng.
* **Giải pháp:** Áp dụng **Strategy Pattern** thông qua lớp trừu tượng `BasePromptStrategy`. Mỗi phương pháp Prompt được đóng gói thành một lớp độc lập, cho phép `ModerationEngine` hoán đổi chiến lược đánh giá linh hoạt thông qua cấu hình.

### Ép kiểu đầu ra & Hậu kiểm tất định (Contract-First Output)
* **Bài toán:** LLM thường phản hồi bằng văn xuôi tự do hoặc tự mâu thuẫn logic (ví dụ: liệt kê hành vi vi phạm nghiêm trọng ở phần chi tiết nhưng lại gắn nhãn tổng thể là an toàn).
* **Giải pháp:** Khóa chặt định dạng đầu ra bằng chế độ `json_object` kết hợp Pydantic Schema (`ModerationResult`). Đồng thời, `ModerationEngine` bổ sung lớp hậu kiểm bằng mã thuần để tự động đồng bộ mức độ vi phạm cao nhất (`max_severity`) nếu danh sách lỗi không rỗng, đi kèm cơ chế tự động thử lại (retry) khi đường truyền gián đoạn.

### Trừu tượng hóa tầng chuyển đổi Giọng nói thành Văn bản (Hybrid STT)
* **Bài toán:** Dữ liệu kiểm duyệt bao gồm cả văn bản thuần và lời thoại từ tệp ghi âm, đòi hỏi sự linh hoạt giữa tốc độ của API đám mây và tính bảo mật/tiết kiệm chi phí khi chạy cục bộ.
* **Giải pháp:** Lớp `SpeechToTextService` cung cấp giao diện thống nhất cho cả hai chế độ: gọi OpenAI Whisper API hoặc chạy mô hình `faster-whisper` lượng tử hóa (`int8`) trên phần cứng cục bộ. Văn bản sau phiên âm được chuẩn hóa về chung một cấu trúc `ContentPayload`.

---

## 3. Tư Duy Nâng Cấp Sản Phẩm & Lưu Trữ Thông Minh (Target Architecture)

Để vận hành ổn định cho kịch bản thực tế — **Người dùng quản lý nhiều Báo cáo (Reports), mỗi Báo cáo gồm nhiều Ô văn bản/âm thanh (Cells), thực thi từng ô và xem phân tích giải thích chi tiết bên dưới** — hệ thống áp dụng các quyết định kiến trúc sau:

### Kiến trúc Lưu trữ Lai: PostgreSQL (ACID) + JSONB + Object Storage
* **Bài toán:** Một báo cáo có thể chứa nhiều đoạn văn bản dài (kịch bản video, bản chép lời audio) và kết quả AI trả về có phần giải thích (`reasoning`) co giãn linh hoạt theo số lỗi phát hiện. Lưu toàn bộ văn bản khổng lồ trực tiếp vào bảng quan hệ chính sẽ làm phình cơ sở dữ liệu và giảm hiệu năng truy vấn.
* **Giải pháp:** Kết hợp 3 tầng lưu trữ đúng thế mạnh của từng công cụ:
  * **PostgreSQL (Đảm bảo tính ACID):** Quản lý cấu trúc quan hệ chặt chẽ giữa `Users -> Reports -> EvaluationCells` (mỗi ô là một bản ghi độc lập có `order_index` để thêm, xóa hoặc chạy lại từng ô riêng lẻ).
  * **Kiểu dữ liệu `JSONB` cho kết quả phân tích:** Kết quả từ LLM có thể mở rộng nhiều dòng giải thích, trích dẫn luật và danh sách câu vi phạm. Cột `JSONB` lưu trữ dưới dạng nhị phân đã phân tích cú pháp, cho phép lưu trữ linh hoạt mọi cấu trúc JSON mở rộng mà không cần sửa đổi cấu trúc bảng (migration), đồng thời hỗ trợ đánh chỉ mục (GIN Index) để truy vấn nhanh các báo cáo có dấu hiệu vi phạm.
  * **Object Storage (MinIO / S3) cho văn bản siêu dài & Audio:** Các ô văn bản ngắn (< 5.000 ký tự) được lưu trực tiếp vào cột `TEXT` của PostgreSQL (tận dụng cơ chế nén tự động TOAST). Với văn bản dài hàng chục trang hoặc tệp ghi âm gốc, hệ thống lưu trữ trên MinIO/S3 và chỉ lưu đường dẫn (`storage_uri`) kèm đoạn xem trước (`preview_text`) trong PostgreSQL.

### Lưu cố định Kết quả kèm Bộ nhớ đệm Băm nội dung (Persist + SHA-256 Caching)
* **Bài toán:** Nếu đánh giá lại mỗi lần mở báo cáo sẽ gây lãng phí chi phí API, tăng độ trễ tải trang và làm thay đổi nội dung giải thích giữa các lần xem. Ngược lại, nếu chỉ lưu tĩnh kết quả thì dữ liệu sẽ bị lỗi thời khi người dùng chỉnh sửa nội dung ô hoặc đổi chiến lược Prompt.
* **Giải pháp:** Hệ thống **lưu vĩnh viễn kết quả vào PostgreSQL** để người dùng mở lại báo cáo tức thì và phục vụ xuất tệp báo cáo. Song song đó, áp dụng cơ chế **Content-Addressable Caching**: tạo mã băm `SHA-256` từ tổ hợp `(nội_dung_văn_bản + chiến_lược_prompt + phiên_bản_bộ_luật)`. Khi người dùng bấm "Chạy", Backend đối chiếu mã băm trong bảng `evaluation_cache`: nếu trùng khớp thì trả về kết quả ngay lập tức mà không tốn chi phí gọi LLM; chỉ khi văn bản thay đổi hoặc đổi chiến lược Prompt thì hệ thống mới gọi AI và cập nhật phiên bản mới.

### Xử lý Bất đồng bộ theo từng Ô (Async Queue & Realtime Streaming)
* **Bài toán:** Khi chạy đồng loạt nhiều ô văn bản dài bằng *Chain-of-Thought*, tổng thời gian xử lý có thể kéo dài 30–50 giây, gây lỗi ngắt kết nối (HTTP Timeout) trên trình duyệt.
* **Giải pháp:** Sử dụng **Celery + Redis** để đẩy tác vụ phân tích từng ô xuống các Worker chạy song song dưới nền. API lập tức phản hồi trạng thái `202 Accepted`, trong khi giao diện React lắng nghe tiến độ qua **Server-Sent Events (SSE)** để cập nhật kết quả từng ô ngay khi hoàn tất.

### Triển khai & Phòng vệ Vận hành (Smart Deployment)
* Đóng gói toàn bộ dịch vụ (`web`, `api`, `worker`, `db`, `redis`, `minio`) qua **Docker Compose** để đảm bảo tính nhất quán giữa môi trường phát triển và sản phẩm.
* Tích hợp cơ chế **Model Fallback** (tự động chuyển sang Gemini Flash nếu OpenAI quá tải), giới hạn tần suất gọi API (Rate Limiting) và bộ lọc che mờ thông tin định danh cá nhân (PII Masking) trước khi gửi dữ liệu ra bên ngoài.

---

## 4. Kế Hoạch Triển Khai Toàn Diện Dự Án

### Giai đoạn 1: Chuẩn hóa Lõi & Kiểm thử Phương pháp Prompt (`moderation_core` & `benchmarks`)
* **Hoàn thiện thư viện lõi:** Đồng bộ đa nhà cung cấp LLM (OpenAI & Gemini), bổ sung thống kê lượng token tiêu thụ (`prompt_tokens`, `completion_tokens`) vào `ModerationResult` để đo lường chi phí.
* **Khung kiểm thử đánh giá Prompt (Prompt Evaluation Framework):**
  * Mở rộng tập dữ liệu chuẩn (`ground_truth.json`) lên **200–300 mẫu** phủ đều 11 nhóm cờ vi phạm, bổ sung các **mẫu biên khó (Hard Negatives)** (ví dụ: trích dẫn tin giả để đính chính, khen ngợi cảm tính cá nhân so với quảng cáo thương mại).
  * Chạy thực nghiệm đối chứng qua `run_benchmark.py` để so sánh `zero_shot`, `few_shot` và `cot` trên 4 thước đo:
    1. *Độ chính xác phân loại (Accuracy & Macro F1-Score):* Đo trên cả 2 tầng (Phát hiện vi phạm nhị phân và Phân loại chi tiết 11 nhóm điều luật).
    2. *Tỷ lệ báo động nhầm (False Positive Rate - FPR):* Đo tỷ lệ nhận diện nhầm các nội dung phản biện hợp pháp.
    3. *Hiệu năng & Chi phí (Latency P50/P95 & Token Cost):* Đo độ trễ phản hồi và chi phí trung bình trên 1.000 lượt kiểm duyệt.
    4. *Chất lượng phiên âm (WER - Word Error Rate):* Đánh giá sai số nhận diện giọng nói tiếng Việt trên tập dữ liệu âm thanh thực tế.

### Giai đoạn 2: Xây dựng Backend & Cơ sở dữ liệu (`apps/api` - Python)
Sử dụng **FastAPI + SQLAlchemy (Async) + PostgreSQL + Celery + Redis + MinIO**.

| Bảng dữ liệu | Chức năng | Các trường dữ liệu chính |
| :--- | :--- | :--- |
| **`reports`** | Quản lý phiên làm việc / báo cáo kiểm duyệt | `id` (UUID), `user_id`, `title`, `default_strategy`, `created_at`, `updated_at` |
| **`evaluation_cells`** | Lưu từng ô văn bản hoặc audio trong báo cáo | `id` (UUID), `report_id` (FK), `order_index`, `input_type` (`TEXT`/`AUDIO`), `content_text` (`TEXT`), `storage_uri` (`VARCHAR`), `content_hash` (`SHA-256`), `status` (`IDLE`/`RUNNING`/`DONE`/`ERROR`), `result_payload` (`JSONB`) |
| **`evaluation_cache`** | Bộ nhớ đệm tránh gọi lại LLM cho nội dung trùng | `cache_key` (PK: `hash(text + strategy + policy_ver)`), `result_payload` (`JSONB`), `model_used`, `hit_count`, `created_at` |

### Giai đoạn 3: Xây dựng Giao diện Người dùng (`apps/web` - React + TypeScript)
Thiết kế theo mô hình **Interactive Evaluation Notebook**:
* **Quản lý Báo cáo:** Thanh điều hướng quản lý danh sách báo cáo, chọn chiến lược Prompt mặc định, kích hoạt chạy toàn bộ các ô và xuất báo cáo tổng hợp (PDF/CSV).
* **Ô Kiểm duyệt (Evaluation Cell):**
  * *Khối nhập liệu:* Nhập văn bản trực tiếp (tự động đếm ký tự và chuyển sang lưu trữ tệp lớn khi vượt ngưỡng) hoặc tải lên tệp âm thanh (`.mp3`, `.wav`) để tự động phiên âm.
  * *Khối kết quả trực quan:* Hiển thị trạng thái màu sắc theo mức độ rủi ro (`SAFE` - Xanh lá, `ADMINISTRATIVE` - Vàng cam, `CRIMINAL` - Đỏ), tô sáng trực tiếp các cụm từ vi phạm (`flagged_snippets`) trên văn bản gốc, kèm thẻ căn cứ pháp luật (`legal_reference`) và khung giải thích suy luận từng bước (`reasoning`).

---

## 5. Cấu Trúc Thư Mục Dự Án

```text
ai-moderation-system/
├── packages/
│   └── moderation_core/           # THƯ VIỆN LÕI (Rule Engine & Prompt Strategies)
│       ├── pyproject.toml         # Cấu hình đóng gói thư viện cục bộ
│       └── moderation_core/
│           ├── __init__.py
│           ├── schemas.py         # Pydantic models (Input/Output JSON Schema)
│           ├── policies/          # Bộ quy chuẩn pháp luật Việt Nam
│           │   ├── advertising.py
│           │   ├── age_rating.py
│           │   └── cyber_laws.py
│           ├── strategies/        # Strategy Pattern cho các kỹ thuật Prompting
│           │   ├── base.py
│           │   ├── zero_shot.py
│           │   ├── few_shot.py
│           │   └── cot.py
│           ├── engine.py          # Điều phối gọi LLM API, retry & hậu kiểm JSON
│           └── stt.py             # Module Speech-to-Text (Whisper API / Local)
│
├── benchmarks/                    # KHÔNG GIAN NGHIÊN CỨU & KIỂM THỬ ĐỘC LẬP
│   ├── datasets/                  # Tập dữ liệu chuẩn (Văn bản & Audio)
│   │   ├── raw_audio/
│   │   └── ground_truth.json
│   ├── run_benchmark.py           # Script thực nghiệm đo F1, Token, Latency, WER
│   └── reports/                   # Kết quả CSV/JSON phục vụ phân tích biểu đồ
│
├── apps/
│   ├── api/                       # WEB BACKEND (FastAPI, PostgreSQL, Celery, MinIO)
│   └── web/                       # WEB FRONTEND (React, TypeScript, Tailwind CSS)
│
├── POLICY.md                      # Tài liệu tham chiếu chi tiết các điều khoản pháp luật
├── .env.example                   # Mẫu cấu hình biến môi trường
└── README.md                      # Tài liệu kiến trúc & hướng dẫn triển khai
```

---

## 6. Hướng Dẫn Cài Đặt & Vận Hành

### Bước 1: Cấu hình biến môi trường
Sao chép tệp `.env.example` thành `.env` và điền các khóa API cần thiết:

```bash
cp .env.example .env
```

Nội dung tệp `.env`:
```env
# AI Provider API Keys
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here

# Database & Object Storage (Production / Web App)
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/moderation_db
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin

# Celery & Redis
REDIS_URL=redis://localhost:6379/0

# App Settings
ENVIRONMENT=development
```

### Bước 2: Khởi tạo môi trường Python & cài đặt thư viện lõi

```bash
# 1. Tạo và kích hoạt môi trường ảo
python -m venv .venv

# Trên Linux/macOS:
source .venv/bin/activate
set -a && source .env && set +a
# Trên Windows (PowerShell):
# .venv\Scripts\Activate.ps1

# 2. Cập nhật công cụ đóng gói
pip install --upgrade pip setuptools wheel

# 3. Cài đặt thư viện lõi moderation_core ở chế độ editable (-e)
pip install -e packages/moderation_core

# 4. Cài đặt thư viện phục vụ thực nghiệm & đánh giá (Benchmarking)
pip install pandas scikit-learn jiwer tiktoken matplotlib

# 5. Cài đặt thư viện cho Web Backend API
pip install fastapi uvicorn sqlalchemy asyncpg celery redis minio python-multipart
```

### Bước 3: Chạy kiểm thử đánh giá chiến lược Prompt (Benchmark)

Sử dụng công cụ dòng lệnh `run_benchmark.py` để đánh giá hiệu năng của từng chiến lược Prompt trên tập dữ liệu chuẩn:

```bash
# Chạy thực nghiệm với chiến lược Chain-of-Thought (CoT)
python benchmarks/run_benchmark.py --strategy cot --model gpt-4o-mini

# Đối chứng với chiến lược Few-shot và Zero-shot
python benchmarks/run_benchmark.py --strategy few_shot --model gpt-4o-mini
python benchmarks/run_benchmark.py --strategy zero_shot --model gpt-4o-mini
```

Kết quả đo lường chi tiết từng mẫu (`.csv`) và báo cáo tổng hợp chỉ số F1-Score, độ trễ trung bình (`.json`) sẽ được xuất tự động vào thư mục `benchmarks/reports/`.