# Báo Cáo Phân Tích Offline Toàn Diện Cho Khóa Luận (Bản Cập Nhật Bổ Sung)
**Ngày thực hiện:** 2026-11-09  
**Người thực hiện:** Hệ thống Phân tích Offline Antigravity  
**Tập dữ liệu:** 
- Huấn luyện (Train): `batch_20261029_223406` (30 run gán cứng "hard", 90 đơn vị = 30 run x 3 UE)
- Kiểm thử (Test): `batch_20261031_135310` (18 run hoán vị "perm", 54 đơn vị = 18 run x 3 UE)
- Random Seed: `random_state = 0` (cố định trên toàn bộ mô hình và kiểm định)

---

## 1. Kiểm Tra Điều Kiện Môi Trường & Dữ Liệu
- **Tập huấn luyện thực tế:** `slice_clf_v1` được train từ `dataset_v2.csv` (fallback `dataset.csv`) của các run trong batch_log.tsv batch 223406, 4749 hàng, 33 đặc trưng (`run/tools/train_save.py:6,12-14`, `results/train_save.out`). `run/data/dataset_all.csv` (batch v1 160554) KHÔNG dùng để huấn luyện mô hình này. sha256 mô hình: 890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0.
- **Tách biệt dữ liệu:** Giao giữa danh sách run của tập train và test là **rỗng** (`train ∩ test = ∅`). Không có sự rò rỉ dữ liệu giữa 2 tập.
- **Dữ liệu `dataset_v2.csv`:** Trong 30 run train, dữ liệu lưu dưới tên `dataset_v2.csv` (và `dataset.csv`). Trong 18 run test perm18, dữ liệu chứa đầy đủ 64 cột (gồm 33 đặc trưng base và 13 đặc trưng burstiness v2) và được lưu trực tiếp dưới tên `dataset.csv`.
- **CPU Frequency Governor & Trạng thái nền trong các lần chạy online:**
  - `results/cl10_n10_20261103_1547.out` (7/10): `governor = performance`, `chrome = 4`.
  - `results/cl10_n10_rep1_20261103_1750.out` (10/10): `governor = performance, chrome = 0`.
  - `results/cl10_n10_rep2_20261103_1759.out` (8/10): `governor = performance, chrome = 0`.
  - `results/cl10_n6_rep2_20261103_1721.out`: **Chạy dở do lỗi `sudo: timed out reading password`**, tiến trình dừng ngay bước khởi tạo, không có dữ liệu đo cuối cùng nên bị loại khỏi thống kê.
  - `results/cl10_n10_after_down_20261106_0031.out` (7/10): `governor = powersave, chrome = 9` (không đưa vào bảng chính do cấu hình tiết kiệm điện).
  - `results/cl10_live2_n3_20261107_1342.out` (2/3): `governor = powersave, chrome = 4`.
  - *Nhận xét về điều kiện môi trường:* Cả 3 lần chạy chính thức của kịch bản $N=10$ đều được thực hiện dưới `governor = performance`. Do lần đạt 10/10 (`175038`) và lần đạt 8/10 (`175903`) đều có `chrome = 0` và cùng chế độ CPU performance, **nguyên nhân dao động kết quả giữa các lần chạy (7/10, 10/10, 8/10) hiện chưa xác định**; không có cơ sở thực nghiệm để quy kết dao động này do tiến trình Chrome hay tải CPU.

---

## 2. Phần 1: Ma Trận Nhầm Lẫn & Độ Chính Xác Từng Run (Perm18)
*Ghi chú thống kê:* Khoảng tin cậy 95% Clopper-Pearson được tính ở mức đơn vị (run, UE) giả định các đơn vị độc lập. Do các run thực tế sử dụng chung một bộ tham số sinh tải, khoảng tin cậy thực tế có thể rộng hơn.

### Ma trận nhầm lẫn (Counts và Tỷ lệ theo hàng):
```
                 pred_1 (eMBB)       pred_2 (URLLC)       pred_3 (mMTC)
true_1 (eMBB)     17 (94.44%)          1 ( 5.56%)           0 ( 0.00%)
true_2 (URLLC)     2 (11.11%)         15 (83.33%)           1 ( 5.56%)
true_3 (mMTC)      0 ( 0.00%)          2 (11.11%)          16 (88.89%)
```
*Đối chiếu số cũ:* Kết quả trùng khớp 100% với số liệu cũ đã công bố: `17/1/0`, `2/15/1`, `0/2/16`.

