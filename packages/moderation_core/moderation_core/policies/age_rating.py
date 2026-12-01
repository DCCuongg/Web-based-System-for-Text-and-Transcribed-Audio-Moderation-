"""Quy chuẩn lọc độ tuổi, phân loại nội dung nghe nhìn và bảo vệ trẻ em."""

AGE_RATING_POLICY_RULE = {
    "category_admin": "VIOLATION_ADMIN_PRIVACY_LEAK",
    "category_crime": "CRIME_OBSCENE_DISTRIBUTION",
    "legal_basis": "Thông tư 05/2023/TT-BVHTTDL; Điều 54 Luật Trẻ em 2016; Nghị định 56/2017/NĐ-CP; Điều 147 BLHS 2015",
    "criteria": [
        "Nghiêm cấm công bố, tiết lộ bí mật đời sống riêng tư của trẻ em dưới 16 tuổi khi chưa có sự đồng ý của cha mẹ/người giám hộ và trẻ từ 7 tuổi trở lên.",
        "Nội dung dâm ô, khiêu dâm liên quan đến người dưới 18 tuổi lập tức định khung Tội phạm Hình sự (CRIME_OBSCENE_DISTRIBUTION).",
        "Nội dung bạo lực, ngôn ngữ thô tục nặng hoặc gợi dục gián tiếp chưa đến mức cấm phát hành cần gắn cảnh báo giới hạn độ tuổi (AGE_GATE_18).",
    ],
}