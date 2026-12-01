#!/usr/bin/env bash
set -euo pipefail

CONTAINER_NAME="${1:-moderation_postgres_dev}"
DB_USER="${POSTGRES_USER:-mod_user}"
DB_NAME="${POSTGRES_DB:-moderation_db}"

echo "==> Đang kiểm tra container PostgreSQL: ${CONTAINER_NAME}..."
docker exec "${CONTAINER_NAME}" pg_isready -U "${DB_USER}" -d "${DB_NAME}"

echo "==> Bước 1: Chạy khởi tạo Schema & pgcrypto (01_init.sql)..."
docker exec -i "${CONTAINER_NAME}" psql -v ON_ERROR_STOP=1 -U "${DB_USER}" -d "${DB_NAME}" < apps/api/db/initdb/01_init.sql

echo "==> Bước 2: Nạp dữ liệu mẫu & 4 tài khoản test bcrypt (02_seed.sql)..."
docker exec -i "${CONTAINER_NAME}" psql -v ON_ERROR_STOP=1 -U "${DB_USER}" -d "${DB_NAME}" < apps/api/db/initdb/02_seed.sql

echo "==> Bước 3: Kiểm tra danh sách tài khoản test và định dạng hash bcrypt..."
docker exec -i "${CONTAINER_NAME}" psql -U "${DB_USER}" -d "${DB_NAME}" -c \
  "SELECT email, role, budget_limit_usd, budget_used_usd, LEFT(password_hash, 7) AS hash_prefix FROM users ORDER BY created_at;"