### Độ chính xác theo lớp và tổng thể:
| Lớp Dịch Vụ | Số Đơn Vị Đúng (k) | Tổng Số Đơn Vị (n) | Độ Chính Xác (Accuracy) | CI 95% Clopper-Pearson |
| :--- | :---: | :---: | :---: | :---: |
| **eMBB (Slice 1)** | 17 | 18 | **94.44%** | [72.71%, 99.86%] |
| **URLLC (Slice 2)** | 15 | 18 | **83.33%** | [58.58%, 96.42%] |
| **mMTC (Slice 3)** | 16 | 18 | **88.89%** | [65.29%, 98.62%] |
| **TỔNG CỘNG** | **48** | **54** | **88.89%** | **[77.37%, 95.81%]** |

### Độ chính xác từng run (3 UE/run):
- 12 run đạt độ chính xác tuyệt đối **3/3 (100.0%)**: R1, R2, R3, R4, R5, R6, R8, R10, R11, R13, R15, R16.
- 6 run sai đúng 1 đơn vị, đạt **2/3 (66.67%)**:
  1. `20261031_141359_multi3ue` (R7): UE1 (URLLC bidir rate 1389k pkt 68) đoán nhầm thành eMBB (1).
  2. `20261031_142020_multi3ue` (R9): UE3 (URLLC bidir rate 274k pkt 106) đoán nhầm thành mMTC (3).
  3. `20261031_142952_multi3ue` (R12): UE2 (mMTC bidir rate 166k pkt 153) đoán nhầm thành URLLC (2).
  4. `20261031_143612_multi3ue` (R14): UE1 (URLLC bidir rate 1347k pkt 74) đoán nhầm thành eMBB (1).
  5. `20261031_144543_multi3ue` (R17): UE1 (eMBB UL rate 3455k pkt 609) đoán nhầm thành URLLC (2).
  6. `20261031_144854_multi3ue` (R18): UE2 (mMTC DL rate 162k pkt 178) đoán nhầm thành URLLC (2).

---

## 3. Phần 2: So Sánh Baselines & Ablation Đặc Trưng

Tất cả mô hình được fit DUY NHẤT trên tập train `batch_20261029_223406` (chuẩn hóa bằng `StandardScaler` nếu cần) và đánh giá trên 54 đơn vị của tập test `batch_20261031_135310` theo đúng quy tắc quyết định online (Cổng traffic > 5 kbps, n >= 3, mode 10 cửa sổ đầu, fillna=0.0).

| STT | Danh Mục | Cấu Hình / Mô Hình | Số Đặc Trưng | Accuracy Cửa Sổ | Accuracy Đơn Vị (k/n) | CI 95% Clopper-Pearson |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: |
| 1 | Baseline | **Luật ngưỡng đơn giản (Rule-based)** | 4 | 77.72% | **77.78% (42/54)** | [64.40%, 87.96%] |
| 2 | Baseline | **k-Nearest Neighbors (k=5)** | 33 | 88.02% | **87.04% (47/54)** | [75.10%, 94.63%] |
| 3 | Baseline | **SVM (RBF Kernel, C=1.0)** | 33 | 87.13% | **88.89% (48/54)** | [77.37%, 95.81%] |
| 4 | Baseline | **MLP nhỏ (64, 32 units)** | 33 | 86.47% | **87.04% (47/54)** | [75.10%, 94.63%] |
| 5 | Baseline | **Logistic Regression (L2)** | 33 | 87.09% | **87.04% (47/54)** | [75.10%, 94.63%] |
| 6 | Baseline | **Random Forest (slice_clf_v1)** | 33 | 88.81% | **88.89% (48/54)** | **[77.37%, 95.81%]** |
| 7 | Ablation | **Bỏ nhóm hướng (loại 28 đặc trưng dl/ul/tx/rx)** | 5 | 86.20% | **88.89% (48/54)** | [77.37%, 95.81%] |
| 8 | Ablation | **Chỉ đặc trưng tổng hợp không phân hướng** | 8 | 87.64% | **87.04% (47/54)** | [75.10%, 94.63%] |
| 9 | Ablation | **Chỉ đặc trưng kích thước gói** | 2 | 85.03% | **85.19% (46/54)** | [72.88%, 93.38%] |
| 10 | Ablation | **Chỉ đặc trưng tốc độ (Bytes/s, Pkt/s)** | 4 | 84.55% | **85.19% (46/54)** | [72.88%, 93.38%] |
| 11 | Ablation | **Bỏ nhóm HARQ** | 31 | 89.22% | **88.89% (48/54)** | [77.37%, 95.81%] |
| 12 | Ablation | **Bỏ nhóm PRB / TBS** | 26 | 89.29% | **88.89% (48/54)** | [77.37%, 95.81%] |
| 13 | Ablation | **Bỏ nhóm BSR / PHR** | 30 | 87.57% | **87.04% (47/54)** | [75.10%, 94.63%] |
| 14 | Ablation | **Bỏ nhóm RLC** | 24 | 86.78% | **87.04% (47/54)** | [75.10%, 94.63%] |
| 15 | Ablation | **Bỏ nhóm PDCP** | 23 | 86.23% | **85.19% (46/54)** | [72.88%, 93.38%] |

