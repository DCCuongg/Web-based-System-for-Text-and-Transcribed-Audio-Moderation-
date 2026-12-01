"""Quy chuẩn xử lý vi phạm Luật Quảng cáo."""

ADVERTISING_POLICY_RULE = {
    "category": "VIOLATION_ADMIN_ADVERTISING",
    "legal_basis": "Khoản 11 Điều 8 Luật Quảng cáo 2012; Khoản 2 Điều 34 Nghị định 38/2021/NĐ-CP",
    "criteria": [
        "Cấm sử dụng từ ngữ khẳng định tuyệt đối ('nhất', 'duy nhất', 'tốt nhất', 'số một', 'vượt trội nhất', 'rẻ nhất') trong nội dung quảng cáo/PR/bán hàng mà không kèm số văn bản hoặc chứng nhận hợp pháp.",
        "Ngoại lệ hợp pháp: Có dẫn chứng số quyết định/chứng nhận cụ thể của cơ quan hoặc tổ chức đo lường hợp pháp; hoặc nhận xét cảm tính cá nhân thuần túy không nhằm chào mời bán hàng.",
    ],
    "keywords": [
        "nhất",
        "số 1",
        "số một",
        "duy nhất",
        "tốt nhất",
        "vượt trội nhất",
        "rẻ nhất",
        "chất lượng nhất",
    ],
}