-- ============================================================================
-- AI CONTENT MODERATION SYSTEM - POSTGRESQL 16 SCHEMA (STAGE 2)
-- Kiến trúc: Hybrid Storage (PostgreSQL ACID + JSONB + MinIO URI) & SHA-256 Cache
-- ============================================================================

BEGIN;

-- Kích hoạt pgcrypto để mã hóa mật khẩu bằng Blowfish bcrypt (crypt + gen_salt('bf'))
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ============================================================================
-- 1. BẢNG USERS: Tài khoản, Phân quyền & Quản lý Budget từng User
-- ============================================================================
CREATE TABLE IF NOT EXISTS users (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email               VARCHAR(255) NOT NULL,
    password_hash       TEXT NOT NULL,
    full_name           VARCHAR(120) NOT NULL,
    role                VARCHAR(16) NOT NULL DEFAULT 'USER'
                        CHECK (role IN ('USER', 'ADMIN')),
    is_active           BOOLEAN NOT NULL DEFAULT TRUE,

-- Quản lý Budget (USD): NULL = không giới hạn (dành cho ADMIN)


budget_limit_usd    NUMERIC(10, 4) DEFAULT 1.0000
                        CHECK (budget_limit_usd IS NULL OR budget_limit_usd >= 0),
    budget_used_usd     NUMERIC(12, 8) NOT NULL DEFAULT 0
                        CHECK (budget_used_usd >= 0),

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_lower ON users (LOWER(email));

-- ============================================================================
-- 2. BẢNG REPORTS: Quản lý danh sách báo cáo / phiên kiểm duyệt
-- ============================================================================
CREATE TABLE IF NOT EXISTS reports (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid (),
    user_id UUID NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL DEFAULT 'Báo cáo kiểm duyệt mới',
    default_strategy VARCHAR(32) NOT NULL DEFAULT 'cot' CHECK (
        default_strategy IN (
            'zero_shot',
            'few_shot',
            'cot'
        )
    ),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_reports_user_updated ON reports (user_id, updated_at DESC);

-- ============================================================================
-- 3. BẢNG EVALUATION_CELLS: Từng ô văn bản / audio trong báo cáo
-- ============================================================================
CREATE TABLE IF NOT EXISTS evaluation_cells (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id           UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    order_index         INTEGER NOT NULL DEFAULT 0,

-- Đầu vào Hybrid: TEXT ngắn/preview lưu trực tiếp; file gốc dài/audio lưu MinIO
input_type VARCHAR(16) NOT NULL DEFAULT 'TEXT' CHECK (
    input_type IN ('TEXT', 'AUDIO')
),
context_type VARCHAR(32) NOT NULL DEFAULT 'post',
content_text TEXT,
storage_uri VARCHAR(512),
content_hash CHAR(64),

-- Trạng thái, Kết quả JSONB & Chi phí thực tế của lần chạy (0 nếu Cache Hit)


strategy_name       VARCHAR(32) NOT NULL DEFAULT 'cot'
                        CHECK (strategy_name IN ('zero_shot', 'few_shot', 'cot')),
    status              VARCHAR(16) NOT NULL DEFAULT 'IDLE'
                        CHECK (status IN ('IDLE', 'RUNNING', 'DONE', 'ERROR')),
    max_severity        VARCHAR(20)
                        CHECK (max_severity IS NULL OR max_severity IN ('SAFE', 'ADMINISTRATIVE', 'CRIMINAL')),
    result_payload      JSONB,
    cost_usd            NUMERIC(12, 8) NOT NULL DEFAULT 0
                        CHECK (cost_usd >= 0),
    error_message       TEXT,

    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT chk_cell_has_input CHECK (content_text IS NOT NULL OR storage_uri IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS idx_cells_report_order ON evaluation_cells (
    report_id,
    order_index ASC,
    created_at ASC
);

CREATE INDEX IF NOT EXISTS idx_cells_max_severity ON evaluation_cells (max_severity)
WHERE
    max_severity IN ('ADMINISTRATIVE', 'CRIMINAL');

CREATE INDEX IF NOT EXISTS idx_cells_result_gin ON evaluation_cells USING GIN (result_payload jsonb_path_ops);

-- ============================================================================
-- 4. BẢNG EVALUATION_CACHE: Bộ nhớ đệm băm nội dung SHA-256
-- ============================================================================
CREATE TABLE IF NOT EXISTS evaluation_cache (
    -- SHA-256(content_hash + context_type + strategy_name + model_name + prompt_version + policy_version)
    cache_key CHAR(64) PRIMARY KEY,
    result_payload JSONB NOT NULL,
    model_used VARCHAR(64),
    hit_count INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Tương thích ngược nếu bảng đã được tạo từ bản init.sql trước đó
ALTER TABLE evaluation_cache
ADD COLUMN IF NOT EXISTS model_used VARCHAR(64);

-- ============================================================================
-- 5. TRIGGERS TỰ ĐỘNG HÓA (updated_at & Cộng dồn Budget nguyên tử)
-- ============================================================================
CREATE OR REPLACE FUNCTION trg_set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS set_updated_at_users ON users;

CREATE TRIGGER set_updated_at_users
    BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION trg_set_updated_at();

DROP TRIGGER IF EXISTS set_updated_at_reports ON reports;

CREATE TRIGGER set_updated_at_reports
    BEFORE UPDATE ON reports FOR EACH ROW EXECUTE FUNCTION trg_set_updated_at();

DROP TRIGGER IF EXISTS set_updated_at_cells ON evaluation_cells;

CREATE TRIGGER set_updated_at_cells
    BEFORE UPDATE ON evaluation_cells FOR EACH ROW EXECUTE FUNCTION trg_set_updated_at();

CREATE OR REPLACE FUNCTION trg_accumulate_user_budget()
RETURNS TRIGGER AS $$
BEGIN
    IF NEW.status = 'DONE'
       AND NEW.cost_usd > 0
       AND (TG_OP = 'INSERT' OR OLD.status IS DISTINCT FROM 'DONE') THEN
        UPDATE users u
        SET budget_used_usd = u.budget_used_usd + NEW.cost_usd
        FROM reports r
        WHERE r.id = NEW.report_id
          AND u.id = r.user_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS accumulate_user_budget_on_cell_done ON evaluation_cells;

CREATE TRIGGER accumulate_user_budget_on_cell_done
    AFTER INSERT OR UPDATE OF status ON evaluation_cells
    FOR EACH ROW EXECUTE FUNCTION trg_accumulate_user_budget();

COMMIT;