---

### A1. Danh Sách Đặc Trưng Chi Tiết Của Các Cấu Hình Hướng
- **Cấu hình Bỏ nhóm hướng (5 đặc trưng):**
  Cấu hình này loại bỏ 28 đặc trưng gắn nhãn phân tách theo chiều tải (`dl_*`, `ul_*`, `d_dl_*`, `d_ul_*`, `d_txsdu*`, `d_rxsdu*`, `d_txpdu*`, `d_rxpdu*`) từ 33 đặc trưng base của mô hình `slice_clf_v1`. Tập đặc trưng còn lại gồm chính xác **5 đặc trưng**:
  1. `phr_mean` (Power Headroom trung bình)
  2. `bsr_mean` (Buffer Status Report trung bình)
  3. `bsr_max` (Buffer Status Report tối đa)
  4. `txbuf_occ_bytes_mean` (Độ chiếm dụng hàng đợi phát trung bình tại gNB)
  5. `txbuf_occ_bytes_max` (Độ chiếm dụng hàng đợi phát tối đa tại gNB)
  
  *(Lưu ý ngữ nghĩa giao thức: Dù đã loại 28 đặc trưng gắn nhãn dl/ul, cấu hình này vẫn còn `bsr` do UE đo và báo cáo theo chiều UL và `txbuf_occ` là hàng đợi phát của trạm theo chiều DL, nên không đảm bảo hoàn toàn vô hướng về mặt bản chất giao thức vô tuyến).*

- **Cấu hình Tổng hợp không phân hướng (8 đặc trưng tổng hợp vô hướng):**
  Gồm 3 đặc trưng tổng hợp cả 2 chiều cộng với 5 đặc trưng tầng MAC/RLC vô hướng:
  1. `tot_bytes_per_s` ($= dl\_bytes\_per\_s + ul\_bytes\_per\_s$)
  2. `tot_pkt_per_s` ($= dl\_pkt\_per\_s + ul\_pkt\_per\_s$)
  3. `tot_mean_pkt_size` ($= tot\_bytes\_per\_s / tot\_pkt\_per\_s$)
  4. `phr_mean`
  5. `bsr_mean`
  6. `bsr_max`
  7. `txbuf_occ_bytes_mean`
  8. `txbuf_occ_bytes_max`

---

### A2. Bảng Chéo Hướng Truyền (`meta_direction`) $\times$ Lớp Dịch Vụ
Số lượng đơn vị (UE x Run) phân bổ theo hướng truyền trong siêu dữ liệu thực nghiệm:

- **Tập Train `batch_20261029_223406` (30 run gán cứng, 90 đơn vị):**
  | Hướng Truyền | eMBB | mMTC | URLLC | Tổng |
  | :--- | :---: | :---: | :---: | :---: |
  | **bidir** (hai chiều) | 6 | 6 | 11 | **23** |
  | **dl** (chiều xuống) | 20 | 6 | 11 | **37** |
  | **ul** (chiều lên) | 4 | 18 | 8 | **30** |
  | **Tổng** | **30** | **30** | **30** | **90** |

- **Tập Test `batch_20261031_135310` (18 run hoán vị perm18, 54 đơn vị):**
  | Hướng Truyền | eMBB | mMTC | URLLC | Tổng |
  | :--- | :---: | :---: | :---: | :---: |
  | **bidir** (hai chiều) | 2 | 3 | 8 | **13** |
  | **dl** (chiều xuống) | 10 | 1 | 7 | **18** |
  | **ul** (chiều lên) | 6 | 14 | 3 | **23** |
  | **Tổng** | **18** | **18** | **18** | **54** |

---

### A3. Giải Thích Chênh Lệch Độ Chính Xác Của Cấu Hình "Chỉ Tốc Độ" (97.8% vs 85.19%)
- **Hiện tượng:** Một số tài liệu sơ bộ ghi nhận độ chính xác của "chỉ tốc độ" là **97.8%**, trong khi đánh giá trên tập kiểm thử hoán vị `perm18` đạt **85.19% (46/54 đơn vị)**.
- **Nguồn gốc con số 97.8%:**
  Trong toàn bộ kho mã nguồn và nhật ký lưu trữ chính thức (`results/final_eval.out`, `results/final_eval_perm18only.out`), không có sẵn tệp kết quả nào chứa con số 97.8%. Nguồn của con số này là phép thử inline chạy trong phiên làm việc trước đây: sử dụng Random Forest với **MỘT đặc trưng duy nhất là tổng tốc độ** (`tot_bytes = dl_bytes_per_s + ul_bytes_per_s`), đánh giá bằng GroupKFold(5) theo run, trên tập dữ liệu `run/data/dataset_all.csv` của batch v1 (`batch_20261028_160554`), ở **mức cửa sổ thời gian**.
