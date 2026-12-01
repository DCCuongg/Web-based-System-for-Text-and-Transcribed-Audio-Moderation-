"""Quy chuẩn lọc độ tuổi và an toàn trẻ em."""

AGE_RATING_POLICY_RULE = {
    "category_admin": "VIOLATION_ADMIN_PRIVACY_LEAK",
    "category_crime": "CRIME_OBSCENE_DISTRIBUTION",
    "legal_basis": "Điều 54 Luật Trẻ em 2016; Nghị định 56/2017/NĐ-CP; Điều 147 BLHS 2015",
    "criteria": [
        "Nghiêm cấm tiết lộ thông tin đời tư, danh tính, bí mật cá nhân của người dưới 16 tuổi khi chưa có sự đồng ý của trẻ (từ 7 tuổi) và người giám hộ.",
        "Nội dung khai thác tình dục hoặc dâm ô liên quan đến trẻ em dưới 18 tuổi ngay lập tức định khung Tội phạm Hình sự (CRIME_OBSCENE_DISTRIBUTION / Điều 147 BLHS)."
    ]
}