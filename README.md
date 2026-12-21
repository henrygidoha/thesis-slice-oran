# Hệ thống Phân loại Lưu lượng và Điều khiển Phân bổ PRB Theo Slice 5G O-RAN (OAI + FlexRIC)

Kho mã nguồn thực nghiệm khóa luận tốt nghiệp trên nền tảng **OpenAirInterface 5G (OAI SA RFsim)**, **OpenAirInterface CN5G (Docker)** và **FlexRIC Near-RT RIC (E2AP v2.03 / KPM v2.03 / SLICE SM ID 145)**.

---

## 0. Cài đặt OAI, FlexRIC & Môi trường (dành cho người clone repo)

> Mã nguồn gốc của `openairinterface5g/` và `flexric/` không đẩy trực tiếp lên GitHub (do dung lượng lớn và là 2 repo Git riêng). Toàn bộ phần mã C tự phát triển của khóa luận được lưu gọn dưới dạng bản vá trong thư mục `patches/` (xem `patches/BASE.txt`).

### Yêu cầu hệ thống
- Linux (x86_64), khuyến nghị $\ge$ 16 GB RAM, CPU governor `performance` (nếu chạy đa UE).
- Công cụ: `git`, `cmake`, `ninja`, `gcc`/`g++`, `docker` + `docker compose`, `sqlite3`, `iperf3`, `iproute2`.
- Python 3: `pandas`, `numpy`, `scikit-learn`, `scipy`, `joblib`, `matplotlib`.

### Bước 1: Clone & áp bản vá cho FlexRIC (`E2AP_V2` / `KPM_V2_03`)
```bash
git clone https://github.com/duranta-project/flexric.git
cd flexric && git checkout 18c33250
git am ../patches/flexric_commits.patch
git apply ../patches/flexric_worktree.patch
cp -r ../patches/flexric_new_files/* .

mkdir -p build && cd build
cmake -DE2AP_VERSION=E2AP_V2 -DKPM_VERSION=KPM_V2_03 ..
make -j$(nproc)
sudo make install   # cài Service Models vào /usr/local/lib/flexric/
cd ../..
```

### Bước 2: Clone & áp bản vá cho OpenAirInterface 5G (gNB + nrUE + E2 Agent)
```bash
git clone https://github.com/duranta-project/openairinterface5g.git
cd openairinterface5g && git checkout cfee4c20b4
git apply ../patches/oai_worktree.patch

cd cmake_targets
./build_oai --gNB --nrUE --build-e2 -w SIMU --ninja \
  --cmake-opt -DE2AP_VERSION=E2AP_V2 \
  --cmake-opt -DKPM_VERSION=KPM_V2_03
cd ../..
# Tạo symlink build nếu các script run/ trỏ vào openairinterface5g/build:
ln -sfn cmake_targets/ran_build/build openairinterface5g/build
```
*(Lưu ý bắt buộc: OAI và FlexRIC phải build cùng `E2AP_VERSION=E2AP_V2` và `KPM_VERSION=KPM_V2_03`.)*

### Bước 3: Dựng mạng lõi 5G Core (Docker) & tạo UE namespaces
```bash
cd cn5g && docker compose up -d && cd ..
# Tạo các Linux network namespace ue1..ue3 (hoặc tới ue10 cho thí nghiệm 10 UE):
cd openairinterface5g
for n in 1 2 3; do sudo ./tools/scripts/multi-ue.sh -c$n; done
cd ..
```

---

## 1. Sơ đồ Kiến trúc & Luồng Dữ liệu

```mermaid
flowchart LR
    subgraph UE_NS["Network Namespaces (ue1..ue10)"]
        UE["nr-uesoftmodem (RFsim)\n+ iperf3 / ping"]
    end

    subgraph RAN["OAI gNB (openairinterface5g)"]
        MAC["nr_dl_proportional_fair\n(SLICE_ENFORCE: prb_ratio + rnti_table)"]
        E2A["E2 Agent (SM 142..148)\nran_func_slice.c (ID 145)"]
        MAC <-->|"Atomic double-buffer\nnr_slice_prb_ctrl.h"| E2A
    end

    subgraph CN5G["OAI 5G Core (Docker)"]
        UPF["oai-upf / oai-smf / oai-amf\noai-ext-dn (192.168.70.135)"]
    end

    subgraph RIC["FlexRIC Near-RT RIC"]
        NRIC["nearRT-RIC (:36421)"]
        GMRP["xapp_gmrp_rate\n(MAC/RLC/PDCP/GTP 10ms -> gmrp.db)"]
        KPM["xapp_kpm_sst\n(KPM Style 4 -> kpm_sst1..3.db)"]
        SCAP["xapp_slice_cap\n(CAP1..3 + ASSOC_RNTI/SLICE)"]
        NRIC <--> GMRP
        NRIC <--> KPM
        NRIC <--> SCAP
    end

    subgraph ML["Pipeline ML & Controller (run/tools/)"]
        BD["build_dataset.py\n(33 features + 13 burstiness b_*)"]
        CLF["classify_db.py\n(RF slice_clf_v1/v2, gate 5 kbps, k=3)"]
        CTRL["Closed-Loop / State-Aware Controller\n(closed_loop_3ue / cl10_perm / ra_compare)"]
        BD --> CLF --> CTRL
    end

    UE <-->|"RFsim TCP"| MAC
    MAC <-->|"GTP-U"| UPF
    E2A <-->|"SCTP E2AP"| NRIC
    GMRP -->|"SQLite WAL"| BD
    RAN -->|"gnb.log (RNTI <-> CU UE ID)"| BD
    CTRL -->|"env CAP1..3 ASSOC_*"| SCAP
```