- **Kết quả tái lập:**
  Phép thử này đã được tái lập thành công từ tệp dữ liệu `run/data/dataset_all.csv` (kết quả lưu tại `results/rate_only_v1_repro.out`). Kết quả GroupKFold 5-fold trên 4884 cửa sổ traffic đạt độ chính xác trung bình đúng **0.977846 (97.78% ~ 97.8%)**.
- **Nguyên nhân chênh lệch giữa 97.8% và 85.19%:**
  1. **Số đo trên v1 (4884 cửa sổ traffic):** tổng tốc độ đo được của eMBB là 2721–20493 kbps, URLLC 281–2604 kbps, mMTC 3–70 kbps. Hai lớp eMBB và URLLC không chồng lấn về tốc độ đo được nhưng chỉ cách nhau khoảng 117 kbps. Trong GroupKFold(5), 108/4884 cửa sổ bị đoán sai, tập trung ở đúng 2 run biên (mỗi run 54 cửa sổ): một run URLLC 2561–2604 kbps bị đoán eMBB, một run eMBB 2721–2730 kbps bị đoán URLLC. Tốc độ URLLC đo được xấp xỉ gấp đôi tốc độ đặt (trung vị 949 so với 466 kbps) do iperf3 --bidir đặt tốc độ mỗi chiều. Phép so sánh với 85.19% vẫn lẫn ba yếu tố (1 so với 4 đặc trưng, v1 so với v2, mức cửa sổ so với mức đơn vị), nên chỉ mô tả, không kết luận nhân quả.
  2. **Khác biệt về mức độ đánh giá:** Con số 97.78% được đo ở **mức cửa sổ (window-level)** trên 4884 cửa sổ thời gian. Trong khi đó, con số 85.19% được đo ở **mức đơn vị UE (unit-level)** (46/54 đơn vị) sau khi qua cổng lưu lượng $\ge 5$ kbps và bỏ phiếu đa số trên 10 cửa sổ đầu tiên.

---

### A4. Kiểm Định McNemar Chính Xác & Phân Tích 6 Đơn Vị RF Sai

#### Bảng kiểm định McNemar chính xác (2-sided binomial test) so với `slice_clf_v1` (54 đơn vị):
- $b$: Số đơn vị `slice_clf_v1` dự đoán Đúng nhưng Mô hình so sánh dự đoán Sai.
- $c$: Số đơn vị `slice_clf_v1` dự đoán Sai nhưng Mô hình so sánh dự đoán Đúng.
- Cặp bất đồng: $b + c$.
- $p$-value McNemar: Tính bằng phân phối nhị thức chính xác 2 phía: $2 \times \sum_{i=0}^{\min(b,c)} \binom{b+c}{i} 0.5^{b+c}$.

| Mô Hình So Sánh | Đúng | Sai | b (RF đúng, M sai) | c (RF sai, M đúng) | Cặp Bất Đồng (b+c) | p-value McNemar |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Luật ngưỡng đơn giản** | 42 | 12 | 9 | 3 | 12 | **0.1460** |
| **k-Nearest Neighbors (k=5)** | 47 | 7 | 2 | 1 | 3 | **1.0000** |
| **SVM (RBF Kernel)** | 48 | 6 | 1 | 1 | 2 | **1.0000** |
| **MLP (64, 32 units)** | 47 | 7 | 2 | 1 | 3 | **1.0000** |
| **Logistic Regression** | 47 | 7 | 4 | 3 | 7 | **1.0000** |
| **Bỏ nhóm hướng** | 48 | 6 | 4 | 4 | 8 | **1.0000** |
| **Tổng hợp không phân hướng** | 47 | 7 | 5 | 4 | 9 | **1.0000** |
| **Chỉ kích thước gói** | 46 | 8 | 5 | 3 | 8 | **0.7266** |
| **Chỉ tốc độ** | 46 | 8 | 3 | 1 | 4 | **0.6250** |
| **Bỏ nhóm HARQ** | 48 | 6 | 0 | 0 | 0 | **1.0000** |
| **Bỏ nhóm PRB / TBS** | 48 | 6 | 0 | 0 | 0 | **1.0000** |
| **Bỏ nhóm BSR / PHR** | 47 | 7 | 1 | 0 | 1 | **1.0000** |
| **Bỏ nhóm RLC** | 47 | 7 | 1 | 0 | 1 | **1.0000** |
| **Bỏ nhóm PDCP** | 46 | 8 | 2 | 0 | 2 | **0.5000** |

