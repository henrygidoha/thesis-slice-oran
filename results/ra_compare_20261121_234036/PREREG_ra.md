# PREREG: State-Aware CAP1 Resource Allocation (chốt trước Pha 3: 2026-11-21T23:40:36.990781+07:00)

## 1. Mục tiêu và Quy tắc cứng
- Thí nghiệm mở rộng từ nhận diện lớp lưu lượng sang điều khiển phân bổ PRB theo trạng thái (`state-aware CAP1`).
- Không sửa bất kỳ file nào trong `results/v3_hashes.out`, không sửa mã nguồn C của OAI/FlexRIC.
- Bộ phân loại dùng trong Pha 3 (nhánh B2, B3): `models/slice_clf_v1.joblib` qua `run/tools/classify_db.py`, cửa sổ thu `DUR=4s` (`k=3`).

## 2. Định nghĩa SLA (cố định, không sửa)
- **URLLC** (khi $N_2 > 0$): `p95 RTT <= 35.0 ms` VÀ `loss = 0%` (trên 100 gói ping `-c 100 -i 0.2`).
- **eMBB**: thông lượng mỗi UE `>= 5.0 Mbps/UE`.

## 3. Kết quả bảng quét Pha 1 và kiểm tra SLA theo `(state, CAP1)`
- Thư mục dữ liệu quét Pha 1: `results/ra_sweep_20261121_224947` (48 pha, seed `7000..7047`).