---

## 2. Cấu trúc Thư mục

- `cn5g/` — Cấu hình Docker Compose và cơ sở dữ liệu thuê bao 3 slice (`SST 1, 2, 3`) cho OAI 5G Core.
- `patches/` — Bản vá C cho OAI gNB (`oai_worktree.patch`: `nr_slice_prb_ctrl.h`, `gNB_scheduler_dlsch_default_policies.c`, `ran_func_slice.c`) và FlexRIC (`flexric_worktree.patch`, `xapp_slice_cap.c`).
- `models/` — Hai mô hình Random Forest đóng băng: `slice_clf_v1.joblib` (30 run hard) và `slice_clf_v2.joblib` (30 run hard + 24 run v3).
- `run/` — Cấu hình `gnb.conf`, `ue_base.conf`, script khởi động `preflight.sh`, `start_ric.sh`, `start_gnb.sh`, và script kiểm chứng `verify.sh`.
  - `run/tools/` — Các công cụ chính cho thu thập dữ liệu, ghép dataset, huấn luyện, đánh giá, closed-loop và phân bổ PRB theo trạng thái (`ra_*`).
  - `run/demo/` — 3 wrapper kịch bản demo (`demo_3ue.sh`, `demo_multi_ue.sh`, `demo_contention.sh`).
- `results/` — Toàn bộ kết quả thực nghiệm, log đánh giá và bảng kiểm tra hash `v3_hashes.out`.
- `docs/` — Các tài liệu tiền đăng ký (`PREREG_v3.md`, `PREREG_online_v2.md`, `PREREG_cl10_perm.md`, `PREREG_s4.md`, `PREREG_ra.md`), `CODEBASE_GUIDE.md`, `STATE.md`, `STATE_LOG.md`.
- `archive/` — Lưu trữ trong repo các script thế hệ cũ (`LEGACY`/`DEAD`/`BROKEN`) và các bản `.bak/.old/.step` kèm `archive/MANIFEST.txt`.

---

## 3. Thứ tự Chạy Thực nghiệm & Kiểm chứng

### A. Kiểm chứng tính toàn vẹn (Không cần chạy RAN/CN5G)
```bash
bash run/verify.sh
```
Lệnh trên kiểm tra toàn bộ SHA-256 của các file/model khóa hash và chạy `eval_v3.py` tái lập chính xác 4 kết quả chuẩn trên 3 tập dữ liệu:
- `perm18` (`batch_20261031_135310`): `v1 = 48/54`
- `online_v2` (`batch_20261110_140447`): `v1 = 49/54`
- `v3` (`batch_20261118_135913`): `v1 = 59/72`, `v2 = 65/72`

### B. Dựng hạ tầng RAN + Core + UE thủ công (Sandbox)
```bash
bash run/tools/restart_core.sh
bash run/preflight.sh
# Hoặc dựng trọn gói CN5G + nearRT-RIC + gNB + N UE:
bash run/tools/sandbox_nolive.sh 4
```

### C. Thu thập Batch & Huấn luyện / Đánh giá
```bash
# Thu thập batch v3 (ví dụ kiểm tra điều kiện máy trước khi chạy):
bash run/tools/run_batch_v3.sh --check-only /tmp/check_cond 9000

# Huấn luyện lại model v2 (kiểm tra khớp hash pickle):
python3 run/tools/train_v2.py

# Đánh giá trên một batch_log.tsv:
python3 run/tools/eval_v3.py run/data/batch_20261118_135913/batch_log.tsv --tag V3_TEST
```

### D. Chạy Thực nghiệm Closed-Loop & State-Aware CAP1
```bash
# 1. Closed-loop 3 UE (tải A hoặc tải B):
bash run/tools/cl3_repeat.sh 3
bash run/tools/cl3_repeat_B.sh 3

# 2. Closed-loop 10 UE hoán vị theo seed:
SEED=2000 bash run/tools/cl10_perm.sh

# 3. Tranh chấp 4 UE (S4) hoặc đo dung lượng cell (khi sandbox 4 UE đang chạy):
bash run/tools/run_extra.sh s4
bash run/tools/run_extra.sh capacity

# 4. Quét CAP1 theo trạng thái (Pha 1 -> Pha 2 -> Pha 3):
bash run/tools/ra_sweep.sh
python3 run/tools/ra_lock_rule.py results/ra_sweep_<ts>
bash run/tools/ra_compare.sh results/ra_sweep_<ts>
```

---