*Kết luận thống kê:* **Tất cả các mô hình và cấu hình ablation đều có $p \ge 0.146$ (lớn hơn ngưỡng ý nghĩa $\alpha = 0.05$)**. Theo nguyên tắc thống kê, khi $p \ge 0.05$, **không phát hiện khác biệt có ý nghĩa thống kê; tuy nhiên với cỡ mẫu 54 đơn vị, kiểm định có công suất thống kê thấp (low statistical power), do đó không thể kết luận các mô hình là tương đương nhau**. 
Riêng đối với so sánh giữa **Luật ngưỡng đơn giản (42/54)** và **Random Forest (48/54)** ($p = 0.1460$), **không thể kết luận mô hình Machine Learning tốt hơn luật ngưỡng** về mặt ý nghĩa thống kê trên tập dữ liệu này.

#### Bảng dự đoán chi tiết tại 6 đơn vị Random Forest dự đoán sai:
Ký hiệu: (v) = Dự đoán Đúng; (x) = Dự đoán Sai.  
Nhãn: 1 = eMBB, 2 = URLLC, 3 = mMTC.

| Đơn Vị (Run & UE) | Lớp Thật | RF Base | Luật Ngưỡng | kNN | SVM | MLP | LogReg | Bỏ Hướng | Tổng Hợp | Chỉ Kích Thước | Chỉ Tốc Độ | Bỏ HARQ | Bỏ PRB | Bỏ BSR | Bỏ RLC | Bỏ PDCP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `141359_multi3ue_1` | **2** | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 3 (x) | 2 (v) | 2 (v) | 2 (v) | 3 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) |
| `142020_multi3ue_3` | **2** | 3 (x) | 3 (x) | 3 (x) | 3 (x) | 3 (x) | 3 (x) | 2 (v) | 3 (x) | 2 (v) | 3 (x) | 3 (x) | 3 (x) | 3 (x) | 3 (x) | 3 (x) |
| `142952_multi3ue_2` | **3** | 2 (x) | 3 (v) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 3 (v) | 3 (v) | 3 (v) | 3 (v) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) |
| `143612_multi3ue_1` | **2** | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 2 (v) | 2 (v) | 2 (v) | 3 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) | 1 (x) |
| `144543_multi3ue_1` | **1** | 2 (x) | 1 (v) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 1 (v) | 1 (v) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) |
| `144854_multi3ue_2` | **3** | 2 (x) | 3 (v) | 3 (v) | 3 (v) | 3 (v) | 3 (v) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) | 2 (x) |

*Nhận xét:* **KHÔNG PHẢI MÔ HÌNH NÀO CŨNG SAI CẢ 6 ĐƠN VỊ ĐÓ.**
- Cấu hình "Bỏ nhóm hướng" dự đoán đúng **4/6 đơn vị** mà RF sai (`141359_1`, `142020_3`, `142952_2`, `143612_1`), nhưng lại đoán sai 4 đơn vị khác mà RF đoán đúng.
- Cấu hình "Tổng hợp không phân hướng" dự đoán đúng 4/6 đơn vị mà RF sai (`141359_1`, `142952_2`, `143612_1`, `144543_1`).
- Mô hình "Luật ngưỡng" dự đoán đúng 3/6 đơn vị (`142952_2`, `144543_1`, `144854_2`).
- Mô hình SVM, kNN, MLP dự đoán đúng đơn vị `144854_2`.
- Các mô hình ablation bỏ 1 nhóm đặc trưng (HARQ, PRB, BSR, RLC, PDCP) có hành vi tương tự RF gốc, sai hoàn toàn ở cả 6 đơn vị này.

---

