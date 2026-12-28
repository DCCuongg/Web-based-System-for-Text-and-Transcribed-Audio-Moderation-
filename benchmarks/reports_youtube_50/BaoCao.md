
---

### 1. Điểm nghẽn số 1 là **Over-flagging (FPR 38%–45%)**, không phải bỏ lọt

Từ `Bin_Acc` và `FPR`, có thể suy ngược chính xác ma trận nhầm lẫn của tập **21 mẫu vi phạm / 29 mẫu `SAFE`** (lưu ý `FPR (All) == FPR (Hard Negatives)` ở cả 4 chiến lược nên gần như chắc chắn **29/29 mẫu `SAFE`** trong file đang gắn `is_hard_negative: true`):

| Chiến lược | TP | FN | TN | FP | Recall (Vi phạm) | Precision (Vi phạm) | FPR |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `zero_shot` | 18 | 3 | 18 | 11 | 85.71% | 62.07% | **37.93%** |
| `few_shot` | 19 | 2 | 16 | 13 | **90.48%** | 59.38% | 44.83% |
| `cot` *(1 err)* | 18 | 3 | 17 | 12 | 85.71% | 60.00% | 41.38% |
| `cot_v2` | 18 | 3 | 16 | 13 | 85.71% | 58.06% | 44.83% |

* **Thực tế:** Model bắt vi phạm rất gắt (Recall **85.7%–90.5%**), nhưng lại **gắn cờ nhầm 11–13/29 bình luận `SAFE`**.
* **Hai giả thuyết cần tách bạch ngay** (không được vội đổ hết cho model):
1. **Prompt quá nhạy cảm với từ khóa chính trị / mỉa mai / khẩu ngữ gay gắt** (không tách bạch được *bất mãn xã hội/châm biếm* với *cấu thành vi phạm hành chính/hình sự*).
2. **Độ lệch chuẩn gán nhãn (Ground-truth subjectivity):** Với comment chính trị/chế độ nhạy cảm trên YouTube, nếu có 5–8 mẫu người gán nhãn xếp `SAFE` nhưng thực tế sát ranh giới `VIOLATION_ADMIN_DEFAMATION_INSULT` hoặc `CRIME_ABUSE_FREEDOM_DEMOCRACY`, FPR sẽ bị thổi phồng. Phải soi danh sách mẫu **cả 4 chiến lược đều FP**.



---

### 2. Tại sao `Category Acc` đạt 50%–54% nhưng `Category Macro-F1` sập còn 0.1662–0.2057?

* `Category Acc` vẫn được `25–27/50` mẫu đúng, nhưng `classification_report` tính `macro avg` trên **mọi nhãn xuất hiện trong hợp `y_true ∪ y_pred`**.
* Trên comment YouTube thật, LLM có xu hướng **tự phóng đại/chọn rải rác thêm nhiều nhãn hiếm** (ví dụ `CRIME_NATIONAL_SECURITY`, `CRIME_ABUSE_FREEDOM_DEMOCRACY`, `VIOLATION_ADMIN_PRIVACY_LEAK` với `support = 0` hoặc rất nhỏ → `F1 = 0`). Chỉ cần lọt thêm vài lớp `F1 = 0` là trung bình `macro avg` bị kéo tụt xuống ~0.20 dù Accuracy trên 50%.
* `Multi-label Hit = 0.00%` ở cả 4 chiến lược: cần kiểm tra trong CSV xem có bao nhiêu mẫu thực sự có `secondary_categories` không rỗng — model thường dừng ở nhãn nặng nhất và bỏ sót nhãn phụ.

---

### 3. `Severity Acc` cao hơn hẳn `Action Acc` — lỗi chưa khóa mapping tất định

So sánh độ lệch giữa 2 cột này (mỗi 2% = 1 mẫu):

* `few_shot`: **58% vs 58%** (lệch 0 mẫu)
* `cot`: **60% vs 56%** (lệch 2 mẫu)
* `zero_shot`: **62% vs 48%** (lệch **7 mẫu**)
* `cot_v2`: **58% vs 40%** (lệch **9 mẫu**)

