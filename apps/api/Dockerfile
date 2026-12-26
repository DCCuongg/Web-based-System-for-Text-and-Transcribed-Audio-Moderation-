FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
  PYTHONUNBUFFERED=1 \
  PYTHONIOENCODING=utf-8

WORKDIR /app

# Cài đặt thư viện lõi moderation_core ở chế độ editable trước
COPY packages/moderation_core /app/packages/moderation_core
RUN pip install --no-cache-dir --upgrade pip && \
  pip install --no-cache-dir -e "/app/packages/moderation_core[stt]"

# Cài đặt dependencies của Web Backend API & Celery Worker
COPY apps/api/requirements.txt /app/apps/api/requirements.txt
RUN pip install --no-cache-dir -r /app/apps/api/requirements.txt

COPY apps/api /app/apps/api

EXPOSE 8000

CMD ["uvicorn", "apps.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