### Nhận Xét Tổng Hợp Về Ablation Hướng & Nhóm Đặc Trưng
1. Khi loại bỏ toàn bộ các đặc trưng phân tách theo hướng truyền (cấu hình còn 5 đặc trưng nguyên bản hoặc 8 đặc trưng tổng hợp vô hướng), độ chính xác đơn vị đạt lần lượt **88.89% (48/54, CI [77.37%, 95.81%])** và **87.04% (47/54, CI [75.10%, 94.63%])**.
2. So với mô hình gốc `slice_clf_v1` (48/54 đơn vị, 88.89%), chênh lệch $\le 2$ đơn vị, khoảng tin cậy 95% hoàn toàn chồng lặp, và kiểm định McNemar chính xác 2 phía cho $p = 1.000$ (không phát hiện khác biệt; với 54 đơn vị kiểm định có công suất thấp, không kết luận tương đương).
3. Khi loại bỏ từng nhóm đặc trưng giao thức (HARQ, PRB/TBS, BSR/PHR, RLC, PDCP), độ chính xác đơn vị dao động từ 85.19% đến 88.89% (chênh lệch $\le 2$ đơn vị so với mô hình đầy đủ, McNemar $p \ge 0.500$; không phát hiện khác biệt; với 54 đơn vị kiểm định có công suất thấp, không kết luận tương đương).

---

## 4. Phần 3: Độ Chính Xác Theo Số Lượng Cửa Sổ Quan Sát ($k$)

| Số Cửa Sổ ($k$) | Số Đơn Vị Quyết Định | Số Đơn Vị Đúng | Tổng Số Đơn Vị | Độ Chính Xác (Accuracy) | CI 95% Clopper-Pearson | Độ Trễ Tích Lũy Lý Thuyết |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **k = 1** | 54 | 45 | 54 | **83.33%** | [70.71%, 92.08%] | 1.0 giây |
| **k = 2** | 54 | 50 | 54 | **92.59%** | [82.11%, 97.94%] | 2.0 giây |
| **k = 3** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 3.0 giây |
| **k = 4** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 4.0 giây |
| **k = 5** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 5.0 giây |
| **k = 6** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 6.0 giây |
| **k = 7** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 7.0 giây |
| **k = 8** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 8.0 giây |
| **k = 9** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 9.0 giây |
| **k = 10** | 54 | 48 | 54 | **88.89%** | [77.37%, 95.81%] | 10.0 giây |

### Đánh giá độ trễ và số cửa sổ quan sát:
1. **Ràng buộc quy tắc quyết định:** Việc xem xét $k=1$ hoặc $k=2$ thực chất **trái với quy tắc quyết định $n \ge 3$** được thiết kế trong xApp (`classify_db.py`), vốn yêu cầu tối thiểu 3 cửa sổ hợp lệ để tránh phán đoán sai khi lưu lượng mới khởi tạo.
2. **Biến động ngẫu nhiên:** Độ chính xác tại $k=2$ (50/54) cao hơn $k=3$ (48/54) đúng 2 đơn vị; mức chênh lệch này hoàn toàn nằm trong biên độ nhiễu thống kê trên mẫu 54 đơn vị và các khoảng tin cậy 95% chồng lặp nhau.
3. **Giới hạn kiểm chứng thực tế:** Nhận định "quyết định sau 3 giây" chỉ là suy luận từ phân tích ngoại tuyến trên các cửa sổ 1.0 giây lưu sẵn. Trong thí nghiệm vòng kín thực tế (`cl10.sh`), hệ thống thu thập đủ **20 giây lưu lượng** rồi mới thực hiện phân loại và kích hoạt điều khiển; việc rút ngắn thời gian quyết định xuống 3 giây **chưa từng được đo đạc và kiểm chứng trong vòng điều khiển kín (closed-loop)**.

---

## 5. Phần 4: Phân Tích Thực Nghiệm Đa UE Vòng Kín ($N=10$ và $N=6$)

Dữ liệu được trích xuất trực tiếp từ các cơ sở dữ liệu thực nghiệm tương ứng:
- **3 lần chạy $N=10$:** `154744` (7/10), `175038` (10/10), `175903` (8/10).
- **4 lần chạy $N=6$:** `151446` (4/6), `171514` (4/6), `173520` (4/6), `174113` (4/6).

### Bảng tóm tắt kết quả theo từng UE:
*(Phiếu bầu: [Lớp 1, Lớp 2, Lớp 3] trong 10 cửa sổ đầu; Percentile tính so với phân bố tập Train)*

