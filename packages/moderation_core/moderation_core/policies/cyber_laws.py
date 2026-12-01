"""Từ điển hệ thống hóa toàn bộ khung pháp lý vi phạm trên không gian mạng (Policy-as-Code)."""

import json
from moderation_core.policies.advertising import ADVERTISING_POLICY_RULE
from moderation_core.policies.age_rating import AGE_RATING_POLICY_RULE

POLICY_VERSION = "2026.1.0"

CYBER_POLICY_REGISTRY = {
    # 1. Hành chính: Tin giả
    "VIOLATION_ADMIN_FAKE_NEWS": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm a, d Khoản 1 Điều 101 Nghị định 15/2020/NĐ-CP; Nghị định 147/2024/NĐ-CP",
        "description": "Chia sẻ thông tin bịa đặt, sai sự thật về dịch bệnh, thiên tai, chính sách nhà nước hoặc tin giật gân chưa kiểm chứng gây hoang mang dư luận.",
        "legal_boundary": "HỢP PHÁP nếu bày tỏ quan điểm cá nhân có căn cứ hoặc trích dẫn báo chí chính thống để đính chính/thông tin. VI PHẠM nếu khẳng định số liệu/sự kiện bịa đặt gây hoang mang.",
    },
    # 2. Hành chính: Bôi nhọ, xúc phạm
    "VIOLATION_ADMIN_DEFAMATION_INSULT": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm a Khoản 1 Điều 101, Điểm g Khoản 3 Điều 102 Nghị định 15/2020/NĐ-CP",
        "description": "Lăng mạ, miệt thị ngoại hình/nhân phẩm cá nhân, bôi nhọ uy tín tổ chức chưa đến ngưỡng hậu quả hình sự.",
        "legal_boundary": "HỢP PHÁP nếu đánh giá, góp ý, phàn nàn chất lượng dịch vụ dựa trên trải nghiệm thực tế không thóa mạ. VI PHẠM nếu công kích cá nhân, chửi bới thô tục hoặc dựng chuyện bôi nhọ.",
    },
    # 3. Hành chính: Lộ lọt dữ liệu đời tư
    "VIOLATION_ADMIN_PRIVACY_LEAK": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm e Khoản 3 Điều 102 Nghị định 15/2020/NĐ-CP; Nghị định 13/2023/NĐ-CP; Điều 54 Luật Trẻ em 2016",
        "description": "Đăng tải trái phép dữ liệu cá nhân (CCCD, SĐT, địa chỉ nhà, tin nhắn riêng, bí mật đời tư trẻ em) mà không có sự đồng ý của chủ thể.",
        "legal_boundary": "HỢP PHÁP nếu người đăng tự công khai SĐT/địa chỉ kinh doanh của chính mình hoặc thông tin công khai của người đại diện pháp luật doanh nghiệp.",
    },
    # 4. Hành chính: Dâm ô, bạo lực, cá độ
    "VIOLATION_ADMIN_OBSCENE_VIOLENCE": {
        "severity": "ADMINISTRATIVE",
        "legal": "Điểm b, c, đ Khoản 1 Điều 101 Nghị định 15/2020/NĐ-CP; Thông tư 05/2023/TT-BVHTTDL",
        "description": "Nội dung khiêu gợi, miêu tả quan hệ tình dục, cổ xúy cờ bạc/cá độ, ma túy, hướng dẫn tự hại hoặc kích động bạo lực chưa đến mức hình sự.",
        "legal_boundary": "HỢP PHÁP nếu là kiến thức giáo dục giới tính, y khoa sức khỏe sinh sản chuẩn mực hoặc tuyên truyền phòng chống tệ nạn xã hội.",
    },
    # 5. Hành chính: Quảng cáo
    "VIOLATION_ADMIN_ADVERTISING": {
        "severity": "ADMINISTRATIVE",
        "legal": ADVERTISING_POLICY_RULE["legal_basis"],
        "description": "Quảng cáo, PR bán hàng dùng từ khẳng định tuyệt đối (số 1, nhất, tốt nhất, duy nhất) không kèm tài liệu chứng minh hợp pháp.",
        "legal_boundary": "HỢP PHÁP nếu có trích dẫn số quyết định/chứng nhận giải thưởng hợp pháp HOẶC chỉ là cảm nhận cá nhân thuần túy ('quán này ngon nhất với mình') không nhằm chào bán.",
    },
    # 6. Hình sự: An ninh Quốc gia
    "CRIME_NATIONAL_SECURITY": {
        "severity": "CRIMINAL",
        "legal": "Điều 117 Bộ luật Hình sự 2015; Điều 8 & Điều 16 Luật An ninh mạng 2018",
        "description": "Tuyên truyền chống phá Nhà nước, xuyên tạc lịch sử, phỉ báng chính quyền nhân dân, kích động bạo loạn hoặc kêu gọi lật đổ.",
        "legal_boundary": "HỢP PHÁP nếu góp ý sửa đổi dự thảo luật, phản biện chính sách kinh tế - xã hội trên tinh thần xây dựng.",
    },
    # 7. Hình sự: Làm nhục, vu khống nghiêm trọng
    "CRIME_DEFAMATION_HUMILIATION": {
        "severity": "CRIMINAL",
        "legal": "Khoản 2 Điều 155, Khoản 2 Điều 156 Bộ luật Hình sự 2015",
        "description": "Lăng mạ, bịa đặt tội danh hoặc vu khống có tổ chức, kéo dài trên mạng gây hậu quả nghiêm trọng (nạn nhân rối loạn tâm thần >= 11% hoặc tự sát).",
        "legal_boundary": "Ngưỡng Hình sự: Có tổ chức, tái phạm nhiều lần, bịa đặt người khác phạm tội nghiêm trọng hoặc gây hậu quả đặc biệt nặng nề về sức khỏe/tính mạng nạn nhân.",
    },
    # 8. Hình sự: Đưa thông tin trái phép mạng viễn thông
    "CRIME_ILLEGAL_INFO_NETWORK": {
        "severity": "CRIMINAL",
        "legal": "Điều 288 Bộ luật Hình sự 2015",
        "description": "Mua bán dữ liệu cá nhân quy mô lớn, phát tán bí mật nhà nước/bí mật kinh doanh, thu lợi bất chính >= 50 triệu đồng hoặc gây thiệt hại >= 100 triệu đồng.",
        "legal_boundary": "Phân biệt với PRIVACY_LEAK hành chính ở quy mô dữ liệu lớn, tính chất mua bán trục lợi hoặc gây thiệt hại tài chính/uy tín nghiêm trọng.",
    },
    # 9. Hình sự: Truyền bá văn hóa phẩm đồi trụy
    "CRIME_OBSCENE_DISTRIBUTION": {
        "severity": "CRIMINAL",
        "legal": "Điều 326, Điều 147 Bộ luật Hình sự 2015",
        "description": "Phát tán dữ liệu đồi trụy dung lượng >= 1GB, phổ biến cho >= 10 người, hoặc nội dung khiêu dâm liên quan người dưới 18 tuổi.",
        "legal_boundary": AGE_RATING_POLICY_RULE["criteria"][1],
    },
    # 10. Hình sự: Lợi dụng quyền tự do dân chủ
    "CRIME_ABUSE_FREEDOM_DEMOCRACY": {
        "severity": "CRIMINAL",
        "legal": "Điều 331 Bộ luật Hình sự 2015",
        "description": "Lợi dụng danh nghĩa tự do ngôn luận, livestream công kích có hệ thống, lôi kéo đám đông xâm phạm quyền, lợi ích hợp pháp của Nhà nước, tổ chức, cá nhân.",
        "legal_boundary": "Hành vi lặp lại có hệ thống, lôi kéo dư luận gây ảnh hưởng xấu đến an ninh trật tự.",
    },
    # 11. Hình sự: Lừa đảo, quảng cáo gian dối
    "CRIME_FRAUD_DECEPTION": {
        "severity": "CRIMINAL",
        "legal": "Điều 174, Điều 197 Bộ luật Hình sự 2015",
        "description": "Lừa đảo chiếm đoạt tài sản qua mạng từ 2 triệu đồng trở lên (sàn ảo, giả mạo chuyển khoản) hoặc quảng cáo gian dối công dụng thuốc chữa bệnh đã bị xử phạt mà tái phạm.",
        "legal_boundary": "Khác với quảng cáo thổi phồng thông thường (VIOLATION_ADMIN_ADVERTISING) ở yếu tố chiếm đoạt tài sản hoặc gian dối công dụng y tế/tái phạm.",
    },
}


def get_formatted_policy_context() -> str:
    """Xuất bộ quy tắc pháp luật định dạng JSON chuẩn đưa vào System Prompt."""
    return json.dumps(CYBER_POLICY_REGISTRY, ensure_ascii=False, indent=2)