| State | $(N_1, N_2, N_3)$ | CAP1 (%) | RTT median (mean±sd ms) | RTT p95 (mean±sd ms) | Loss max (%) | Tổng eMBB (mean±sd Mbps) | Min eMBB/UE (mean±sd Mbps) | eMBB/UE mean (Mbps) | `used[1]` PRB/s | Thỏa SLA bảng quét (`{15,35,60}`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| S1 | (1,1,2) | 15 | 19.73 ± 4.02 | 39.11 ± 8.34 | 0.00 | 10.38 ± 0.99 | 10.38 ± 0.99 | 10.38 | 24000 | KHÔNG |
| S1 | (1,1,2) | 35 | 19.78 ± 1.10 | 39.45 ± 4.02 | 0.00 | 23.43 ± 0.89 | 23.43 ± 0.89 | 23.43 | 58615 | KHÔNG |
| S1 | (1,1,2) | 60 | 20.27 ± 2.11 | 39.64 ± 1.64 | 0.00 | 38.73 ± 0.31 | 38.73 ± 0.31 | 38.73 | 98923 | KHÔNG |
| S1 | (1,1,2) | 100 | 22.12 ± 2.50 | 44.45 ± 9.05 | 0.00 | 49.78 ± 3.40 | 49.78 ± 3.40 | 49.78 | 138181 | KHÔNG (ngoài tập {15,35,60}) |
| S2 | (2,1,1) | 15 | 18.22 ± 1.23 | 35.83 ± 3.88 | 0.00 | 13.72 ± 0.34 | 6.86 ± 0.17 | 6.86 | 24000 | KHÔNG |
| S2 | (2,1,1) | 35 | 19.28 ± 1.87 | 36.66 ± 0.58 | 0.00 | 27.79 ± 4.79 | 19.99 ± 6.24 | 13.89 | 39285 | KHÔNG |
| S2 | (2,1,1) | 60 | 26.32 ± 3.74 | 49.10 ± 6.29 | 0.00 | 41.98 ± 2.14 | 20.94 ± 1.05 | 20.99 | 100250 | KHÔNG |
| S2 | (2,1,1) | 100 | 25.60 ± 1.49 | 50.62 ± 4.18 | 0.00 | 51.09 ± 3.02 | 25.43 ± 1.47 | 25.55 | 163616 | KHÔNG (ngoài tập {15,35,60}) |
| S3 | (3,1,0) | 15 | 17.03 ± 0.57 | 35.94 ± 2.91 | 0.00 | 13.13 ± 0.00 | 4.38 ± 0.00 | 4.38 | 24000 | KHÔNG |
| S3 | (3,1,0) | 35 | 21.22 ± 1.36 | 39.71 ± 2.30 | 0.00 | 31.35 ± 0.99 | 10.44 ± 0.34 | 10.45 | 59200 | KHÔNG |
| S3 | (3,1,0) | 60 | 21.67 ± 9.75 | 43.93 ± 14.73 | 0.00 | 47.47 ± 17.45 | 15.77 ± 5.75 | 15.82 | 67202 | KHÔNG |
| S3 | (3,1,0) | 100 | 28.42 ± 2.62 | 51.71 ± 1.51 | 0.00 | 49.58 ± 0.37 | 16.52 ± 0.11 | 16.53 | 167890 | KHÔNG (ngoài tập {15,35,60}) |
| S4 | (2,0,2) | 15 | - | - | - | 9.73 ± 0.00 | 9.73 ± 0.00 | 4.87 | 16627 | KHÔNG |
| S4 | (2,0,2) | 35 | - | - | - | 32.77 ± 0.77 | 16.38 ± 0.39 | 16.38 | 59200 | CÓ |
| S4 | (2,0,2) | 60 | - | - | - | 46.50 ± 0.89 | 23.21 ± 0.48 | 23.25 | 100391 | CÓ |
| S4 | (2,0,2) | 100 | - | - | - | 53.38 ± 2.01 | 26.67 ± 0.98 | 26.69 | 166625 | CÓ |

## 4. Luật chọn `CAP1` chốt cho Pha 3 (nhánh B3 & B4)
- Đầu vào của controller từ bộ phân loại RF (`classify_db.py`): vector nhãn dự đoán $\hat{y}_u \in \{1,2,3\}$ cho từng UE và số lượng UE dự đoán mỗi lớp $(\hat{N}_1, \hat{N}_2, \hat{N}_3)$.
- **Luật quyết định `CAP1`:**
  1. Nếu $\hat{N}_2 = 0$ (không có UE URLLC): đặt `CAP1 = 100%` (`CAP2 = 100%, CAP3 = 100%`).
  2. Ngược lại ($\hat{N}_2 > 0$): tra theo $\hat{N}_1$ (số UE eMBB dự đoán, kẹp vào $\{1,2,3\}$ nếu ngoài miền) lấy mức **LỚN NHẤT** trong $\{15, 35, 60\}$ thỏa SLA trên bảng quét Pha 1:
     - $\hat{N}_1 = 1 \implies \text{CAP1} = 15\%$
     - $\hat{N}_1 = 2 \implies \text{CAP1} = 15\%$
     - $\hat{N}_1 = 3 \implies \text{CAP1} = 15\%$
     - (Nếu $\hat{N}_1 = 0$ nhưng $\hat{N}_2 > 0$: dùng mức của $\hat{N}_1 = 1$; nếu $\hat{N}_1 \ge 4$: dùng mức của $\hat{N}_1 = 3$).
- **Ghi nhận chi tiết từng mức $N_1$:**
  - N1=1 (S1): KHONG CO muc nao trong {15,35,60} thoa dong thoi SLA (ghi nhan nguyen van, khong sua SLA; fallback CAP1=15%).
  - N1=2 (S2): KHONG CO muc nao trong {15,35,60} thoa dong thoi SLA (ghi nhan nguyen van, khong sua SLA; fallback CAP1=15%).
  - N1=3 (S3): KHONG CO muc nao trong {15,35,60} thoa dong thoi SLA (ghi nhan nguyen van, khong sua SLA; fallback CAP1=15%).
- **Bảng `CAP1` tối ưu của nhánh B4 (Oracle, biết nhãn thật và $(N_1, N_2, N_3)$ thật):**
  - `S1` ($N_1=1, N_2=1, N_3=2$): `CAP1 = 15%`
  - `S2` ($N_1=2, N_2=1, N_3=1$): `CAP1 = 15%`
  - `S3` ($N_1=3, N_2=1, N_3=0$): `CAP1 = 15%`
  - `S4` ($N_1=2, N_2=0, N_3=2$): `CAP1 = 100%`

## 5. Thiết kế Pha 3 (So sánh 5 nhánh, seed `7100..7199`)
- **5 nhánh**:
  - `B0`: `CAP1=100, CAP2=100, CAP3=100`, không ASSOC theo lớp lưu lượng (giữ theo SST đăng ký).
  - `B1`: `CAP1=15, CAP2=100, CAP3=100` áp theo SST đăng ký, không dùng ML.
  - `B2`: RF (`slice_clf_v1`, `DUR=4s`, `k=3`) + `ASSOC` từng UE theo nhãn dự đoán + `CAP1=15` cố định.
  - `B3`: RF (`slice_clf_v1`, `DUR=4s`, `k=3`) + `ASSOC` từng UE theo nhãn dự đoán + `CAP1` theo luật Pha 2 ở mục 4.
  - `B4`: Oracle (nhãn thật + `ASSOC` đúng lớp thật + `CAP1` tối ưu từ bảng quét ở mục 4).
- **Cấu hình lệch SST đăng ký**: `ue1(SST1), ue2(SST1), ue3(SST2), ue4(SST2)` giữ nguyên; ở `S1..S3`, `ue4` (đăng ký `SST2`) luôn chạy eMBB 50 Mbps để đăng ký lệch SST.
- **Số pha**: 4 state $\times$ 5 nhánh $\times$ 5 block (lượt) = **100 pha**, ngẫu nhiên hóa thứ tự `(state, branch)` trong từng block với seed `7100..7199`.

## 6. SHA-256 Checksums (đóng băng trước Pha 3)
```text
890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0  models/slice_clf_v1.joblib
32ff9330d57fdc7ad6be04f06a52fb805601c424961b14c278dad4a7ac745a74  run/tools/classify_db.py
11db43adcbb2a300b8350751822ef4d1b4d351e8a69665ca78d73baed01596e7  run/tools/build_dataset.py
d16bf0564d70e0d73deb56b566998495466373c5a13f854bff0695d851486efe  run/tools/ra_sweep.sh
e00d8dc66fb812ce2a62baa4a86550ad5adf89ddb41ed33881fa1ad8a85e3a39  run/tools/ra_summarize_sweep.py
2ff8993e0a6f0491e5563a36d598628e80606a5c8e64affc456e8c3d32ea685e  run/tools/ra_lock_rule.py
ee5946fce762be64cbac1f371ab0dc802a6d0051bce57deea97d522fd2fde4be  run/tools/ra_compare.sh
d0bd1dc55b57d34141b1673c0c225ea2a09a6be8584828c48f5254fac87db6d9  run/tools/ra_summarize_compare.py
b40e04897c2bd4923efa949f7f8bc93dc32ae0ad69bdd1d685719bf2010a52ff  results/ra_sweep_20261121_224947/summary.csv
8fa8dd810197067a2350666b5f613c97e0b89918d43e3b714b96ace5bbed37a4  results/ra_sweep_20261121_224947/agg_summary.json
abdfbfae495f26e22368ba1580c638b422470db82d3a2a8006e841aa17994ee5  results/ra_sweep_20261121_224947/locked_rule.json
```