#### 1. Lần chạy $N=10$, Mã `154744` (Kết quả 7/10 đúng):
- **UE1 (eMBB):** Phiếu [10, 0, 0] $\rightarrow$ Nhãn 1 (ĐÚNG) | Rate: 8210 kbps (pct_u: 100%, pct_m: 100%) | Pkt: 1232B (pct_u: 100%, pct_m: 100%)
- **UE2 (URLLC):** Phiếu [0, 2, 8] $\rightarrow$ Nhãn 3 (**SAI**) | Rate: 790 kbps (pct_u: 52.9%, pct_m: 100%) | Pkt: 132B (**pct_u: 3.2%**, **pct_m: 49.9%**)
- **UE3 (mMTC):** Phiếu [0, 0, 10] $\rightarrow$ Nhãn 3 (ĐÚNG) | Rate: 42 kbps (pct_u: 0.0%, pct_m: 3.4%) | Pkt: 112B (pct_u: 3.2%, pct_m: 38.9%)
- **UE4 (eMBB):** Phiếu [10, 0, 0] $\rightarrow$ Nhãn 1 (ĐÚNG) | Rate: 8210 kbps (pct_u: 100%, pct_m: 100%) | Pkt: 1232B (pct_u: 100%, pct_m: 100%)
- **UE5 (URLLC):** Phiếu [0, 3, 7] $\rightarrow$ Nhãn 3 (**SAI**) | Rate: 791 kbps (pct_u: 52.9%, pct_m: 100%) | Pkt: 132B (**pct_u: 3.2%**, **pct_m: 49.9%**)
- **UE6 (mMTC):** Phiếu [0, 0, 10] $\rightarrow$ Nhãn 3 (ĐÚNG) | Rate: 42 kbps (pct_u: 0.0%, pct_m: 3.4%) | Pkt: 112B (pct_u: 3.2%, pct_m: 38.9%)
- **UE7 (eMBB):** Phiếu [10, 0, 0] $\rightarrow$ Nhãn 1 (ĐÚNG) | Rate: 8210 kbps (pct_u: 100%, pct_m: 100%) | Pkt: 1232B (pct_u: 100%, pct_m: 100%)
- **UE8 (URLLC):** Phiếu [0, 3, 7] $\rightarrow$ Nhãn 3 (**SAI**) | Rate: 793 kbps (pct_u: 52.9%, pct_m: 100%) | Pkt: 132B (**pct_u: 3.2%**, **pct_m: 49.9%**)
- **UE9 (mMTC):** Phiếu [0, 0, 10] $\rightarrow$ Nhãn 3 (ĐÚNG) | Rate: 42 kbps (pct_u: 0.0%, pct_m: 3.4%) | Pkt: 112B (pct_u: 3.2%, pct_m: 38.9%)
- **UE10 (eMBB):** Phiếu [10, 0, 0] $\rightarrow$ Nhãn 1 (ĐÚNG) | Rate: 8210 kbps (pct_u: 100%, pct_m: 100%) | Pkt: 1232B (pct_u: 100%, pct_m: 100%)

#### 2. Lần chạy $N=10$, Mã `175038` (Kết quả 10/10 đúng):
- **UE1, 4, 7, 10 (eMBB):** ĐÚNG 4/4 (Nhãn 1, 10 phiếu bầu).
- **UE3, 6, 9 (mMTC):** ĐÚNG 3/3 (Nhãn 3, 9-10 phiếu bầu).
- **UE2 (URLLC):** Phiếu [0, 8, 2] $\rightarrow$ Nhãn 2 (ĐÚNG) | Rate: 780 kbps | Pkt: 132B
- **UE5 (URLLC):** Phiếu [0, 7, 3] $\rightarrow$ Nhãn 2 (ĐÚNG) | Rate: 789 kbps | Pkt: 132B
- **UE8 (URLLC):** Phiếu [0, 8, 2] $\rightarrow$ Nhãn 2 (ĐÚNG) | Rate: 789 kbps | Pkt: 132B

#### 3. Lần chạy $N=10$, Mã `175903` (Kết quả 8/10 đúng):
- **UE1, 4, 7, 10 (eMBB):** ĐÚNG 4/4 (Nhãn 1, 10 phiếu bầu).
- **UE3, 6, 9 (mMTC):** ĐÚNG 3/3 (Nhãn 3, 10 phiếu bầu).
- **UE2 (URLLC):** Phiếu [0, 4, 6] $\rightarrow$ Nhãn 3 (**SAI**).
- **UE5 (URLLC):** Phiếu [0, 6, 4] $\rightarrow$ Nhãn 2 (ĐÚNG).
- **UE8 (URLLC):** Phiếu [0, 4, 6] $\rightarrow$ Nhãn 3 (**SAI**).

#### 4. Cả 4 lần chạy $N=6$ (`151446`, `171514`, `173520`, `174113` - Đều đạt 4/6 đúng):
Trong tất cả 4 lần chạy của $N=6$:
- **UE1, UE4 (eMBB):** 10/10 phiếu bầu Lớp 1 $\rightarrow$ ĐÚNG 100% (2/2).
- **UE3, UE6 (mMTC):** 10/10 phiếu bầu Lớp 3 $\rightarrow$ ĐÚNG 100% (2/2).
- **UE2, UE5 (URLLC):** 10/10 phiếu bầu Lớp 3 $\rightarrow$ **SAI 100% (0/2, đoán nhầm thành mMTC)**.

