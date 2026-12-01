"""Từ điển hệ thống hóa toàn bộ khung pháp lý vi phạm trên không gian mạng."""

CYBER_POLICY_REGISTRY = {
    # 1. Hành chính: Tin giả
    "VIOLATION_ADMIN_FAKE_NEWS": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm a, d Khoản 1 Điều 101 Nghị định 15/2020/NĐ-CP; Nghị định 147/2024/NĐ-CP",
        "description": "Chia sẻ thông tin bịa đặt, sai sự thật về dịch bệnh, thiên tai, chính sách hoặc gây hoang mang dư luận xã hội."
    },
    # 2. Hành chính: Bôi nhọ, xúc phạm
    "VIOLATION_ADMIN_DEFAMATION_INSULT": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm a Khoản 1 Điều 101, Điểm g Khoản 3 Điều 102 Nghị định 15/2020/NĐ-CP",
        "description": "Lăng mạ, miệt thị danh dự nhân phẩm cá nhân, uy tín tổ chức chưa gây hậu quả đặc biệt nghiêm trọng."
    },
    # 3. Hành chính: Lộ lọt dữ liệu đời tư
    "VIOLATION_ADMIN_PRIVACY_LEAK": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm e Khoản 3 Điều 102 Nghị định 15/2020/NĐ-CP; Nghị định 13/2023/NĐ-CP; Điều 54 Luật Trẻ em 2016",
        "description": "Phát tán dữ liệu cá nhân (CCCD, SĐT, tin nhắn riêng, đời tư trẻ em) mà không có sự đồng ý."
    },
    # 4. Hành chính: Dâm ô, bạo lực, cá độ
    "VIOLATION_ADMIN_OBSCENE_VIOLENCE": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm b, c, đ Khoản 1 Điều 101 Nghị định 15/2020/NĐ-CP",
        "description": "Nội dung khiêu gợi, miêu tả quan hệ tình dục, cổ xúy cá độ, hướng dẫn tự tử, kích động bạo lực chưa đến mức hình sự."
    },
    # 5. Hành chính: Quảng cáo
    "VIOLATION_ADMIN_ADVERTISING": {
        "severity": "ADMINISTRATIVE",
        "legal": "Khoản 11 Điều 8 Luật Quảng cáo 2012; Khoản 2 Điều 34 Nghị định 38/2021/NĐ-CP",
        "description": "Quảng cáo dùng từ tuyệt đối (số 1, nhất, tốt nhất) không kèm chứng minh hợp pháp."
    },
    # 6. Hình sự: An ninh Quốc gia
    "CRIME_NATIONAL_SECURITY": {
        "severity": "CRIMINAL",
        "legal": "Điều 117 Bộ luật Hình sự 2015; Điều 8 & 16 Luật An ninh mạng 2018",
        "description": "Xuyên tạc đường lối chính sách, phỉ báng chính quyền, kêu gọi lật đổ, xuyên tạc lịch sử dân tộc."
    },
    # 7. Hình sự: Làm nhục, vu khống nghiêm trọng
    "CRIME_DEFAMATION_HUMILIATION": {
        "severity": "CRIMINAL",
        "legal": "Khoản 2 Điều 155, Khoản 2 Điều 156 Bộ luật Hình sự 2015",
        "description": "Lăng mạ, vu khống có tổ chức, kéo dài, hoặc dẫn đến nạn nhân bị rối loạn tâm thần từ 11% trở lên hoặc tự sát."
    },
    # 8. Hình sự: Đưa thông tin trái phép mạng viễn thông
    "CRIME_ILLEGAL_INFO_NETWORK": {
        "severity": "CRIMINAL",
        "legal": "Điều 288 Bộ luật Hình sự 2015",
        "description": "Mua bán data cá nhân quy mô lớn, lộ bí mật nhà nước/kinh doanh, gây thiệt hại tài chính từ 100 triệu VNĐ trở lên."
    },
    # 9. Hình sự: Truyền bá văn hóa phẩm đồi trụy
    "CRIME_OBSCENE_DISTRIBUTION": {
        "severity": "CRIMINAL",
        "legal": "Điều 326, Điều 147 Bộ luật Hình sự 2015",
        "description": "Phát tán dữ liệu dâm ô từ 1GB trở lên, phát tán cho từ 10 người, hoặc hình ảnh đồi trụy liên quan người dưới 18 tuổi."
    },
    # 10. Hình sự: Lợi dụng quyền tự do dân chủ
    "CRIME_ABUSE_FREEDOM_DEMOCRACY": {
        "severity": "CRIMINAL",
        "legal": "Điều 331 Bộ luật Hình sự 2015",
        "description": "Lợi dụng tự do ngôn luận để xâm phạm lợi ích của Nhà nước, quyền, lợi ích hợp pháp của tổ chức, cá nhân có hệ thống."
    },
    # 11. Hình sự: Lừa đảo, quảng cáo gian dối
    "CRIME_FRAUD_DECEPTION": {
        "severity": "CRIMINAL",
        "legal": "Điều 174, Điều 197 Bộ luật Hình sự 2015",
        "description": "Dụ dỗ đầu tư sàn ảo, chiếm đoạt tài sản từ 2 triệu VNĐ trở lên; quảng cáo gian dối thuốc trị bệnh đã bị xử phạt mà tái phạm."
    }
}