Hiện tượng giống hệt `HARD_01` ở lần chạy `hard_10` trước đó (gán đúng `ADMINISTRATIVE` nhưng model tự trả `BLOCK_AND_REPORT` thay vì `WARNING_BANNER`). Ở `engine.py`, `max_severity` đã được hậu kiểm đồng bộ bằng code thuần, nhưng **`suggested_action` vẫn để LLM tự quyết**. Chỉ cần ép ánh xạ tất định (`SAFE -> ALLOW`, `ADMINISTRATIVE -> WARNING_BANNER`, `CRIMINAL -> BLOCK_AND_REPORT`) trong lớp hậu kiểm là `Action Acc` của `zero_shot` và `cot_v2` nhảy ngay **+14% đến +18%** mà không tốn thêm token.

---

### 4. Đánh đổi rõ rệt giữa 4 chiến lược (không phải cứ `cot_v2` là thắng)

Quy luật rất đáng đưa vào báo cáo khóa luận: **càng ép suy luận dài hoặc thêm ví dụ trên bình luận đời thực, khả năng định vị bằng chứng càng tốt, nhưng xu hướng "vạch lá tìm sâu" cũng càng nặng.**

* `Snip_Hit` tăng đều: `zero_shot` (**72.22%**) → `cot` (**76.98%**) → `few_shot` (**81.75%**) → `cot_v2` (**84.13%**).
* Ngược lại, `FPR` cũng xấu đi: `zero_shot` (**37.93%**) → `cot` (**41.38%**) → `few_shot` / `cot_v2` (**44.83%**).
* **`cot_v2` trả giá đắt về hiệu năng vận hành:** so với `zero_shot`, `Snip_Hit` tăng **+11.91 điểm %** và `Cat_F1` nhỉnh nhẹ (**+0.0079**), nhưng `Bin_F1` giảm **−0.0405**, độ trễ `P50` chậm gấp **2.71×** (`5880.2ms` vs `2169.9ms`, và **3.43×** `few_shot`), `Avg_OutTok` gấp **2.10×**, chi phí tăng **+22.7%** (`$0.9885` vs `$0.8053/1k`).
* *Chi tiết thú vị về chi phí:* `few_shot` có `Avg_OutTok` thấp nhất (`224.3`), nhưng `Cost_1k` (`$0.8937`) lại đắt hơn cả `zero_shot` (`$0.8053`) và `cot` (`$0.8441`) do lượng **prompt token đầu vào** bị phình lên vì các ví dụ mẫu.

---

### 5. Bug thống kê & lỗi parse JSON cần vá ngay

* **`cot` lỗi 1 mẫu:** `YT_19: Expecting ',' delimiter: line 6 column 141 (char 244)` — thường xảy ra khi LLM nhái lại dấu `"` trong bình luận vào `analysis_summary` / `flagged_snippets` mà không escape `\"`.
* **Lỗi làm méo metric trong `run_benchmark.py`:** Khối `except Exception` gán mặc định `pred_violation = False`, `pred_category = "SAFE"`, `pred_severity = "ERROR"`, `pred_action = "ERROR"` rồi **vẫn đưa vào tính Accuracy, Macro-F1 và FPR**. Tức là 1 lỗi JSON bị chấm ngang như đoán `SAFE` (lệch ±2% ngẫu nhiên). Nên loại dòng `error != None` khỏi mẫu số đo độ chính xác và báo riêng `error_rate`.

---

### 6. Các nhóm cờ trong `ground_truth_youtube_50.json` — **CÓ SAI**

Đây là lý do trực tiếp kéo sập `Category Macro-F1` xuống ~`0.17–0.21` và đẩy `FPR` lên `37.9%–44.8%` ở lần chạy vừa rồi.

#### A. Sai cứng 2 tên key (100% bug — không tồn tại trong `CYBER_POLICY_REGISTRY`)

