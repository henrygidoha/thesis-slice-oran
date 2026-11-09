# Kế Hoạch Đăng Ký Trước Thử Nghiệm Online Độc Lập (Pre-Registration: Online Evaluation v2)

**Thời điểm đăng ký:** 2026-11-09T22:28:00+07:00  
**Tác giả:** Henry (Sinh viên thực hiện) & Hệ thống Phân tích Antigravity  
**Trạng thái mô hình:** ĐÓNG BĂNG HOÀN TOÀN (Frozen). Tuyệt đối không tái huấn luyện (no retrain), không tinh chỉnh trọng số, không sửa đổi mã nguồn mô hình hay mã tiền xử lý hiện có.

---

## 1. Băm Toàn Vẹn Mã Nguồn & Mô Hình (Cryptographic Hashes)

Tất cả các thành phần lõi được cố định và xác thực bằng thuật toán SHA-256 trước khi tiến hành bất kỳ thử nghiệm nào:

| Tệp Tin | Mục Đích | Băm SHA-256 |
| :--- | :--- | :--- |
| `models/slice_clf_v1.joblib` | Mô hình Random Forest 150 cây đã đóng băng | `890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0` |
| `run/tools/build_dataset.py` | Trích xuất đặc trưng offline & replay | `11db43adcbb2a300b8350751822ef4d1b4d351e8a69665ca78d73baed01596e7` |
| `run/tools/classify_db.py` | Đường suy luận trực tiếp online từ SQLite DB | `32ff9330d57fdc7ad6be04f06a52fb805601c424961b14c278dad4a7ac745a74` |

---

## 2. Quy Tắc Quyết Định Phân Loại (Decision Rule)

Tuân thủ nghiêm ngặt và chính xác 100% quy tắc đã mã hóa trong `classify_db.py`:
1. **Cổng lưu lượng (Traffic Gate):** Cửa sổ thời gian được xét chỉ khi tổng tốc độ cả hai chiều đạt tối thiểu:
   $$\text{Rate}_{\text{kbps}} = \frac{(\text{dl\_bytes\_per\_s} + \text{ul\_bytes\_per\_s}) \times 8}{1000} \ge 5.0\text{ kbps}$$
2. **Ngưỡng số cửa sổ tối thiểu:** Một UE chỉ được đưa ra nhãn quyết định phân loại khi tích lũy đủ $n \ge 3$ cửa sổ thỏa mãn cổng lưu lượng. Đơn vị không đạt $n \ge 3$ cửa sổ bị đánh dấu là BỎ QUA (`skipped`), tính là **SAI** (mẫu số giữ nguyên 54).
3. **Quy tắc bỏ phiếu (Voting Strategy):** Nhãn quyết định cuối cùng của UE là hàm đa số (`mode`) của tối đa **10 cửa sổ đầu tiên** thỏa mãn cổng lưu lượng (được sắp xếp theo thời gian thực `window_start_utc`).
4. **Xử lý giá trị khuyết (Missing Values):** Điền giá trị 0 cho mọi trường dữ liệu thiếu (`fillna(0.0)`).

---

## 3. Thiết Kế Thực Nghiệm & Phân Tầng (Experimental Design & Stratification)

- **Quy mô mẫu:** Tổng cộng 18 run thành công $\times$ 3 UE = **54 đơn vị đánh giá**.
- **Không gian hoán vị:** Mỗi run sử dụng 3 UE độc lập trong mạng 5G SA (OpenAirInterface Core + rfsim gNB + FlexRIC xApp). Lớp lưu lượng (eMBB, URLLC, mMTC) và hướng truyền (DL, UL, bidir) được hoán vị ngẫu nhiên hoàn toàn theo seed thông qua `perm_specs.py` và thuật toán sinh lưu lượng `iperf3`.
- **Hạt giống ngẫu nhiên (Seeds):**
  - Dải seed chính thức: **900 đến 917** (18 seed cho 18 run).
  - Dải seed dự phòng: **918 đến 920** (chỉ sử dụng thay thế khi có run bị hỏng do lỗi hạ tầng hệ thống).
  - Đã rà soát tự động toàn bộ codebase: Cả 21 seed từ 900 đến 920 đều **chưa từng được sử dụng** trong lịch sử dự án.