## 4. Bảng Ánh xạ: Kết quả $\to$ Script $\to$ Dữ liệu nguồn

| Kết quả trong Khóa luận | Con số chính | Script sinh kết quả | Dữ liệu nguồn (`run/data/` hoặc `results/`) | File kết quả đích (`results/`) |
| :--- | :--- | :--- | :--- | :--- |
| **Đánh giá Offline v1 (30 hard $\to$ 18 perm)** | **48/54** (`88.89%`, CP95 `[77.4%, 95.8%]`) | `run/tools/final_eval.py`<br>`run/tools/eval_v3.py`<br>`run/tools/analysis/run_offline_analysis.py` | Train: `run/data/batch_20261029_223406`<br>Test: `run/data/batch_20261031_135310` | `results/final_eval.out`<br>`results/final_eval_perm18only.out`<br>`results/offline_analysis/*` |
| **Phát lại qua `classify_db.py` trên 18 run perm** | **48/54** (`0` mẫu fallback RNTI trên `388,689` mẫu MAC) | `run/tools/classify_db_batch.py` | `run/data/batch_20261031_135310` | `results/classify_db_perm18.out`<br>`results/map_check.out` |
| **Đánh giá Online v2 (18 run hoán vị seed `1000..1017`)** | **49/54** (`90.74%`, CP95 `[79.7%, 96.9%]`) | `run/tools/eval_online_v2.py`<br>`run/tools/eval_v3.py` | `run/data/batch_20261110_140447` | `results/online_v2_eval.out`<br>`results/online_v2_predictions.csv` |
| **Đánh giá Tập Test v3 (24 run seed `5000..5023`, `v1` vs `v2`)** | `v1`: **59/72** (`81.94%`)<br>`v2`: **65/72** (`90.28%`)<br>Bảng 2x2: `59 / 0 / 6 / 7` | `run/tools/train_v2.py`<br>`run/tools/eval_v3.py` | Train v2: `batch_20261029_223406` + `batch_20261118_082718` (`seed 4000..4023`)<br>Test v3: `run/data/batch_20261118_135913` | `results/v3_train_v2.out`<br>`results/v3_eval_test.out`<br>`results/v3_eval_test_detail.csv` |
| **Kiểm증 tương đương Python RF vs C RF (`rf_c/`)** | **3939/3939** hàng khớp 100%, `max\|dprob\| = 2.9e-8`, `661 ns/lần` | `run/tools/export_rf_c.py`<br>`run/tools/test_equiv.py` | `run/data/batch_20261031_135310` | `results/c_rf_equiv.txt`<br>`run/tools/rf_c/rf_model.h` |
| **Quét độ dài cửa sổ $W \in \{0.25, 0.5, 1.0, 2.0\}\text{ s}$** | $W=1.0\text{s}$: `45/54` ($k=1$), `48/54` ($k=3, 10$) | `run/tools/window_sweep.py` | `batch_20261029_223406` + `batch_20261031_135310` | `results/window_sweep/*` |
| **Closed-loop 3 UE lệch SST (Tải A & Tải B)** | Tải A: phân loại **9/9**, eMBB `50.01 -> 15.87 Mbps`<br>Tải B: eMBB `30.0 -> 16.6 Mbps` | `run/tools/cl3_repeat.sh`<br>`run/tools/cl3_repeat_B.sh`<br>`run/tools/closed_loop_3ue.sh` | `results/cl3_runs/cl3_*`<br>`results/cl3_runs_b/cl3_*` | `results/closedloop_3ue_*.out`<br>`figures/cl3_*_v2.png` |
| **Closed-loop 10 UE hoán vị (`seed 2000,2003..2006`)** | **37/50** (`74.0%`: eMBB+mMTC **35/35**, URLLC **2/15**) | `run/tools/cl10_perm.sh` | `results/cl10_runs/` | `results/cl10_perm_200*.out`<br>`results/cl10_summary.csv` |
| **Tranh chấp 4 UE (S4) & Dung lượng Cell (`capacity`)** | Cell bão hòa `~68.5 Mbps` (`166,859 PRB/s`); `CAP1=15%` khóa `24,000 PRB/s` (`~16.26 Mbps`), giảm RTT URLLC p95 từ `33.24 -> 27.67 ms` | `run/tools/run_extra.sh`<br>`run/tools/summarize_extra.py`<br>`run/tools/fig513_v3.py` | `results/extra_s4_1116_153405`<br>`results/extra_capacity_1116_151241` | `results/extra_s4_*/summary.txt`<br>`results/extra_capacity_*/summary.txt` |
| **Quét & So sánh State-Aware CAP1 (`ra_*`)** | Pha 1: 48/48 pha (`seed 7000..7047`)<br>Pha 3: 83/100 pha (`C001..C083`, `seed 7100..7182`) | `run/tools/ra_sweep.sh`<br>`run/tools/ra_lock_rule.py`<br>`run/tools/ra_compare.sh` | `results/ra_sweep_20261121_224947`<br>`results/ra_compare_20261121_234036` | `docs/PREREG_ra.md`<br>`results/ra_sweep_20261121_224947/summary.txt` |
