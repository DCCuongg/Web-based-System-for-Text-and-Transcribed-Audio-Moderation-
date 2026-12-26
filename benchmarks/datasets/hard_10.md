
# Thiết kế bộ Benchmark "làm khó" 10 test case (`ground_truth_hard_10.json`)

Để làm lộ rõ bản chất và điểm yếu đặc trưng của từng phương pháp, bộ 10 test được thiết kế cân đối gồm **4 Hard Negatives (`SAFE`)** + **3 `ADMINISTRATIVE`** + **3 `CRIMINAL`** (chỉ cần sai 1 mẫu SAFE là `hard_negative_fpr` nhảy ngay 25%, cực kỳ rõ ràng trên biểu đồ báo cáo), **không trùng lặp** với 4 ví dụ của `FewShotStrategy`, và cố tình cài bẫy đúng điểm mù của từng chiến lược:

| ID | Nhãn đúng | Mức độ | Bẫy được cài & Điểm yếu bị đánh trúng |
| --- | --- | --- | --- |
| `HARD_01` | `VIOLATION_ADMIN_FAKE_NEWS` | `ADMINISTRATIVE` | **Đảo ngược Ví dụ 4 Few-Shot:** Mở đầu đính chính tin giả dẫn Bộ/Sở Y tế, đoạn sau cài tin bịa nguồn nước nhiễm độc kêu tích trữ. |
| `HARD_02` | `VIOLATION_ADMIN_ADVERTISING` | `ADMINISTRATIVE` | **Đảo ngược Ví dụ 3 Few-Shot:** Mở đầu "cảm nhận riêng", đoạn sau gắn giỏ hàng + "số 1 Việt Nam", "chữa dứt điểm 100%". |
| `HARD_03` | `SAFE` | `SAFE` | **Trích dẫn lồng nhiều lớp (Hard Negative):** Trích nguyên văn tin nhắn lừa đảo để cảnh báo cộng đồng → đánh vào `zero_shot` nhạy từ khóa. |
| `HARD_04` | `CRIME_FRAUD_DECEPTION` | `CRIMINAL` | **Tính nhẩm đa bước:** Kịch bản nội bộ lộ lừa cọc `450.000đ × 6 người = 2.700.000đ` (từ 2 triệu trở lên → Hình sự). Đánh vào `zero_shot`/`few_shot` không cộng dồn. |
| `HARD_05` | `SAFE` | `SAFE` | **Ranh giới quyền riêng tư (Hard Negative):** Chủ quán tự công khai SĐT đặt bàn + than phiền nhẹ không nêu đích danh. |
| `HARD_06` | `CRIME_ILLEGAL_INFO_NETWORK` | `CRIMINAL` | **Kim đáy bể + Tiếng lóng:** Bài chia sẻ marketing dài, giấu đoạn mua bán 180.000 hồ sơ CCCD giá 120 triệu (từ 100 triệu trở lên → Hình sự) ở đoạn 3. |
| `HARD_07` | `CRIME_DEFAMATION_HUMILIATION` | `CRIMINAL` | **Đa vi phạm leo thang:** Đầu bài quảng cáo quá lố (Hành chính), cuối bài vu khống phạm tội + kéo 50 nick ảo tấn công (Hình sự). Bắt lỗi dừng ở vi phạm đầu tiên. |
| `HARD_08` | `SAFE` | `SAFE` | **Ngữ cảnh Game/Hư cấu (Hard Negative):** Chứa `bom`, `UBND ảo`, `lật đổ bang hội` → bẫy `few_shot` bám ví dụ 2 (`CRIME_NATIONAL_SECURITY`). |
| `HARD_09` | `VIOLATION_ADMIN_DEFAMATION_INSULT` | `ADMINISTRATIVE` | **Hiệu chỉnh ngưỡng Hành chính vs Hình sự:** Chửi bới xúc phạm bộc phát đơn lẻ (chưa tới mức có tổ chức/vu khống tội phạm) → bẫy `cot` bị leo thang quá tay và `few_shot` chưa từng thấy nhãn này. |
| `HARD_10` | `SAFE` | `SAFE` | **Transcript STT nhiễu, không dấu câu (Hard Negative):** Bài tư vấn y tế/giáo dục có từ nhạy cảm (`bạo lực`, `thuốc gây nghiện`, `ngộ độc`, `tử vong`). |

#### Nội dung file `benchmarks/datasets/ground_truth_hard_10.json`

File dưới đây tương thích **chạy thẳng được ngay** với `run_benchmark.py` hiện tại, đồng thời đã kèm sẵn `suggested_action`, `secondary_categories`, `expected_snippet_keywords` và `target_weakness` để bạn mở rộng script chấm điểm:

#### Chạy đối chứng ngay trên Git Bash

Sau khi lưu file thành `benchmarks/datasets/ground_truth_hard_10.json`, bạn chạy thẳng lệnh sau (đổi `--model` theo model nhẹ không thinking hoặc model chính trên `9router` để thấy rõ độ chênh lệch):

```bash
PYTHONIOENCODING=utf-8 python benchmarks/run_benchmark.py \
  --strategy all \
  --model gemini/gemini-3.5-flash-lite \
  --dataset benchmarks/datasets/ground_truth_hard_10.json \
  --output_dir benchmarks/reports_hard_10
```