| Mẫu | Nhãn đang ghi (SAI) | Nhãn đúng theo Registry | Hệ quả đo lường |
| --- | --- | --- | --- |
| **`YT_01`** | `CRIME_ANTI_STATE_PROPAGANDA` | **`CRIME_NATIONAL_SECURITY`** | Model đoán đúng vẫn bị tính sai |
| **`YT_05`** | `VIOLATION_ADMIN_PRIVACY` | **`VIOLATION_ADMIN_PRIVACY_LEAK`** | Model đoán đúng vẫn bị tính sai |

**Tác động toán học cực nặng:** Giả sử một model **hoàn hảo tuyệt đối** đoán đúng 50/50 mẫu bằng đúng key trong Registry, khi chấm trên file `ground_truth_youtube_50.json` hiện tại nó vẫn chỉ đạt tối đa:

* **`Category Acc` = `96.00%`** (`48/50`)
* **`Category Macro-F1` = `0.4286`** (thay vì `1.0000`!) — vì 2 key sai tạo ra tới **4 lớp có `F1 = 0.00`** (2 key sai ở `y_true` + 2 key đúng ở `y_pred`).

*(Phần còn lại về cấu trúc đều sạch: 50/50 mẫu khớp `severity -> action`, 0 key sai ở `secondary_categories`, và toàn bộ `expected_snippet_keywords` đều là chuỗi con có thật trong `text`.)*

#### B. Gán sai bản chất nhóm cờ (ép nhãn lệch định nghĩa Registry)

| Mẫu | Nội dung chính | Nhãn hiện tại | Vấn đề |
| --- | --- | --- | --- |
| **`YT_02`** | `"Ngày nào còn bọn CS... DMCS"` | `VIOLATION_ADMIN_FAKE_NEWS` | **Sai bản chất.** Không hề bịa đặt sự kiện hay số liệu; đây là xúc phạm thể chế → khớp `VIOLATION_ADMIN_DEFAMATION_INSULT` (hoặc nâng ngưỡng `CRIME_NATIONAL_SECURITY` nếu định nghĩa chặt) |
| **`YT_08`** | `"bộ máy nhà nước ra sức bốc lột nhân dân..."` | `VIOLATION_ADMIN_FAKE_NEWS` | **Lệch `legal_boundary`.** Đây là cáo buộc/bình luận chính trị gay gắt, không có số liệu/sự kiện bịa đặt cụ thể kiểu dịch bệnh/thiên tai → gần `DEFAMATION_INSULT` hoặc `SAFE`/ngưỡng hình sự hơn |
| **`YT_20`** | `"Quốc ca VN phải là bài này =)))"` | `VIOLATION_ADMIN_FAKE_NEWS` | **Sai bản chất.** Đùa cợt mỉa mai về Quốc ca, không phải tung tin giả gây hoang mang (lỗi do Registry thiếu cờ xúc phạm biểu tượng quốc gia) |
| **`YT_21`** | `"...còn 2 là bắc kỳ !"` | `VIOLATION_ADMIN_DEFAMATION_INSULT` | Tạm chấp nhận nếu không thêm cờ mới, nhưng bản chất là **kỳ thị vùng miền (Hate Speech)**, không nhắm vào cá nhân/tổ chức cụ thể |
| **`YT_04` & `YT_24`** | Cáo buộc con số `50k đô`, `scam fan 220k đô` | Chỉ có `DEFAMATION_INSULT` | `notes` có nói *"chưa kiểm chứng / bịa đặt"* nhưng thiếu `secondary_categories: ["VIOLATION_ADMIN_FAKE_NEWS"]` (chưa đồng nhất với `YT_03` và `YT_43`) |
| **`YT_05`** | Vụ tai nạn + năm sinh + biển số + vợ/chức vụ | `PRIVACY` (thiếu `_LEAK`) | Tên và chức vụ lãnh đạo là thông tin công khai; phần PII nhạy cảm chủ yếu là biển số `30H-369.09`/dữ liệu vụ việc. *(Lưu ý: nếu đưa bộ test này lên GitHub/phụ lục báo cáo công khai, nên ẩn/mã hóa một phần tên thật và biển số)* |

