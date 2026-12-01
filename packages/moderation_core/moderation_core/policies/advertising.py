"""Quy chuẩn xử lý vi phạm Luật Quảng cáo."""

ADVERTISING_POLICY_RULE = {
    "category": "VIOLATION_ADMIN_ADVERTISING",
    "legal_basis": "Khoản 11 Điều 8 Luật Quảng cáo 2012; Khoản 2 Điều 34 Nghị định 38/2021/NĐ-CP",
    "criteria": [
        "Sử dụng các từ ngữ mang tính khẳng định tuyệt đối: 'nhất', 'duy nhất', 'tốt nhất', 'số một', 'vượt trội nhất', 'rẻ nhất' trong bài PR, mô tả bán hàng, voiceover quảng cáo mà không cung cấp số văn bản chứng nhận hợp pháp.",
        "Ngoại lệ hợp pháp: Có trích dẫn chứng nhận/giải thưởng cụ thể của cơ quan chức năng hoặc so sánh hoàn toàn mang tính cảm nhận cá nhân không phục vụ chào mời kinh doanh."
    ],
    "keywords": ["nhất", "số 1", "số một", "duy nhất", "tốt nhất", "vượt trội nhất", "rẻ nhất", "chất lượng nhất"]
}