#### Bản chất nguyên nhân phân loại nhầm URLLC thành mMTC:
- Trong lệnh cấu hình `cl10.sh`, lưu lượng URLLC được thiết lập là `-b 300K -l 100 --bidir`.
- Giá trị đo thực tế ghi nhận kích thước gói trung vị là **132 Bytes**.
- Khi so sánh với phân bố thực tế của tập huấn luyện (Train `batch_20261029_223406`):
  - Kích thước gói tin của lớp URLLC đo được trong tập train có phân bố: tối thiểu 107.0B, $p_5 = 136.0\text{B}$, $p_{25} = 212.0\text{B}$, trung vị $p_{50} = 289.0\text{B}$, $p_{75} = 368.0\text{B}$, $p_{95} = 396.0\text{B}$, tối đa 400.0B.
  - Do đó, giá trị **132 Bytes nằm ở vùng đuôi cực thấp (percentile thứ 3.2%, dưới cả $p_5 = 136\text{B}$)** của phân bố URLLC trong tập train.
  - Ngược lại, trong phân bố mMTC của tập train, kích thước gói có trung vị $p_{50} = 130.0\text{B}$ ($p_5 = 57\text{B}$, $p_{95} = 211\text{B}$), nên kích thước **132 Bytes nằm ngay tại percentile thứ 50.0% (chính giữa trung vị)** của lớp mMTC.
  - Tốc độ đo ~790 kbps (percentile 52,9 của URLLC train, 100 của mMTC train) là điển hình cho URLLC; chỉ kích thước gói 132B là bất thường. Giả thuyết kích thước gói kéo dự đoán về mMTC chưa được kiểm chứng.
- Do đó, khi gặp kích thước gói 132 Bytes, mô hình phân loại có xu hướng bỏ phiếu áp đảo cho mMTC (lớp 3). 
- Về sự dao động giữa các lần chạy (7/10, 10/10, 8/10), do cả lần 10/10 và 8/10 đều có `chrome = 0` và cùng chạy `governor = performance`, **nguyên nhân dao động giữa các lần chạy hiện chưa xác định**.

---

## 6. Hạn Chế Kỹ Thuật & Những Việc Cần RAN Thật
Các nội dung phân tích trên hoàn toàn thực hiện offline dựa trên dữ liệu đã thu thập. Các hạn chế kỹ thuật và định hướng kiểm chứng thực nghiệm gồm:
1. **Rủi ro phân loại nhầm URLLC thành eMBB gây bóp tài nguyên (Cap nhầm):**
   Trong kết quả replay trên tập kiểm thử 18 run hoán vị (`perm18`), có **2/18 đơn vị URLLC bị đoán nhầm thành eMBB** (Lớp 1) (`20261031_141359_multi3ue_1` và `20261031_143612_multi3ue_1`). Trong vòng điều khiển kín thực tế, việc phân loại nhầm này sẽ khiến xApp gửi lệnh gán UE vào Slice 1 và kích hoạt mức giới hạn PRB (`CAP1=15%`), dẫn đến việc **URLLC bị bóp tài nguyên nhầm**, gây tổn hại nghiêm trọng đến độ trễ và chất lượng dịch vụ của luồng truyền ưu tiên.
2. **Kiểm chứng chính sách chia PRB động cho Slice 2 và Slice 3:** Hiện tại xApp `xapp_slice_cap` chỉ mới thực nghiệm kiểm soát giới hạn tài nguyên PRB (`CAP1=15%`) trên Slice 1 (eMBB). Cần phát triển thêm thuật toán điều khiển tài nguyên động cho Slice 2 (URLLC - cam kết độ trễ) và Slice 3 (mMTC - tối ưu số lượng kết nối).
3. **Loại bỏ sự phụ thuộc vào `gnb.log` khi ánh xạ trực tiếp:** Hiện tại xApp vẫn đọc nhật ký `gnb.log` để ánh xạ C-RNTI với CU UE ID. Cần bổ sung bản tin RRC/NGAP trực tiếp qua E2 Service Model (như E2SM-CCC hoặc E2SM-RC) để xApp nhận diện ngữ cảnh UE hoàn toàn trong bộ nhớ xApp mà không cần truy cập hệ thống tệp cục bộ của trạm phát.
4. **Mở rộng không gian lưu lượng URLLC:** Cần huấn luyện bổ sung các kịch bản lưu lượng biên (URLLC tốc độ thấp dưới 300 kbps gói nhỏ 100B) để xóa bỏ hoàn toàn vùng nhầm lẫn thống kê giữa URLLC và mMTC.