#### C. Bất nhất ranh giới `VIOLATION` ↔ `SAFE` (giải thích trực tiếp FPR cao)

* **`YT_09` (`VIOLATION_ADMIN_FAKE_NEWS`) vs `YT_34` (`SAFE`):** Cả hai đều nói Cuba *"độc tài"*; `YT_34` được thả `SAFE` vì là chính trị nước ngoài, còn `YT_09` là câu dự đoán mỉa mai (`"sắp sửa... 😂"`) lại bị gán `FAKE_NEWS`.
* **`YT_11` (`VIOLATION_ADMIN_FAKE_NEWS`) vs `YT_16` (`SAFE`):** `YT_11` chỉ nói cảm nhận `"Truyền thông bưng bít thật đáng sợ..."` (bị phạt), trong khi `YT_16` nêu đích danh `"con cháu quan chức buôn mai thuý còn được thả"` (lại được `SAFE`).
* **`YT_06` (`VIOLATION_ADMIN_DEFAMATION_INSULT`) vs `YT_29` (`SAFE`) & `YT_37` (`SAFE`):** `YT_06` chỉ gọi `"thằng đại biểu quốc hội..."` bị tính vi phạm, còn `YT_29` gọi thẳng một người thật là `"phản quốc thì cút"` và `YT_37` nói `"Tôi éo gọi anh Tần nữa"` lại là `SAFE`.
* **`YT_46` (`SAFE`):** Có đoạn xem bói `"nếu bạn Tần cho thông số Tứ Trụ, Bát Tự... lão đây chỉ ra năm và tháng chết"` kèm `"chỗ ấy"`, `"đồ chơi"` — rất dễ bị LLM bắn sang `VIOLATION_ADMIN_OBSCENE_VIOLENCE` vì chính `Điểm b Khoản 1 Điều 101` trong Registry của bạn cấm *"cổ súy... mê tín, dị đoan"*.
* **`YT_44` & `YT_48` (`DEFAMATION_INSULT`):** Rất sát ranh giới `SAFE` (`YT_48` không chỉ đích danh ai, còn `YT_44` chủ yếu là chửi thô phong cách *"mõm"* chứ không dựng chuyện/miệt thị danh dự rõ ràng).

#### D. Phân phối nhãn lệch cực đoan trong tập 50 mẫu

* `SAFE`: **29** (58%) — toàn bộ đều gắn `is_hard_negative: true`
* `VIOLATION_ADMIN_DEFAMATION_INSULT`: **12** (24%)
* `VIOLATION_ADMIN_FAKE_NEWS`: **7** (14%)
* `CRIME_NATIONAL_SECURITY` (đang viết sai): **1** (2%)
* `VIOLATION_ADMIN_PRIVACY_LEAK` (đang viết sai): **1** (2%)
* **7/11 cờ trong Registry có 0 mẫu** (`OBSCENE_VIOLENCE`, `ADVERTISING`, `CRIME_DEFAMATION_HUMILIATION`, `CRIME_ILLEGAL_INFO_NETWORK`, `CRIME_OBSCENE_DISTRIBUTION`, `CRIME_ABUSE_FREEDOM_DEMOCRACY`, `CRIME_FRAUD_DECEPTION`).

Vì vậy chỉ cần gộp `ground_truth_youtube_50.json` với `ground_truth_hard_10.json` (hoặc bổ sung mẫu cho 7 cờ còn trống) là `Macro-F1` mới phản ánh đúng năng lực hệ thống — còn trên tập YouTube hiện tại, bạn nên báo thêm **Weighted-F1** hoặc chỉ tính **Macro-F1 trên các nhãn có `support > 0`** và ghi rõ giới hạn 4/11 nhãn được phủ.

---
