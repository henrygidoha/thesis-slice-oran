# Hướng dẫn Chạy Demo (`run/demo/`)

Các wrapper trong thư mục này gọi trực tiếp các script gốc bằng đường dẫn tuyệt đối (đã bỏ toàn bộ chốt chặn kiểm tra điều kiện vi phạm để chạy thẳng khi demo).

## Bảng tổng hợp 3 kịch bản Demo

| Tên wrapper | Script gốc được gọi | Làm gì | Số UE | Thời lượng | Dùng classifier? | Đầu ra nằm ở đâu | Kết quả kỳ vọng đã đo (`results/`) |
|---|---|---|---|---|---|---|---|
| `demo_3ue.sh` | `/home/henry/thesis_final_one/run/tools/cl3_repeat_B.sh` (gọi `closed_loop_3ue.sh` với `R1=30M/1000`, `R2=300K/100`, `R3=30K/80`) | Đóng vòng 3 UE (SST đăng ký lệch tải: UE1 eMBB trên SST3, UE2 URLLC trên SST1, UE3 mMTC trên SST2) qua 4 pha A (không cap) -> B (cap slice1=15% chưa ASSOC) -> C (thu DB 20s + phân loại) -> D (ASSOC theo nhãn + cap slice1=15%) | 3 UE | ~2.5–3 phút / lần lặp (`N=1` mặc định) | **Có** (`classify_db.py`, `slice_clf_v1.joblib`) | `results/demo_cl/demo_<HHMM>.out` và `results/demo_cl/cl3_<HHMMSS>/` | `results/cl3_runs_b/`: UE1 (eMBB 30 Mbit/s) Pha A ~30.4–30.6 Mbit/s, Pha B ~30.2–30.5 Mbit/s (chưa bị bóp vì đăng ký SST3), Pha D giảm còn **14.7–15.8 Mbit/s**; UE2 (~300 kbit/s) và UE3 (~29.9 kbit/s) giữ nguyên. |
| `demo_multi_ue.sh` | `/home/henry/thesis_final_one/run/tools/cl10_perm.sh` | Đóng vòng 10 UE hoán vị theo `SEED` (4 eMBB 8M/1200B DL, 3 URLLC 300K/100B bidir, 3 mMTC 30K/80B UL trên `SSTS=(1 1 2 2 3 3 1 1 2 3)`) qua 4 pha A/B/C/D | 10 UE (~330 MB RAM/UE) | ~3–3.5 phút / run | **Có** (`classify_db.py`, `slice_clf_v1.joblib`) | `results/demo_cl10_seed<SEED>_<HHMM>.out` và `results/cl10_runs/<HHMMSS>/` | `results/cl10_perm_2000..2006.out`: phân loại đúng **7/10** đến **9/10** (seed 2006); eMBB sau ASSOC + cap 15% ở Pha D giảm từ ~3.1–3.7 Mbit/s xuống ~0.67–1.08 Mbit/s. |
| `demo_contention.sh` | `/home/henry/thesis_final_one/run/tools/sandbox_nolive.sh 4` + `/home/henry/thesis_final_one/run/tools/run_extra.sh s4` | Tranh chấp tài nguyên 4 UE (UE1, UE2: eMBB 50M SST1; UE3: URLLC 300K/100B SST2; UE4: mMTC 30K/80B SST2), đo ping RTT trên UE3 và `SLICE_ENFORCE` qua 3 trạng thái A (không tải eMBB), B (tải eMBB, cap 100%), C (tải eMBB, cap slice1=15%) | 4 UE | ~3.5 phút với `REPS=1` (~8 phút với `REPS=3`) | **Không** (gán slice theo SST đăng ký tĩnh, chỉ gửi lệnh `CAP1`) | `results/extra_s4_<MMDD_HHMMSS>/` (`summary.txt`, `slice_enforce.log`, `*_ping.txt`) | `results/extra_s4_1116_153405/summary.txt`: tổng thông lượng eMBB (UE1+UE2) giảm từ **58.3–76.7 Mbit/s** (~164000 PRB/s ở B) xuống **15.5–17.0 Mbit/s** (đúng trần 24000 PRB/s ở C); RTT trung vị UE3 giảm từ **16.8–24.0 ms** (B) xuống **14.3–17.9 ms** (C), tiệm cận mức không tải A (**14.1–18.1 ms**). |

## (a) Cách chạy

```bash
cd ~/thesis_final_one/run/demo

# 1. Chạy kịch bản 1 — Đóng vòng 3 UE (mặc định 1 lần lặp):
./demo_3ue.sh 1

# 2. Chạy kịch bản 2 — Đóng vòng 10 UE hoán vị (mặc định SEED=2000):
./demo_multi_ue.sh 2006

# 3. Chạy kịch bản 3 — Tranh chấp 4 UE S4 (chạy nhanh 1 lượt hoặc 3 lượt mỗi điều kiện A/B/C):
./demo_contention.sh 1
```

## (b) Điều cần nói khi demo

1. **Demo 3 UE (`demo_3ue.sh`) chứng minh cơ chế đóng vòng và trần PRB (`CAP1=15%`) tác động đúng vào UE sau khi gán lại lát cắt (`ASSOC`) theo nhãn dự đoán:** ở Pha B, khi áp `CAP1=15%` nhưng chưa `ASSOC`, UE1 phát tải eMBB 30 Mbit/s nhưng đang đăng ký ở SST 3 nên không bị giới hạn (~30.3 Mbit/s); chỉ sau Pha C–D khi bộ phân loại nhận diện lưu lượng và `xapp_slice_cap` gửi `ASSOC` đưa C-RNTI của UE1 về slice 1 thì thông lượng UE1 mới bị ép xuống ~15 Mbit/s, còn UE2 và UE3 không bị ảnh hưởng.
2. **Kịch bản tranh chấp 4 UE (`demo_contention.sh`) gán UE theo SST đăng ký tĩnh và KHÔNG dùng bộ phân loại (classifier):** UE1, UE2 đăng ký sẵn ở SST 1 và UE3, UE4 ở SST 2; kịch bản này chỉ bật/tắt `CAP1=15%` trên slice 1 để đo tác động cô lập PRB của bộ lập lịch MAC gNB lên độ trễ RTT của UE3, do đó không chứng minh lợi ích trực tiếp của bộ phân loại học máy.

## (c) Không dùng cho demo

- **Không dùng `cl3x_live.sh`, `cl3x_live_no_kill.sh`, `cl10_live.sh`, `cl10_live2.sh`:** các script này đẩy dữ liệu sang dashboard/Grafana (`xapp_live_rate` + `mkdash.py`), chạy tới 10 UE và không tạo bảng số liệu tổng kết.
