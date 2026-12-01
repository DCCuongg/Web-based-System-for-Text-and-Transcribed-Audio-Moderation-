import bcrypt
from fastapi.testclient import TestClient

from apps.api.core.pii_masker import mask_pii_for_llm
from apps.api.core.security import hash_password, verify_password
from apps.api.main import app
from apps.api.services.moderation_service import build_cache_key, compute_sha256


def test_bcrypt_compatible_with_postgres_pgcrypto_prefix():
    # PostgreSQL pgcrypto gen_salt('bf', 10) tạo chuỗi bắt đầu bằng $2a$10$
    pg_style_hash = bcrypt.hashpw(b"Admin@123456", bcrypt.gensalt(rounds=10, prefix=b"2a")).decode("utf-8")
    assert pg_style_hash.startswith("$2a$10$")
    assert verify_password("Admin@123456", pg_style_hash) is True
    assert verify_password("WrongPass", pg_style_hash) is False

    py_hash = hash_password("Mod@123456")
    assert verify_password("Mod@123456", py_hash) is True


def test_pii_masking_preserves_legal_detection_signals():
    raw = "Gửi mọi người SĐT 0912345678, CCCD: 001090012345 và email test@example.com"
    masked, count = mask_pii_for_llm(raw)
    assert count == 3
    assert "0912345678" not in masked
    assert "001090012345" not in masked
    assert "[SDT_CA_NHAN:" in masked
    assert "[SO_CCCD:" in masked
    assert "[EMAIL_CA_NHAN:" in masked


def test_sha256_cache_key_determinism():
    h1 = compute_sha256("Nội dung kiểm thử")
    k1 = build_cache_key(h1, "post", "cot", "gpt-4o-mini", "v1.0", "2026.1.0")
    k2 = build_cache_key(h1, "post", "cot", "gpt-4o-mini", "v1.0", "2026.1.0")
    k3 = build_cache_key(h1, "post", "few_shot", "gpt-4o-mini", "v1.0", "2026.1.0")
    assert len(k1) == 64
    assert k1 == k2
    assert k1 != k3


def test_policies_endpoint_exposes_registry():
    client = TestClient(app)
    res = client.get("/api/v1/policies")
    assert res.status_code == 200
    body = res.json()
    assert body["policy_version"] == "2026.1.0"
    assert len(body["policies"]) == 11
    assert {s["name"] for s in body["strategies"]} == {"zero_shot", "few_shot", "cot"}