- **Phân tầng đánh giá (Stratification):**
  - **Tầng A (12 run — Seed 900 đến 911):** Sử dụng bộ sinh tham số gốc (`PLANSET=v2`) tương đương phân bố của tập kiểm thử gốc `batch_20261031_135310`:
    + eMBB: Tốc độ $300 - 20,000$ kbps, gói $500 - 1400$ Bytes, hướng DL/UL/Bidir.
    + URLLC: Tốc độ $50 - 1500$ kbps, gói $64 - 400$ Bytes, hướng DL/UL/Bidir.
    + mMTC: Tốc độ $2 - 300$ kbps, gói $20 - 200$ Bytes, hướng UL/DL/Bidir.
  - **Tầng B (6 run — Seed 912 đến 917):** Đánh giá vùng biên tranh chấp thực tế (vùng giao thoa đã phân tích trong A5):
    + URLLC: Tốc độ $250 - 350$ kbps, gói nhỏ $80 - 150$ Bytes.
    + mMTC: Tốc độ $200 - 294$ kbps (vùng cận trên của mMTC).
    + eMBB: Giữ nguyên dải sinh tải thông thường.

---

## 4. Chỉ Số Đánh Giá (Evaluation Metrics)

- **Chỉ số chính (Primary Metric):**
  - Độ chính xác ở mức đơn vị quyết định (Unit Accuracy): $k / 54$, kèm theo khoảng tin cậy 95% Clopper-Pearson $[CI_{low}, CI_{high}]$ (ghi rõ giả định các đơn vị độc lập).
  - Báo cáo riêng độ chính xác và CI 95% cho từng tầng: Tầng A ($k_A / 36$) và Tầng B ($k_B / 18$).
- **Chỉ số phụ (Secondary Metrics):**
  - Độ chính xác theo từng lớp dịch vụ: eMBB, URLLC, mMTC (kèm ma trận nhầm lẫn Confusion Matrix).
  - Độ chính xác ở mức cửa sổ (Window-level Accuracy).
- **Mốc đối chiếu tham chiếu (Baselines):**
  - Mốc mô hình gốc trên tập perm18 cũ: **48/54 (88.89%)** [77.37%, 95.81%].
  - Mốc bộ luật ngưỡng đơn giản (Rule-based): **42/54 (77.78%)** [64.40%, 88.02%].

---

## 5. Quy Tắc Loại Trừ & Tính Khách Quan Khoa Học (Exclusion Criteria & Integrity)

1. **Điều kiện môi trường nghiêm ngặt trước mỗi run:**
   - Trạng thái CPU: `governor = performance`.
   - Trạng thái tiến trình: `chrome = 0` (không có tiến trình Google Chrome nền làm nhiễu lịch biểu CPU).
   - Nếu điều kiện không đạt, hệ thống dừng lại và ghi nhận cảnh báo.
2. **Quy tắc loại trừ run:**
   - **CHỈ loại trừ run khi xảy ra sự cố hạ tầng hệ thống khách quan:**
     + UE không attach được vào mạng lõi 5G (lỗi RRC/NAS).
     + gNB hoặc RIC tiến trình bị đổ vỡ (crash / abort / core dump).
     + Hết thời gian chờ cấp quyền quản trị (`sudo timeout`).
   - Mọi lần thử bị loại trừ phải được ghi lại đầy đủ mã lỗi, thời điểm và nguyên nhân cụ thể trong báo cáo.
   - **TUYỆT ĐỐI KHÔNG loại trừ run dựa trên kết quả phân loại (không p-hacking).**
3. **Tính bất biến của mô hình:**
   - Không chạy lại một run chỉ vì kết quả phân loại không tốt.
   - Không sử dụng kết quả kiểm thử online để điều chỉnh mô hình hoặc thay đổi ngưỡng.
   - Báo cáo trung thực số liệu đo được, chỉ mô tả khách quan và không suy diễn vượt quá dữ liệu thực nghiệm.
