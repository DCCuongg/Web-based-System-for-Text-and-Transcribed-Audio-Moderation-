# Web-based-System-for-Text-and-Transcribed-Audio-Moderation-
# Cài đặt môi trường và cấu hình kiến trúc thư mục.

## Kiến trúc thư mục
```
ai-moderation-system/
├── packages/
│   └── moderation_core/           # THƯ VIỆN LÕI (Nghiên cứu Prompt & Rule Engine)
│       ├── pyproject.toml         # Định nghĩa package (pip install -e .)
│       └── moderation_core/
│           ├── __init__.py
│           ├── schemas.py         # Pydantic models (Input/Output JSON Schema)
│           ├── policies/          # Bộ luật chuẩn hóa (Luật Quảng cáo, 16/18+, Toxic)
│           │   ├── advertising.py
│           │   └── age_rating.py
│           ├── strategies/        # Strategy Pattern cho các phương pháp ngữ cảnh
│           │   ├── base.py
│           │   ├── zero_shot.py
│           │   ├── few_shot.py
│           │   └── cot.py
│           ├── engine.py          # Class điều phối gọi LLM API + validate JSON
│           └── stt.py             # Module Speech-to-Text (Whisper API / local)
│
├── benchmarks/                    # KHÔNG GIAN NGHIÊN CỨU & KIỂM THỬ ĐỘC LẬP
│   ├── datasets/                  # 200-300 mẫu văn bản và audio kiểm thử
│   │   ├── raw_audio/
│   │   └── ground_truth.json
│   ├── run_benchmark.py           # CLI script chạy đo F1, Token, Latency, WER
│   └── reports/                   # Xuất kết quả CSV/JSON phục vụ vẽ biểu đồ báo cáo
│
├── apps/
│   ├── api/                       # WEB BACKEND (Tích hợp ở Tháng 11)
│   └── web/                       # WEB FRONTEND (Tích hợp ở Tháng 12)
```

Cài đặt cấu trúc thư mục bằng lệnh:
```
# Tạo cấu trúc thư mục
mkdir -p packages/moderation_core/moderation_core/policies \
         packages/moderation_core/moderation_core/strategies \
         benchmarks/datasets/raw_audio \
         benchmarks/reports \
         apps/api/workers \
         apps/api/routers

# Tạo các file Python rỗng ban đầu
touch packages/moderation_core/pyproject.toml \
      packages/moderation_core/moderation_core/__init__.py \
      packages/moderation_core/moderation_core/schemas.py \
      packages/moderation_core/moderation_core/policies/__init__.py \
      packages/moderation_core/moderation_core/policies/advertising.py \
      packages/moderation_core/moderation_core/policies/age_rating.py \
      packages/moderation_core/moderation_core/strategies/__init__.py \
      packages/moderation_core/moderation_core/strategies/base.py \
      packages/moderation_core/moderation_core/strategies/zero_shot.py \
      packages/moderation_core/moderation_core/strategies/few_shot.py \
      packages/moderation_core/moderation_core/strategies/cot.py \
      packages/moderation_core/moderation_core/engine.py \
      packages/moderation_core/moderation_core/stt.py \
      benchmarks/run_benchmark.py \
      benchmarks/datasets/ground_truth.json \
      apps/api/main.py \
      apps/api/routers/upload.py \
      apps/api/routers/moderation.py
```
## Cấu hình môi trường

tạo env theo mẩu .env.example:
```
# AI Provider API Keys
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here

# Celery & Redis
REDIS_URL=redis://localhost:6379/0

# App Settings
ENVIRONMENT=development
```

Cài đặt môi trường Python & liên kết Local Package
```
# 1. Khởi tạo và kích hoạt virtual environment
python -m venv .venv

# Trên Linux/macOS:
source .venv/bin/activate
# Trên Windows (cmd/powershell):
# .venv\Scripts\activate

# 2. Cập nhật pip & build tools
pip install --upgrade pip setuptools wheel

# 3. Cài đặt moderation_core ở chế độ editable (-e)
pip install -e packages/moderation_core

# 4. Cài dependencies cho Benchmarking (F1, token, WER)
pip install pandas scikit-learn jiwer tiktoken matplotlib

# 5. Cài dependencies cho Backend API
pip install fastapi uvicorn celery redis python-multipart
```



