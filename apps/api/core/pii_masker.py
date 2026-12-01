import re
from typing import Tuple

# Nhận diện CCCD/CMND 9 hoặc 12 chữ số, SĐT Việt Nam, Email
_RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_RE_VN_PHONE = re.compile(r"(?<!\d)(?:\+84|84|0)(?:3|5|7|8|9)\d{8}(?!\d)")
_RE_CCCD = re.compile(r"(?<!\d)\d{12}(?!\d)")


def mask_pii_for_llm(text: str) -> Tuple[str, int]:
    """Che mờ định danh nhạy cảm (CCCD, SĐT, Email) trước khi gửi ra API bên thứ ba.

    Giữ lại tiền tố/hậu tố ngắn và nhãn loại dữ liệu để mô hình vẫn nhận diện được
    hành vi phát tán trái phép dữ liệu cá nhân (VIOLATION_ADMIN_PRIVACY_LEAK).
    """
    masked_count = 0

    def _mask_email(match: re.Match) -> str:
        nonlocal masked_count
        masked_count += 1
        raw = match.group(0)
        local, domain = raw.split("@", 1)
        prefix = local[:2] if len(local) >= 2 else "*"
        return f"[EMAIL_CA_NHAN:{prefix}***@{domain}]"

    def _mask_phone(match: re.Match) -> str:
        nonlocal masked_count
        masked_count += 1
        raw = match.group(0)
        return f"[SDT_CA_NHAN:{raw[:3]}****{raw[-3:]}]"

    def _mask_cccd(match: re.Match) -> str:
        nonlocal masked_count
        masked_count += 1
        raw = match.group(0)
        return f"[SO_CCCD:{raw[:3]}******{raw[-3:]}]"

    processed = _RE_EMAIL.sub(_mask_email, text)
    processed = _RE_VN_PHONE.sub(_mask_phone, processed)
    processed = _RE_CCCD.sub(_mask_cccd, processed)
    return processed, masked_count