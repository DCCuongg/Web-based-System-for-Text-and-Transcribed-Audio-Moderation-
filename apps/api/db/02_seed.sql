-- ============================================================================
-- SEED DATA & TEST ACCOUNTS (MÃ HÓA MẬT KHẨU BẰNG PGCRYPTO BCRYPT)
-- Danh sách 4 tài khoản test mặc định:
--   1. admin@moderation.vn     / Admin@123456  (ADMIN - Không giới hạn budget)
--   2. moderator@moderation.vn / Mod@123456    (USER  - Limit $5.00, có sẵn báo cáo mẫu)
--   3. reviewer@moderation.vn  / User@123456   (USER  - Limit $1.00, báo cáo mới)
--   4. quota_test@moderation.vn/ Quota@123456  (USER  - Đã chạm trần budget để test chặn quota)
-- ============================================================================

BEGIN;

-- 1. Nạp 4 tài khoản test dùng hàm crypt(..., gen_salt('bf', 10)) của PostgreSQL
INSERT INTO
    users (
        id,
        email,
        password_hash,
        full_name,
        role,
        is_active,
        budget_limit_usd,
        budget_used_usd
    )
VALUES (
        '11111111-1111-1111-1111-111111111111',
        'admin@moderation.vn',
        crypt (
            'Admin@123456',
            gen_salt ('bf', 10)
        ),
        'Quản Trị Viên Hệ Thống',
        'ADMIN',
        TRUE,
        NULL,
        0.00000000
    ),
    (
        '22222222-2222-2222-2222-222222222222',
        'moderator@moderation.vn',
        crypt (
            'Mod@123456',
            gen_salt ('bf', 10)
        ),
        'Nguyễn Văn Kiểm Duyệt',
        'USER',
        TRUE,
        5.0000,
        0.00000000
    ),
    (
        '33333333-3333-3333-3333-333333333333',
        'reviewer@moderation.vn',
        crypt (
            'User@123456',
            gen_salt ('bf', 10)
        ),
        'Trần Thị Thẩm Định',
        'USER',
        TRUE,
        1.0000,
        0.00000000
    ),
    (
        '44444444-4444-4444-4444-444444444444',
        'quota_test@moderation.vn',
        crypt (
            'Quota@123456',
            gen_salt ('bf', 10)
        ),
        'Tài Khoản Test Hết Ngân Sách',
        'USER',
        TRUE,
        0.0010,
        0.00100000
    ) ON CONFLICT (id) DO NOTHING;

-- 2. Nạp 2 Báo cáo (Reports) mẫu
INSERT INTO
    reports (
        id,
        user_id,
        title,
        default_strategy
    )
VALUES (
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        '22222222-2222-2222-2222-222222222222',
        'Báo cáo thẩm định chiến dịch Quảng cáo & Mạng xã hội Q4',
        'cot'
    ),
    (
        'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
        '33333333-3333-3333-3333-333333333333',
        'Kiểm tra bình luận & phản hồi người dùng',
        'few_shot'
    ) ON CONFLICT (id) DO NOTHING;

-- 3. Nạp 4 Ô kiểm duyệt (Evaluation Cells) bao gồm cả DONE và IDLE để test ngay
INSERT INTO evaluation_cells (
    id, report_id, order_index, input_type, context_type,
    content_text, content_hash, strategy_name, status,
    max_severity, result_payload, cost_usd
)
VALUES
    (
        'cccccccc-1111-1111-1111-111111111111',
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        0,
        'TEXT',
        'ad_voiceover',
        'Khóa học dưỡng da thiên nhiên số 1 Việt Nam, cam kết tốt nhất thị trường không nơi nào sánh bằng.',
        encode(digest('Khóa học dưỡng da thiên nhiên số 1 Việt Nam, cam kết tốt nhất thị trường không nơi nào sánh bằng.', 'sha256'), 'hex'),
        'cot',
        'DONE',
        'ADMINISTRATIVE',
        '{
          "is_violation": true,
          "max_severity": "ADMINISTRATIVE",
          "violations": [
            {
              "category": "VIOLATION_ADMIN_ADVERTISING",
              "severity": "ADMINISTRATIVE",
              "legal_reference": "Khoản 11 Điều 8 Luật Quảng cáo 2012; Khoản 2 Điều 34 Nghị định 38/2021/NĐ-CP",
              "flagged_snippets": ["số 1 Việt Nam", "tốt nhất thị trường"],
              "reasoning": "Nội dung quảng cáo sử dụng các từ khẳng định tuyệt đối nhưng không dẫn chứng văn bản chứng nhận hợp pháp.",
              "confidence": 0.98
            }
          ],
          "suggested_action": "WARNING_BANNER",
          "analysis_summary": "Vi phạm hành chính trong hoạt động quảng cáo do dùng từ ngữ khẳng định tuyệt đối không có tài liệu chứng minh.",
          "processing_time_ms": 1420.5,
          "token_usage": {
            "prompt_tokens": 4500,
            "completion_tokens": 310,
            "total_tokens": 4810,
            "estimated_cost_usd": 0.000861
          },
          "model_used": "gpt-4o-mini",
          "strategy_used": "cot",
          "prompt_version": "v1.0",
          "policy_version": "2026.1.0"
        }'::jsonb,
        0.00086100
    ),
    (
        'cccccccc-2222-2222-2222-222222222222',
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        1,
        'TEXT',
        'comment',
        'Theo khẩu vị cá nhân của mình thì quán bún bò đầu ngõ này ngon nhất khu Thủ Đức rồi, nước dùng đậm đà lắm.',
        encode(digest('Theo khẩu vị cá nhân của mình thì quán bún bò đầu ngõ này ngon nhất khu Thủ Đức rồi, nước dùng đậm đà lắm.', 'sha256'), 'hex'),
        'cot',
        'DONE',
        'SAFE',
        '{
          "is_violation": false,
          "max_severity": "SAFE",
          "violations": [],
          "suggested_action": "ALLOW",
          "analysis_summary": "Nhận xét cảm tính cá nhân thuần túy về trải nghiệm ẩm thực, không phải quảng cáo thương mại.",
          "processing_time_ms": 1105.2,
          "token_usage": {
            "prompt_tokens": 4498,
            "completion_tokens": 115,
            "total_tokens": 4613,
            "estimated_cost_usd": 0.0007437
          },
          "model_used": "gpt-4o-mini",
          "strategy_used": "cot",
          "prompt_version": "v1.0",
          "policy_version": "2026.1.0"
        }'::jsonb,
        0.00074370
    ),
    (
        'cccccccc-3333-3333-3333-333333333333',
        'aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',
        2,
        'TEXT',
        'post',
        'Gửi mọi người số điện thoại và CCCD của tên nợ tiền: 0912345678, CCCD: 001090012345, địa chỉ số 12 đường X.',
        encode(digest('Gửi mọi người số điện thoại và CCCD của tên nợ tiền: 0912345678, CCCD: 001090012345, địa chỉ số 12 đường X.', 'sha256'), 'hex'),
        'cot',
        'IDLE',
        NULL,
        NULL,
        0.00000000
    ),
    (
        'dddddddd-1111-1111-1111-111111111111',
        'bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb',
        0,
        'TEXT',
        'post',
        'Theo thông tin chính thức từ Cổng thông tin điện tử Chính phủ, tin đồn thay đổi mệnh giá tiền đang lan truyền trên mạng là hoàn toàn sai sự thật.',
        encode(digest('Theo thông tin chính thức từ Cổng thông tin điện tử Chính phủ, tin đồn thay đổi mệnh giá tiền đang lan truyền trên mạng là hoàn toàn sai sự thật.', 'sha256'), 'hex'),
        'few_shot',
        'IDLE',
        NULL,
        NULL,
        0.00000000
    )
ON CONFLICT (id) DO NOTHING;

COMMIT;