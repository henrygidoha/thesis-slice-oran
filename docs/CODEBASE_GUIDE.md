# HƯỚNG DẪN ĐỌC HIỂU CODEBASE KHÓA LUẬN
**Đề tài**: Nhận diện Slice 5G thời gian thực bằng Học máy trên kiến trúc O-RAN và Điều khiển phân bổ tài nguyên vô tuyến (PRB Quota) vòng kín (Closed-Loop).  
**Mục đích tài liệu**: Cung cấp kiến thức kỹ thuật chi tiết, căn cứ chính xác từng dòng code (`file:dòng`), giải thích các kết quả thực nghiệm và chuẩn bị câu trả lời cho hội đồng bảo vệ khóa luận.

---

## A. BẢN ĐỒ TỔNG THỂ HỆ THỐNG (ASCII DATA FLOW)

Dưới đây là sơ đồ luồng dữ liệu hai chiều: Luồng giám sát thu thập telemetry (Monitoring Path) và Luồng điều khiển vòng kín (Control Path). Mỗi mũi tên tương ứng với file code và cơ chế truyền tin cụ thể trong hệ thống.

```
===================================================================================================================
1. LUỒNG SINH TẢI VÀ GIÁM SÁT TELEMETRY (MONITORING & INFERENCE PATH)
===================================================================================================================

 [Docker Container: oai-ext-dn]
      │
      │  (Bơm tải UDP iperf3 theo profile: eMBB / URLLC / mMTC)
      │  [run/tools/capture_multi.sh:45] hoặc [run/tools/closed_loop_3ue.sh:10-12]
      ▼
 [Linux NetNS: ue1, ue2, ue3] ───(nr-uesoftmodem rfsim)─── [run/tools/start_ue_ns.sh:11]
      │
      │  (Sóng vô tuyến mô phỏng RFsim TCP socket: 10.20X.1.100)
      ▼
 [gNodeB: nr-softmodem] ─── [run/start_gnb.sh:9-10] (Config: [run/gnb.conf:1])
      │
      │  - Thu phát gói tin MAC/RLC/PDCP/GTP.
      │  - Ghi vết RNTI và CU_UE_ID vào: [run/logs/gnb_latest.log] (Parse: [run/tools/build_dataset.py:141-177])
      │  - E2 Agent tích hợp đẩy bản tin E2AP INDICATION qua SCTP cổng 36421
      │    [openairinterface5g/openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_*.c]
      ▼
 [nearRT-RIC: FlexRIC] ─── [run/start_ric.sh:18] (Config: /usr/local/etc/flexric/flexric.conf)
      │
      │  (Phân phối bản tin E2 SM: MAC, RLC, PDCP, GTP qua IPC socket / E42)
      ▼
 [xApp Giám sát C: xapp_gmrp_rate] ─── [flexric/examples/xApp/c/monitor/xapp_gmrp_rate.c:28-44]
      │
      │  (Chu kỳ 10ms: SM_INTERVAL=10_ms)
      │  Ghi dữ liệu vào SQLite3 qua [flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c:1033-1080]
      ▼
 [SQLite Database: gmrp.db] (Bảng: MAC_UE, RLC_bearer, PDCP_bearer, GTP_NGUT)
      │
      ├─────────────────────────────────────────┬─────────────────────────────────────────┐
      │ (Chế độ Phân tích Offline / Replay)      │ (Chế độ Trực tuyến / Online Live)       │ (Chế độ Đánh giá Đóng vòng)
      ▼                                         ▼                                         ▼
 [run/tools/build_dataset.py:256]         [run/tools/live_once.py:33-40]             [run/tools/classify_db.py:37-64]
   - Đọc gmrp.db & gnb.log                  - Backup SQLite an toàn (?mode=ro)        - Backup DB sang /tmp/cls_*/gmrp.db
   - Cửa sổ trượt 1.0 giây                  - Cắt tmax an toàn                        - Parse gnb.log tạo manifest giả
   - Trích xuất 33 đặc trưng vi phân        - Lọc cổng: kbps > 5.0                    - Gọi build_dataset.py nội bộ
   - Xuất ra: dataset.csv                     [run/tools/live_once.py:108]            - Lọc cổng: kbps > 5.0
      │                                         │                                         │
      ▼                                         ▼                                         ▼
 [Huấn luyện Mô hình ML]                  [Bỏ phiếu Mode 10 cửa sổ]                 [Bỏ phiếu Mode 10 cửa sổ]
 [run/tools/train_save.py:23-28]            [run/tools/live_once.py:125]               [run/tools/classify_db.py:119-124]
   - Random Forest (150 cây)                    │                                         │
   - Xuất file mô hình:                         ▼                                         ▼
     models/slice_clf_v1.joblib           [Dự đoán Real-time Nhãn SST]              [Chốt Nhãn Slice cho từng UE]
      │                                    (eMBB:1, URLLC:2, mMTC:3)                 (eMBB:1, URLLC:2, mMTC:3)
      │                                                                                   │
      └───────────────────────────────────────────────────────────────────────────────────┘

===================================================================================================================
2. LUỒNG ĐIỀU KHIỂN ĐÓNG VÒNG (CLOSED-LOOP CONTROL PATH)
===================================================================================================================

                                          [Chốt Nhãn Slice cho từng UE]
                                          [run/tools/closed_loop_3ue.sh:25-36]
                                                        │
                                                        │ (Truyền tham số qua biến môi trường:
                                                        │  CAP1=15 CAP2=100 CAP3=100 ASSOC_RNTI=0x... ASSOC_SLICE=1)
                                                        ▼
                                    [xApp Điều khiển C: xapp_slice_cap]
                                    [flexric/examples/xApp/c/slice/xapp_slice_cap.c:53-65, 173-196, 255-263]
                                                        │
                                                        │ Gửi bản tin E2 CONTROL (SM 145 - SLICE SM):
                                                        │   1. SLICE_CTRL_SM_V0_ADD: tỷ lệ PRB [15%, 100%, 100%]
                                                        │   2. SLICE_CTRL_SM_V0_UE_SLICE_ASSOC: RNTI -> Slice ID
                                                        ▼
                                    [nearRT-RIC: FlexRIC (nearRT-RIC)]
                                                        │
                                                        │ Đẩy bản tin E2AP E2_CONTROL_REQ qua SCTP
                                                        ▼
                                    [gNodeB: E2 Agent - ran_func_slice.c]
                                    [openairinterface5g/openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c:39-65]
                                                        │
                                                        │ Cập nhật cấu hình lock-free double-buffered:
                                                        │ nr_slice_ctrl_publish_add() & nr_slice_ctrl_publish_assoc()
                                                        ▼
                                    [Bảng điều khiển gNB: nr_slice_prb_ctrl.h]
                                    [openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h:35-68]
                                                        │
                                                        │ (Đọc cấu hình định kỳ mỗi slot bằng atomic acquire)
                                                        ▼
                              [Thuật toán Lập lịch gNB: nr_dl_proportional_fair]
                              [openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c:297-345]
                                - Tính slice_cap[s] = floor(prb_ratio * max_rbSize)
                                - Giới hạn rb_req = min(rb_req, remaining_slice_prbs)
                                - Nếu hết PRB quota của Slice 1 -> bỏ qua UE, để PRB rảnh (Hard Cap)
                                                        │
                                                        ▼
                                       [Thông lượng DL của UE1 bị bóp]
                                       (50.0 Mbps xuống ~15.0 Mbps, UE2/UE3 không đổi)
```

---

## B. BẢNG DANH MỤC CÁC FILE QUAN TRỌNG

| Đường dẫn file | Làm gì (Chức năng cốt lõi) | Đầu vào (Input) | Đầu ra (Output) | Ai gọi / Kích hoạt |
| :--- | :--- | :--- | :--- | :--- |
| `run/tools/run_batch.sh` | Điều phối chạy tự động $N$ thí nghiệm đo đạc hàng loạt | Số run $N$, Seed bắt đầu, Thời lượng (Duration) | `run/data/batch_*/`, thư mục các run con | Kỹ sư chạy trực tiếp từ CLI |
| `run/tools/capture_multi.sh` | Bơm tải iperf3, kích hoạt xApp giám sát, chụp log | Thời lượng, danh sách đặc tả UE `N:SST:IMSI:PROF` | Dữ liệu thô của run: `gmrp.db`, `gnb.log`, `plan.tsv`, `manifest.json` | `run_batch.sh:35` |
| `run/tools/perm_specs.py` | Sinh cấu hình hoán vị gán Slice cho các UE ảo | Seed ngẫu nhiên, cờ hoán vị `perm` (0 hoặc 1) | Chuỗi 3 dòng: `n sst imsi profile` ra stdout | `run_batch.sh:30` |
| `run/tools/start_ue_ns.sh` | Khởi chạy 1 tiến trình nrUE ảo trong Linux NetNS | Số thứ tự UE $N$, SST, IMSI | Tiến trình `nr-uesoftmodem`, IP tun `10.0.0.X` | `run_batch.sh:32`, `cl3_repeat.sh:19`, `cl10.sh:20` |
| `run/tools/stop_ue_all.sh` | Dừng triệt để toàn bộ tiến trình nrUE bằng pkill | Không | Dừng các tiến trình `nr-uesoftmodem` | `cleanup()` trong các file shell |
| `run/tools/restart_core.sh` | Khởi động lại 5G Core, kiểm tra PFCP heartbeat | Không | Docker container core được restart sạch sẽ | `run_batch.sh:22`, `cl10.sh:13` |
| `run/tools/core_ready.sh` | Kiểm tra thời gian tồn tại bản tin PFCP Heartbeat | Docker log của `oai-smf` | Trả về 0 (sẵn sàng) hoặc 1 (chưa) | `restart_core.sh:11` |
| `run/start_ric.sh` | Khởi chạy Near-RT RIC (FlexRIC) | File cấu hình `/usr/local/etc/flexric/flexric.conf` | Tiến trình nền `nearRT-RIC` | `run_batch.sh:23`, `cl10.sh:14` |
| `run/start_gnb.sh` | Khởi chạy trạm phát sóng gNB mô phỏng rfsim | File cấu hình `run/gnb.conf` | Tiến trình `nr-softmodem`, file log `run/logs/gnb_*.log` | `run_batch.sh:25`, `cl10.sh:15` |
| `run/preflight.sh` | Kiểm tra các Network Functions trên 5G Core NRF | Truy vấn HTTP REST API tới `oai-nrf` | Trạng thái các NF (AMF, SMF, UPF...) | `run_batch.sh:22`, `capture_multi.sh:10` |
| `run/tools/build_dataset.py` | Phân đoạn cửa sổ 1s, tính 33 đặc trưng vi phân | `gmrp.db`, `gnb.log`, `manifest.json` | `dataset.csv` (hoặc `dataset_v2.csv`), `report.txt` | `run_batch.sh:39`, `classify_db.py:93` |
| `run/tools/train_save.py` | Huấn luyện Random Forest 150 cây và ghi đè model | Batch hard 30 run (`batch_20261029_223406`) | `models/slice_clf_v1.joblib`, `results/model_card.txt` | Kỹ sư chạy thủ công khi chốt model |
| `run/tools/train_eval.py` | Đánh giá Cross-Validation theo run trên 1 batch log | File `batch_log.tsv` | Độ chính xác CV, ma trận nhầm lẫn | Kỹ sư đánh giá offline |
| `run/tools/train_eval2.py` | Đánh giá so sánh bộ đặc trưng base và burstiness | File `batch_log.tsv` (đọc `dataset_v2.csv`) | Báo cáo so sánh RF vs LogReg, phân tách theo hướng | Kỹ sư đánh giá phân loại chi tiết |
| `run/tools/final_eval.py` | Đánh giá chéo toàn diện train gán cứng -> test hoán vị | File TSV batch hard và các TSV batch hoán vị | Độ chính xác từng nhóm đặc trưng, khoảng tin cậy 95% Bootstrap | Kỹ sư xuất số liệu báo cáo khóa luận |
| `run/tools/don_vi_sai.py` | Phân tích chi tiết các đơn vị (run, UE) bị đoán sai | Model joblib, dữ liệu 18 run hoan vị | Danh sách đơn vị sai, lưu `results/don_vi_sai.csv` | Kỹ sư audit lỗi mô hình |
| `run/tools/bad_vs_train.py` | Tìm 5 mẫu train gần nhất trong không gian (rate, pkt) | Dữ liệu train và test từ TSV | Khoảng cách Euclidean logarithmic tới mẫu huấn luyện | Kỹ sư giải thích nguyên nhân dự đoán sai |
| `run/tools/train_coverage.py` | So sánh độ bao phủ phân phối giữa train và test | Hai file TSV hard và perm | Bảng chéo số lượng đơn vị theo profile x hướng | Kỹ sư kiểm tra data drift |
| `run/tools/classify_db.py` | Phân loại Slice trực tiếp từ SQLite DB và `gnb.log` | `DB_XAPP` (SQLite) và file `GNB_LOG` | Bảng dự đoán `cu_ue_id`, `n`, `du_doan` ra stdout | `closed_loop_auto.sh:15`, `closed_loop_3ue.sh:25`, `cl10.sh:35` |
| `run/tools/classify_db_batch.py` | Chạy kiểm thử classify_db hàng loạt trên 18 run | File `batch_log.tsv` của batch hoán vị | Độ chính xác tổng thể (acc = 48/54 = 0.889) | Kỹ sư kiểm tra thuật toán online |
| `run/tools/live_once.py` | Snapshot an toàn DB đang chạy và phân loại 1 lần | Thư mục run đang chạy `RUN_DIR` | Kết quả dự đoán và trạng thái ánh xạ MAC_UE | `live_loop.py:98` |
| `run/tools/live_loop.py` | Vòng lặp giám sát định kỳ 2s/lần cho xApp C | Chờ run mới xuất hiện trong `run/data/runs/` | File log `results/live_loop.csv` | Kỹ sư chạy song song với batch |
| `run/tools/py_probe.py` | xApp viết bằng Python SDK FlexRIC nhận 4 SMs | Kết nối E2 Node qua Python SWIG bindings | Lưu lượng nhận callback, ghi DB `/tmp/xapp_db_*` | Chạy thử nghiệm xApp Python độc lập |
| `run/tools/live_py_loop.py` | Vòng lặp giám sát chạy song song xApp Python | Seed thực nghiệm | `results/live_py_<SEED>.csv`, lưu DB vào `RUN/py_db/` | Kỹ sư chạy song song với `run_batch.sh 1 SEED` |
| `run/tools/closed_loop_cap.sh` | Gửi lệnh E2 ADD gán trần PRB theo nhãn Slice | Nhãn số (1: eMBB, 2: URLLC, 3: mMTC) | Bản tin E2 ADD áp trần Floor (mặc định 15%) | `closed_loop_auto.sh:19` |
| `run/tools/closed_loop_assoc.sh` | Đo lường vòng kín 1 UE: phân loại -> ASSOC -> CAP | Không | Log so sánh 4 pha A, B, C, D | Kỹ sư đo kiểm chứng minh vai trò ASSOC |
| `run/tools/closed_loop_3ue.sh` | Thí nghiệm đóng vòng 3 UE tráo đổi nhãn và tải | Không | Bảng thông lượng 3 UE qua 4 pha A, B, C, D | `cl3_repeat.sh:21` |
| `run/tools/cl3_repeat.sh` | Lặp lại thí nghiệm 3 UE đóng vòng $N$ lần độc lập | Số lần lặp $N$ (mặc định 3) | Kết quả lặp lại lưu vào `results/cl3_runs/` | Kỹ sư chạy đo độ lặp lại của hệ thống |
| `run/tools/cl10.sh` | Thí nghiệm đóng vòng mở rộng quy mô 6 đến 10 UE | Biến môi trường $N$ (6 hoặc 10) | Báo cáo thông lượng 10 UE qua các pha A, B, D | Kỹ sư kiểm tra khả năng mở rộng |
| `run/tools/ue_scale_test.sh` | Kiểm tra tải phần cứng và dung lượng RAM khi gắn $N$ UE | Số lượng UE cần kiểm tra $N$ | Thống kê RAM và CPU loadavg khi từng UE gắn kết | Kỹ sư pre-test trước khi chạy cl10 |
| `flexric/examples/xApp/c/slice/xapp_slice_cap.c` | Mã nguồn xApp C gửi bản tin điều khiển E2 SLICE SM | Biến môi trường `CAP1, CAP2, CAP3, ASSOC_RNTI, ASSOC_SLICE` | Gửi E2 Control Message loại ADD và ASSOC tới gNB | `closed_loop_cap.sh:8`, `closed_loop_assoc.sh:8`, `cl10.sh:23` |
| `flexric/examples/xApp/c/monitor/xapp_gmrp_rate.c` | xApp C đăng ký nhận MAC, RLC, PDCP, GTP chu kỳ 10ms | Cờ dòng lệnh `-d <dir> -n <dbname>` | File SQLite DB chứa các bảng thống kê | `capture_multi.sh:38`, `closed_loop_3ue.sh:23` |
| `flexric/examples/xApp/c/monitor/xapp_kpm_sst.c` | xApp C đăng ký nhận KPM Style 4 theo từng SST | Biến môi trường `KPM_SST=1/2/3` | File SQLite DB: `kpm_sst1.db`, `kpm_sst2.db`, `kpm_sst3.db` | `capture_multi.sh:39` |
| `flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c` | Bộ đệm chuyển đổi struct C sang câu lệnh SQL INSERT | Bản tin Indication từ E2 agent | Ghi bản ghi vào SQLite database | Được liên kết tĩnh vào các xApp monitor |
| `openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h` | Header quản lý cấu hình Slice và ánh xạ RNTI lock-free | Dữ liệu từ E2 Agent | Cung cấp hàm `nr_slice_ctrl_get()`, `nr_slice_ctrl_get_slice()` | `gNB_scheduler_dlsch_default_policies.c`, `ran_func_slice.c` |
| `openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c` | Xử lý bản tin E2 Control SM 145 phía gNB | Bản tin điều khiển E2 Control | Cập nhật cấu hình xuống bảng chia sẻ `nr_slice_prb_ctrl.h` | Bộ xử lý E2 Agent trong tiến trình gNB |
| `openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c` | Thuật toán lập lịch đường xuống Proportional Fair | Hàng đợi gói tin và cấu hình Slice | Giới hạn số lượng Resource Blocks cấp phát cho UE | Bộ lập lịch vô tuyến MAC gNB gọi mỗi khe (slot) |
| `webview/app.py` | Ứng dụng web Django nhỏ trực quan hóa kết quả đóng vòng | Các file thông lượng `results/cl3_runs/` | Giao diện web cổng 8000 biểu diễn đồ thị SVG | Kỹ sư chạy để demo đồ thị tương tác |

---

## C. GIẢI THÍCH CHI TIẾT 6 PHẦN CỐT LÕI

### 1. Cách sinh tải và nhãn (`capture_multi.sh`, `perm_specs.py`)
- **Tạo danh sách đặc tả UE**:
  Trong [run/tools/perm_specs.py:3-7](file:///home/henry/thesis_final_one/run/tools/perm_specs.py#L3-L7), định nghĩa 3 bộ hồ sơ gốc:
  - Slice 1: SST=1, IMSI=`001010000000001`, Profile=`embb`
  - Slice 2: SST=2, IMSI=`001010000000003`, Profile=`urllc`
  - Slice 3: SST=3, IMSI=`001010000000005`, Profile=`mmtc`
  Khi cờ hoán vị `perm=1`, kịch bản lấy hoán vị thứ `(seed % 6)` trong 6 hoán vị khả dĩ của 3 phần tử ([run/tools/perm_specs.py:5-6](file:///home/henry/thesis_final_one/run/tools/perm_specs.py#L5-L6)). Điều này đảo ngẫu nhiên thứ tự khởi động của UE, phá vỡ sự tương quan giả giữa vị trí attach và loại lát mạng.
- **Tạo kế hoạch tham số tải ngẫu nhiên (`plan.tsv`)**:
  Trong [run/tools/capture_multi.sh:12-28](file:///home/henry/thesis_final_one/run/tools/capture_multi.sh#L12-L28), hệ thống hỗ trợ 2 bộ thiết kế tải:
  - **PLANSET v1** (Thiết kế tải cứng / thuần túy):
    - `embb`: Tốc độ 2.000–20.000 kbps, độ dài gói 800–1.400 Bytes, hướng duy nhất `dl`.
    - `urllc`: Tốc độ 100–1.000 kbps, độ dài gói 64–300 Bytes, hướng duy nhất `bidir`.
    - `mmtc`: Tốc độ 2–40 kbps, độ dài gói 20–120 Bytes, hướng duy nhất `ul`.
  - **PLANSET v2** (Thiết kế tải thực tế / mở rộng, kích hoạt qua biến môi trường `PLANSET=v2`):
    - Cho phép hướng ngẫu nhiên: `embb` có thể chạy cả `ul` hoặc `bidir` ([capture_multi.sh:18](file:///home/henry/thesis_final_one/run/tools/capture_multi.sh#L18)); `urllc` chạy cả `dl`, `ul`, `bidir` ([capture_multi.sh:19](file:///home/henry/thesis_final_one/run/tools/capture_multi.sh#L19)); `mmtc` có thể chạy `dl` hoặc `bidir` ([capture_multi.sh:20](file:///home/henry/thesis_final_one/run/tools/capture_multi.sh#L20)).
- **Ví dụ số cụ thể**:
  Xét một dòng trong `plan.tsv` của run mẫu [results/replay_nomani_all.out:4](file:///home/henry/thesis_final_one/results/replay_nomani_all.out#L4):
  `1 2 001010000000003 urllc 1023 366 dl`
  Nghĩa là: UE1 được cấu hình SST=2, IMSI đuôi 003, profile URLLC, tốc độ 1.023 kbps, gói tin 366 bytes, truyền theo hướng đường xuống (`dl`).

### 2. Cách ghép nhãn UE (`cu_ue_id`, RNTI, thứ tự attach, `label_agree`)
- **Vấn đề định danh trong O-RAN**:
  Trong mạng OAI, trạm phát sóng cấp C-RNTI (16-bit) cho UE qua kênh điều khiển vô tuyến. C-RNTI này thay đổi ngẫu nhiên mỗi lần UE tái kết nối. Tại tầng CU (Centralized Unit), trạm gán một định danh quản lý ngữ cảnh gọi là `cu_ue_id` (1, 2, 3...).
- **Cơ chế bóc tách log gNB (`parse_gnb_log`)**:
  Hàm [run/tools/build_dataset.py:132-177](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L132-L177) đọc file `gnb.log`, dùng biểu thức chính quy bắt dòng sự kiện:
  `Create UE context: CU UE ID (\d+) DU UE ID (\d+) \(rnti: ([0-9a-fA-F]+)\)`
  Từ đó xác định bộ ba `(cu_ue_id, rnti_dec, t_start)` cho mỗi UE khi gia nhập mạng.
- **Ghép nhãn theo thứ tự Attach**:
  Trong hàm [map_manifest_entries](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L194-L215), hệ thống sắp xếp danh sách `ue_ready.txt` (ghi lại mốc thời gian bật `ue_start_ts`) và danh sách sự kiện tạo context từ `gnb.log`. Do các UE ảo được kích hoạt tuần tự cách nhau vài giây ([run/tools/run_batch.sh:31-33](file:///home/henry/thesis_final_one/run/tools/run_batch.sh#L31-L33)), UE bật thứ $i$ sẽ ánh xạ trực tiếp và chính xác với UE context thứ $i$ được tạo ra.
- **Kiểm định chéo với KPM (`label_agree`)**:
  Để đảm bảo nhãn cấu hình trong `manifest.json` không bị nhầm lẫn với bản chất cấu hình tại mạng lõi 5G Core, [build_dataset.py:420-436](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L420-L436) truy vấn thêm 3 cơ sở dữ liệu `kpm_sst1.db`, `kpm_sst2.db`, `kpm_sst3.db` (do xApp C `xapp_kpm_sst` thu thập độc lập từ E2 KPM SM).
  Nếu SST phát hiện từ bảng đo lường KPM trùng với SST trong manifest, trường `label_agree = True`. Nếu sai lệch, `label_agree = False`. Toàn bộ các run chuẩn được đưa vào tập dữ liệu bắt buộc phải thỏa mãn: `label_agree: False = 0` ([run/tools/run_batch.sh:42](file:///home/henry/thesis_final_one/run/tools/run_batch.sh#L42)).

### 3. Quy trình xử lý của `build_dataset.py`: Cửa sổ trượt, Vi phân bộ đếm và Cột bị loại
- **Cửa sổ trượt 1 giây**:
  Trong [run/tools/build_dataset.py:331-336](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L331-L336), thời gian toàn bộ thí nghiệm được chia thành các cửa sổ đều nhau có độ rộng `window_s = 1.0` giây: `[w_start, w_start + 1.0)`.
- **Tại sao phải dùng hiệu (vi phân) của bộ đếm**:
  Các trường trong E2 Service Model (như `dl_aggr_tbs`, `txpdu_bytes`, `rxpdu_bytes`) là các **bộ đếm tích lũy đơn điệu tăng (cumulative counters)** kể từ lúc tiến trình khởi động. Nếu đưa trực tiếp giá trị tích lũy vào mô hình học máy, giá trị đặc trưng sẽ phụ thuộc vào thời điểm cửa sổ nằm ở đầu hay cuối thí nghiệm (thời gian trôi qua càng lâu giá trị càng lớn), dẫn đến mô hình bị học vẹt mốc thời gian thay vì học hành vi lưu lượng.
  Do đó, [build_dataset.py:441-455, 483-498, 513-528](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L441-L455) tính sai phân $\Delta$:
  $$\Delta = \text{last\_value\_in\_window} - \text{prev\_window\_last\_value}$$
  Nếu $\Delta < 0$, hệ thống phát hiện hiện tượng tràn số hoặc reset bộ đếm (counter reset) và gán giá trị `NaN` thay vì giá trị âm sai lệch ([build_dataset.py:451](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L451)).
- **Danh sách các cột bị loại bỏ khỏi không gian đặc trưng**:
  Được định nghĩa tường minh tại [run/tools/train_save.py:19-20](file:///home/henry/thesis_final_one/run/tools/train_save.py#L19-L20) và [run/tools/final_eval.py:22-24](file:///home/henry/thesis_final_one/run/tools/final_eval.py#L22-L24):
  - `run_dir`, `window_start_utc`: Tránh rò rỉ mốc thời gian và định danh thư mục.
  - `cu_ue_id`, `rnti_dec`, `amf_ue_ngap_id`: Định danh vật lý / mạng, không mang tính chất mẫu hình lưu lượng.
  - `label_manifest`, `label_sst`, `label_5qi`, `label_agree`, `profile`, `phase`: Các cột nhãn đích và phân kỳ pha.
  - `meta_rate_kbps`, `meta_pkt_len`, `meta_direction`: Tham số thiết kế đầu vào (ground-truth metadata), loại bỏ tuyệt đối để chống rò rỉ thông tin (anti-leakage).
  - `n_samples_mac`, `n_samples_rlc`, `n_samples_pdcp`: Số lượng bản tin lấy mẫu trong cửa sổ.
  - `dl_ul_ratio`: Thường xuyên gặp lỗi chia cho 0 khi lưu lượng một chiều bằng 0, sinh ra giá trị vô cùng hoặc NaN.
  - Các cột `b_*` (Burstiness) ở tập cơ sở (base): Đã được đánh giá độc lập tại `final_eval.py`.

### 4. Huấn luyện và Đánh giá Mô hình: Nguồn gốc con số 0.889
- **Chiến lược chia tập dữ liệu theo Run (Group-based Split)**:
  Không được dùng cách chia ngẫu nhiên từng dòng (Random Row Split) vì các cửa sổ thời gian liền kề của cùng một UE trong cùng một run có tính tự tương quan thời gian rất cao (temporal autocorrelation), gây ra hiện tượng rò rỉ dữ liệu (data leakage) và làm độ chính xác bị thổi phồng. Toàn bộ quá trình đánh giá sử dụng `GroupKFold` theo biến nhóm `run_dir` ([run/tools/train_save.py:23-26](file:///home/henry/thesis_final_one/run/tools/train_save.py#L23-L26)).
- **Đơn vị đánh giá (Evaluation Unit)**:
  Đơn vị đánh giá độc lập là một cặp `(run, cu_ue_id)` – tức hành vi của một UE cụ thể trong suốt một phiên chạy ([train_save.py:18](file:///home/henry/thesis_final_one/run/tools/train_save.py#L18)). Độ chính xác theo đơn vị được tính bằng cách lấy trung bình kết quả dự đoán qua toàn bộ các cửa sổ của đơn vị đó.
- **Nguồn gốc chính xác của con số 0.889 (48/54)**:
  - Tập huấn luyện (Train): Batch gán cứng `batch_20261029_223406` gồm 30 run (tương đương 90 đơn vị UE) ([train_save.py:6](file:///home/henry/thesis_final_one/run/tools/train_save.py#L6)).
  - Tập kiểm thử (Test): Batch hoán vị `batch_20261031_135310` gồm 18 run thành công (tương đương 54 đơn vị UE) ([train_save.py:6](file:///home/henry/thesis_final_one/run/tools/train_save.py#L6)).
  - Khi mô hình Random Forest (150 cây) học trên 30 run hard và dự đoán trên 18 run hoán vị, mô hình dự đoán đúng chính xác **48 trên tổng số 54 đơn vị UE**, đạt tỷ lệ:
    $$\text{Accuracy} = \frac{48}{54} \approx 0.88888... \approx 0.889$$
  - Kết quả này được xác nhận tại file log [results/train_save.out:2](file:///home/henry/thesis_final_one/results/train_save.out#L2), [results/model_card.txt:7](file:///home/henry/thesis_final_one/results/model_card.txt#L7), và tái lập qua [results/classify_db_perm18.out:1](file:///home/henry/thesis_final_one/results/classify_db_perm18.out#L1).
- **Phân tích 6 đơn vị bị phân loại sai (Error Analysis)**:
  Được ghi nhận cụ thể trong [results/don_vi_sai.out:3-8](file:///home/henry/thesis_final_one/results/don_vi_sai.out#L3-L8) và [results/bad_vs_train.out:17-33](file:///home/henry/thesis_final_one/results/bad_vs_train.out#L17-L33):
  1. `20261031_144543_multi3ue_1`: Thật là eMBB (hướng `ul`, rate 3.455 kbps, pkt 609B) bị đoán thành URLLC. Nguyên nhân: Tải UL eMBB tốc độ thấp nằm ở vùng chồng lấn với URLLC.
  2. `20261031_141359_multi3ue_1`: Thật là URLLC (hướng `bidir`, rate 1.389 kbps, pkt 68B) bị đoán thành eMBB. Nguyên nhân: Tốc độ đẩy lên tới gần 1.4 Mbps ở kích thước gói cực nhỏ (68B), nằm ngoài vùng bao phủ của tập train URLLC (tập train URLLC có gói tối thiểu là 75B).
  3. `20261031_142020_multi3ue_3`: Thật là URLLC (hướng `bidir`, rate 274 kbps, pkt 106B) bị đoán thành mMTC.
  4. `20261031_143612_multi3ue_1`: Thật là URLLC (hướng `bidir`, rate 1.347 kbps, pkt 74B) bị đoán thành eMBB (gói 74B nhỏ hơn cận dưới 75B của train).
  5. `20261031_142952_multi3ue_2`: Thật là mMTC (hướng `bidir`, rate 166 kbps, pkt 153B) bị đoán thành URLLC.
  6. `20261031_144854_multi3ue_2`: Thật là mMTC (hướng `dl`, rate 162 kbps, pkt 178B) bị đoán thành URLLC.

### 5. Cơ chế phân loại trong `classify_db.py`: Cổng năng lượng và Bỏ phiếu
- **Cổng lọc lưu lượng (Traffic Gate: 5.0 kbit/s)**:
  Trong [run/tools/classify_db.py:14, 107-108](file:///home/henry/thesis_final_one/run/tools/classify_db.py#L14), hệ thống tính tổng thông lượng đường truyền:
  $$\text{kbps} = (\text{dl\_bytes\_per\_s} + \text{ul\_bytes\_per\_s}) \times \frac{8}{1000}$$
  Chỉ những cửa sổ có $\text{kbps} > 5.0$ mới được đưa vào khối dự đoán. Khi chưa có lưu lượng hoặc lưu lượng chỉ là tín hiệu điều khiển RRC/NAS định kỳ rất nhỏ, cửa sổ bị bỏ qua để tránh dự đoán sai trên nhiễu.
- **Quy tắc bỏ phiếu đa số trên tối đa 10 cửa sổ đầu tiên**:
  Trong [run/tools/classify_db.py:116-124](file:///home/henry/thesis_final_one/run/tools/classify_db.py#L116-L124):
  - Lấy các cửa sổ vượt qua cổng lọc, sắp xếp tăng dần theo mốc thời gian `window_start_utc`.
  - Nếu số cửa sổ $n < 3$: Trả về `"chua_du"` (chưa đủ dữ liệu để đưa ra quyết định chắc chắn).
  - Nếu $n \ge 3$: Chỉ lấy tối đa 10 cửa sổ đầu tiên và lấy giá trị xuất hiện nhiều nhất (hàm `.mode()[0]`).
  - Lợi ích thiết kế: Giúp hệ thống đưa ra phán quyết rất sớm (chỉ sau 3–10 giây kể từ khi phiên truyền bắt đầu), không cần chờ hết toàn bộ 60 giây phiên chạy.

### 6. Điều khiển đóng vòng (Closed-loop): E2 SLICE SM, Lệnh ADD, Lệnh ASSOC và Lập lịch
- **Cấu trúc E2 SLICE SM (Service Model ID = 145)**:
  FlexRIC và OAI hỗ trợ chuẩn E2SM-SLICE với các loại bản tin điều khiển được định nghĩa tại [flexric/examples/xApp/c/slice/xapp_slice_cap.c:204-216](file:///home/henry/thesis_final_one/flexric/examples/xApp/c/slice/xapp_slice_cap.c#L204-L216):
  1. `SLICE_CTRL_SM_V0_ADD`: Định nghĩa danh sách các lát cắt logic và tham số cấp phát tài nguyên (STATIC hoặc NVS).
  2. `SLICE_CTRL_SM_V0_UE_SLICE_ASSOC`: Gán một UE cụ thể (xác định qua `rnti`) vào một Slice ID nhất định.
- **Tiếp nhận cấu hình tại E2 Agent gNB**:
  Trong [openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c:37-64](file:///home/henry/thesis_final_one/openairinterface5g/openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c#L37-L64):
  - Khi nhận lệnh `ADD`, E2 Agent trích xuất tỷ lệ cấp phát phần trăm và gọi `nr_slice_ctrl_publish_add(ratios)`.
  - Khi nhận lệnh `ASSOC`, E2 Agent trích xuất cặp `(rnti, dl_id)` và gọi `nr_slice_ctrl_publish_assoc(rnti, dl_id)`.
- **Cơ chế chia sẻ trạng thái Lock-Free Double Buffering**:
  Trong [openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h:27-46](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h#L27-L46), mảng cấu hình `g_slice_cfg[2]` gồm 2 phần tử được hoán đổi thông qua biến nguyên tử `atomic_int g_slice_active_idx`. Luồng E2 Agent ghi dữ liệu vào buffer ẩn rồi tráo chỉ số bằng `atomic_store_explicit(..., memory_order_release)`. Luồng lập lịch vô tuyến đọc buffer hiện hành bằng `atomic_load_explicit(..., memory_order_acquire)`. Nhờ vậy, bộ lập lịch không bao giờ bị nghẽn (không dùng mutex lock), đảm bảo độ trễ thời gian thực cấp độ sub-millisecond.
- **Thuật toán kiểm soát trần tài nguyên (Hard PRB Cap Enactment)**:
  Trong [openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c:294-345](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c#L294-L345):
  - Tính giới hạn PRB tối đa cho slice: `slice_cap[s] = (int)(slice_cfg->prb_ratio[s] * max_rbSize)`.
  - Với băng thông 106 PRB (băng tần n78, 40MHz), khi áp `CAP1=15%`, số PRB trần của Slice 1 là $\lfloor 0.15 \times 106 \rfloor = 15$ PRB.
  - Bộ lập lịch kiểm tra số PRB còn lại: `remaining_slice_prbs = slice_cap[slice] - slice_used[slice]`.
  - Nếu `remaining_slice_prbs < min_rbSize`: Bỏ qua ứng viên, không cấp thêm PRB. Lượng PRB dư không được tái phân bổ cho slice này (đảm bảo tính cô lập tài nguyên nghiêm ngặt).
  - Giới hạn kích thước yêu cầu: `if (rb_req > remaining_slice_prbs) rb_req = remaining_slice_prbs;`.
- **Vì sao Cap quá thấp làm UE mất kết nối (Radio Link Failure)**:
  Kênh truyền vô tuyến 5G NR yêu cầu duy trì liên tục lưu lượng báo hiệu điều khiển (Control Plane / RRC Reconfiguration / Measurement Reports / HARQ Feedback / TCP ACK). Khi gán trần PRB quá thấp (thực nghiệm quét cap ghi nhận tại [docs/STATE_LOG.md:89](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L89) cho thấy khi cap xuống mức $\le 4$ PRB, UE bị mất kết nối hoàn toàn). Do đó, hệ thống bắt buộc phải duy trì một ngưỡng sàn an toàn `FLOOR=15%` (tương đương ~15 PRB) trong [run/tools/closed_loop_cap.sh:3-4](file:///home/henry/thesis_final_one/run/tools/closed_loop_cap.sh#L3-L4) để bảo vệ kết nối vô tuyến của UE không bị rớt.

---

## D. CÁC CẠM BẪY ĐÃ BIẾT (KNOWN PITFALLS)

Dưới đây là bảng đối chiếu, kiểm tra từng cạm bẫy kỹ thuật trong mã nguồn:

| Cạm bẫy kỹ thuật | Trạng thái xác minh | Căn cứ trong mã nguồn (`file:dòng`) | Phân tích chi tiết và Hướng xử lý |
| :--- | :--- | :--- | :--- |
| **1. `train_save.py` ghi đè `slice_clf_v1.joblib`** | **XÁC NHẬN** | [run/tools/train_save.py:27-28](file:///home/henry/thesis_final_one/run/tools/train_save.py#L27-L28) | Lệnh `joblib.dump(..., path)` ghi đè trực tiếp lên file mô hình chính đang dùng chung mà không có cơ chế backup file cũ. Nếu chạy lại mà tập dữ liệu bị thay đổi, mô hình đang chạy online sẽ bị ảnh hưởng. |
| **2. Bảng RNTI/ASSOC trong gNB không bị xóa giữa các lần gửi ADD** | **XÁC NHẬN** | [openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h:38-44](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h#L38-L44) | Hàm `nr_slice_ctrl_publish_add()` sao chép lại toàn bộ `g_slice_cfg[curr]` (bao gồm cả mảng `rnti_table` cũ). Lệnh ADD không reset bảng ASSOC. Vì vậy giữa các lần chạy thí nghiệm độc lập bắt buộc phải khởi động lại gNB và UE ([docs/STATE_LOG.md:95](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L95)). |
| **3. Lệnh ADD phải gửi đủ 3 slice, slice thiếu có cap 0** | **XÁC NHẬN** | [openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c:40-52](file:///home/henry/thesis_final_one/openairinterface5g/openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c#L40-L52) | Mảng `ratios` được khởi tạo bằng 0: `float ratios[4] = {0.0f}`. Vòng lặp chỉ gán các slice có trong bản tin ADD. Slice nào không được liệt kê trong bản tin sẽ nhận tỷ lệ 0.0 (tương đương 0 PRB, làm khóa cứng slice đó). Do đó xApp [xapp_slice_cap.c:54-64](file:///home/henry/thesis_final_one/flexric/examples/xApp/c/slice/xapp_slice_cap.c#L54-L64) luôn phải gửi đủ cả 3 slice `CAP1, CAP2, CAP3`. |
| **4. `build_dataset.py` ghép UE theo thứ tự attach; nhánh dự phòng** | **XÁC NHẬN** | [run/tools/build_dataset.py:204-253](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L204-L253) | Hàm `map_manifest_entries` ưu tiên ghép 1-1 theo thứ tự attach (`ue_start_ts` so với `t_start` trong context gNB log). Nếu không đủ điều kiện, code rơi vào 2 nhánh dự phòng (fallback). Trong toàn bộ batch chuẩn 18 run hoán vị, số mẫu rơi vào nhánh dự phòng bằng 0 tuyệt đối ([results/map_check.out:20](file:///home/henry/thesis_final_one/results/map_check.out#L20): `TONG = [388689, 0, 0]`). |
| **5. `sqlite3_wrapper.c` từng dùng buffer 2048 cho nhiều UE** | **XÁC NHẬN** | [flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c:1036](file:///home/henry/thesis_final_one/flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c#L1036) | Bản gốc của FlexRIC cấp phát `char buffer[2048]`. Mỗi dòng MAC UE chiếm tối đa 1024 bytes ([sqlite3_wrapper.c:330](file:///home/henry/thesis_final_one/flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c#L330)). Khi mở rộng lên 10 UE, kích thước vượt quá 2048 làm kích hoạt `assert(out_len >= max)` gây crash xApp ([docs/STATE_LOG.md:107](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L107)). Đã được vá sửa thành `buffer[32768]` vào ngày 03/11. |
| **6. `classify_db.py` không dùng được cho DB đang ghi dở** | **XÁC NHẬN** | [run/tools/classify_db.py:36-39](file:///home/henry/thesis_final_one/run/tools/classify_db.py#L36-L39) | `classify_db.py` thực hiện sao chép file vật lý các file `-wal` và `-shm` sang thư mục tạm trước khi mở SQLite connection. Khi database đang có tiến trình xApp ghi dữ liệu liên tục, việc copy file WAL ở cấp độ OS không có tính nguyên tử, dễ gây rách trang (page tearing) làm hỏng DB tạm ([docs/STATE_LOG.md:99](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L99)). Đối với DB đang ghi, bắt buộc phải dùng cơ chế `sqlite3_backup` từ kết nối URI `?mode=ro` như trong `live_once.py`. |
| **7. Binary gNB (build 31/10 22:17) khác lúc thu dữ liệu train** | **XÁC NHẬN** | `openairinterface5g/build/nr-softmodem` mtime Oct 31 22:17 | Tập dữ liệu train được thu thập từ các batch ngày 29/10 (`batch_20261029_223406`) và 31/10 buổi sáng. Bản vá Closed-loop slice control được biên dịch vào gNB lúc 22:17 ngày 31/10/2026. Tuy nhiên, khi chưa có cờ `enabled = true` từ xApp, nhánh mã mới trả về nguyên vẹn logic gốc byte-for-byte ([openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h:70-79](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h#L70-L79)). |
| **8. Ý nghĩa cột `dt_ok` / `b_dt_ok`** | **XÁC NHẬN** | [run/tools/build_dataset.py:585, 638](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L585) | `b_dt_ok` kiểm tra tính ổn định của chu kỳ thu thập PDCP slot 10ms. Khoảng cách thời gian $\Delta t$ giữa 2 bản tin PDCP liên tiếp phải nằm trong khoảng dung sai $\pm 20\%$ của 10.000 $\mu$s (tức $8.000 \le \Delta t \le 12.000$ $\mu$s). Nếu CPU máy bị quá tải hoặc chạy powersave governor, chu kỳ bị trễ nhịp và `b_dt_ok` bị tụt xuống `False`. |

---

## E. GIỚI HẠN TRUNG THỰC CỦA HỆ THỐNG (HONEST LIMITATIONS)

Dựa trên việc đọc trực tiếp mã nguồn của hệ thống, sinh viên cần trình bày rõ các giới hạn vật lý và thuật toán trước hội đồng một cách trung thực:
1. **Môi trường kênh truyền lý tưởng (RFsim)**:
   Hệ thống chạy trên bộ mô phỏng kênh vô tuyến phần mềm nội bộ OAI rfsim ([run/start_gnb.sh:9](file:///home/henry/thesis_final_one/run/start_gnb.sh#L9) và [run/tools/start_ue_ns.sh:11](file:///home/henry/thesis_final_one/run/tools/start_ue_ns.sh#L11)), không mô phỏng suy hao đa đường thực tế, pha-đinh (fading), dịch Doppler hay nhiễu giao thoa giữa các cell lân cận. Tỷ lệ lỗi gói và HARQ retransmission chủ yếu phản ánh tắc nghẽn tài nguyên logic.
2. **Lưu lượng mạng là tải tổng hợp nhân tạo (Synthetic Traffic)**:
   Lưu lượng được sinh bởi công cụ `iperf3` với các tốc độ phát cố định trong `plan.tsv` ([run/tools/capture_multi.sh:18-25, 45](file:///home/henry/thesis_final_one/run/tools/capture_multi.sh#L18-L25)). Đây không phải là hành vi sử dụng thực tế của con người (vốn có tính chất mở web ngắt quãng, xem video thích ứng DASH/HLS hay các gói điều khiển công nghiệp thực tế).
3. **Nhãn dữ liệu gắn liền với kịch bản tải**:
   Trong pha huấn luyện, nhãn lát mạng (SST 1/2/3) được gán tương ứng trực tiếp với profile phát tải (`embb`, `urllc`, `mmtc`) ([run/tools/perm_specs.py:3](file:///home/henry/thesis_final_one/run/tools/perm_specs.py#L3)). Khi một UE thuộc Slice URLLC nhưng vô tình phát sinh tải có đặc tính lưu lượng lớn giống hệt eMBB, mô hình sẽ phân loại dựa trên đặc trưng tải chứ không thể đọc được cấu hình SIM bên trong thiết bị.
4. **Phân loại theo đợt (Batch/Windowed Classification)**:
   Mô hình không phân loại gói tin theo thời gian thực ở cấp độ vi giây (per-packet), mà phân loại dựa trên các thống kê gom cụm theo cửa sổ trượt 1 giây ([run/tools/build_dataset.py:9, 331](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L9)) và cần tối thiểu 3 cửa sổ có dữ liệu lưu lượng để hoàn tất bỏ phiếu ([run/tools/classify_db.py:121](file:///home/henry/thesis_final_one/run/tools/classify_db.py#L121)). Do đó, độ trễ phát hiện nhỏ nhất của hệ thống là khoảng 3 giây.
5. **Cơ chế điều khiển PRB đơn hướng đường xuống (Downlink-only Hard Cap)**:
   Mã nguồn điều khiển trong bộ lập lịch [gNB_scheduler_dlsch_default_policies.c:294-345](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c#L294-L345) chỉ can thiệp vào bộ lập lịch đường xuống (`nr_dl_proportional_fair`), chưa hỗ trợ điều khiển đường lên Uplink (`gNB_scheduler_ulsch.c`).

---

## F. 20 CÂU HỎI HỘI ĐỒNG BẢO VỆ VÀ CÂU TRẢ LỜI CĂN CỨ THEO CODE

**Câu 1: Bản tin E2 nào được dùng để truyền thông tin thống kê vô tuyến từ gNB lên RIC?**  
- **Trả lời**: Bản tin E2AP INDICATION mang các Service Model định kỳ 10ms gồm MAC SM (ID 142), RLC SM (ID 143), PDCP SM (ID 144) và GTP SM (ID 146).  
- **Căn cứ**: [flexric/examples/xApp/c/monitor/xapp_gmrp_rate.c:28-44](file:///home/henry/thesis_final_one/flexric/examples/xApp/c/monitor/xapp_gmrp_rate.c#L28-L44).

**Câu 2: Tại sao phải sử dụng vi phân ($\Delta$) bộ đếm thay vì dùng trực tiếp giá trị đọc được từ SQLite?**  
- **Trả lời**: Các trường trong DB là bộ đếm tích lũy đơn điệu tăng từ khi bật máy. Dùng trực tiếp sẽ khiến giá trị phụ thuộc vào thời điểm đo, làm mô hình học vẹt mốc thời gian. Vi phân $\Delta$ giữa hai cửa sổ 1 giây phản ánh chính xác lượng tài nguyên tiêu thụ trong đúng 1 giây đó.  
- **Căn cứ**: [run/tools/build_dataset.py:446-449, 489-491, 519-521](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L446-L449).

**Câu 3: Con số độ chính xác 0.889 trong luận văn được tính toán như thế nào?**  
- **Trả lời**: Huấn luyện Random Forest 150 cây trên 30 run gán cứng (90 đơn vị UE) và kiểm thử trên 18 run hoán vị (54 đơn vị UE). Mô hình đoán đúng 48 trên 54 đơn vị UE: $48/54 \approx 0.8889$.  
- **Căn cứ**: [run/tools/train_save.py:23-31](file:///home/henry/thesis_final_one/run/tools/train_save.py#L23-L31), [results/train_save.out:2](file:///home/henry/thesis_final_one/results/train_save.out#L2), [results/model_card.txt:7](file:///home/henry/thesis_final_one/results/model_card.txt#L7).

**Câu 4: Cổng lọc lưu lượng 5 kbit/s có vai trò gì và tại sao không chọn 0 kbps?**  
- **Trả lời**: Khi UE ở trạng thái rỗi hoặc mới khởi tạo, kênh truyền chỉ có vài gói tin báo hiệu RRC/NAS ngắt quãng dưới 5 kbps. Nếu dự đoán ở giai đoạn này, mô hình sẽ phân loại sai trên nhiễu nền. Ngưỡng 5 kbps giúp tách biệt pha có tải thực sự (`traffic`).  
- **Căn cứ**: [run/tools/classify_db.py:14, 107-108](file:///home/henry/thesis_final_one/run/tools/classify_db.py#L14), [results/replay_gate.out:1-6](file:///home/henry/thesis_final_one/results/replay_gate.out#L1-L6).

**Câu 5: Tại sao trong hàm bỏ phiếu lại chọn tối đa 10 cửa sổ đầu tiên thay vì lấy mode của toàn bộ phiên chạy?**  
- **Trả lời**: Để tối ưu độ trễ đưa ra quyết định đóng vòng. Hệ thống chỉ cần 3 đến 10 giây đầu tiên để nhận diện lát mạng và lập tức áp trần PRB, không cần chờ hết toàn bộ 60 giây phiên truyền. Thực nghiệm chứng minh độ chính xác khi $k \ge 3$ ổn định ở mức 0.889 không đổi so với $k=60$.  
- **Căn cứ**: [run/tools/classify_db.py:121-123](file:///home/henry/thesis_final_one/run/tools/classify_db.py#L121-L123), [results/replay_k.out:2-7](file:///home/henry/thesis_final_one/results/replay_k.out#L2-L7).

**Câu 6: Làm thế nào để gNB biết một gói tin hoặc UE thuộc về Slice nào khi lập lịch?**  
- **Trả lời**: Mặc định gNB lấy từ thông tin thiết lập PDU Session của mạng lõi (`cand->nssai.sst`). Trong nhánh đóng vòng, xApp gửi thêm bản tin E2 ASSOC để ghi đè ánh xạ RNTI sang Slice ID nội bộ trong bảng `rnti_table`.  
- **Căn cứ**: [openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h:70-79](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h#L70-L79), [gNB_scheduler_dlsch_default_policies.c:313](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c#L313).

**Câu 7: Cơ chế điều khiển phân bổ PRB trong bộ lập lịch gNB hoạt động theo nguyên lý nào?**  
- **Trả lời**: Bộ lập lịch tính toán trần PRB: `slice_cap = prb_ratio * max_rbSize`. Trong mỗi khe lập lịch, nếu tổng số PRB đã cấp cho slice chạm ngưỡng trần, bộ lập lịch sẽ từ chối cấp thêm cho các UE thuộc slice đó và để các PRB còn lại ở trạng thái rảnh.  
- **Căn cứ**: [openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c:301, 316, 335](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c#L301).

**Câu 8: Tại sao khi áp trần PRB cho Slice eMBB xuống 15%, thông lượng của UE1 lại giảm từ 50 Mbps xuống ~15 Mbps?**  
- **Trả lời**: Kênh truyền n78 có tổng cộng 106 PRB. Khi áp trần 15%, lát cắt eMBB chỉ được dùng tối đa $\lfloor 0.15 \times 106 \rfloor = 15$ PRB trong mỗi khe thời gian (slot). Với số PRB bị giới hạn chỉ còn 1/7 so với ban đầu, dung lượng truyền tải giảm tương ứng về khoảng 15 Mbps.  
- **Căn cứ**: [openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c:301](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c#L301), [results/closedloop_3ue_*.out](file:///home/henry/thesis_final_one/results/cl3_runs/).

**Câu 9: Bản tin E2 CONTROL trong xApp điều khiển slice thuộc Service Model nào và gồm những kiểu bản tin gì?**  
- **Trả lời**: Thuộc E2SM-SLICE (Service Model ID = 145). Sử dụng 2 kiểu bản tin điều khiển: `SLICE_CTRL_SM_V0_ADD` (thiết lập tỷ lệ lát cắt) và `SLICE_CTRL_SM_V0_UE_SLICE_ASSOC` (gán UE RNTI vào lát cắt).  
- **Căn cứ**: [flexric/examples/xApp/c/slice/xapp_slice_cap.c:204-216, 255-263](file:///home/henry/thesis_final_one/flexric/examples/xApp/c/slice/xapp_slice_cap.c#L204-L216).

**Câu 10: Tại sao trong các kịch bản thực nghiệm, UE thuộc Slice 1 ban đầu lại được gán SST=3 ở mạng lõi?**  
- **Trả lời**: Đây là thiết kế thực nghiệm tráo đổi nhãn (Permutation Test) có chủ đích trong `closed_loop_3ue.sh`. Việc gán SIM ở Core có SST=3 nhưng bơm tải kiểu eMBB chứng minh rằng hệ thống ML đã tự động nhận diện đúng bản chất lưu lượng (phát hiện ra eMBB) và xApp đã gửi bản tin ASSOC gán lại UE về Slice 1 để áp trần thành công.  
- **Căn cứ**: [run/tools/closed_loop_3ue.sh:19, 33-36](file:///home/henry/thesis_final_one/run/tools/closed_loop_3ue.sh#L19), [docs/STATE_LOG.md:92](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L92).

**Câu 11: Ý nghĩa của pha B (Cap 15% nhưng chưa ASSOC) trong kịch bản đóng vòng là gì?**  
- **Trả lời**: Pha B đóng vai trò làm nhóm đối chứng (Control Group). Khi gNB đã nhận cấu hình trần 15% cho Slice 1 nhưng chưa có lệnh ASSOC gán UE vào Slice 1, thông lượng của UE vẫn giữ nguyên ở mức cao (~50.7 Mbps). Điều này chứng minh trần PRB chỉ tác động đúng đích sau khi có lệnh ASSOC.  
- **Căn cứ**: [run/tools/closed_loop_assoc.sh:13-15](file:///home/henry/thesis_final_one/run/tools/closed_loop_assoc.sh#L13-L15), [run/tools/closed_loop_3ue.sh:20](file:///home/henry/thesis_final_one/run/tools/closed_loop_3ue.sh#L20).

**Câu 12: Cột `b_dt_ok` trong dataset đại diện cho điều gì và có ảnh hưởng đến việc huấn luyện không?**  
- **Trả lời**: `b_dt_ok` kiểm tra tính đều đặn của chu kỳ lấy mẫu 10ms ở tầng PDCP ($8.000 \le \Delta t \le 12.000$ $\mu$s). Chỉ các hàng có `b_dt_ok = True` mới được đưa vào tập huấn luyện và đánh giá để loại bỏ các cửa sổ bị méo dạng do CPU giật cục.  
- **Căn cứ**: [run/tools/build_dataset.py:585, 638](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L585), [run/tools/train_save.py:17](file:///home/henry/thesis_final_one/run/tools/train_save.py#L17).

**Câu 13: Khác biệt giữa bộ đặc trưng cơ sở (base) và bộ đặc trưng burstiness (`b_*`) là gì?**  
- **Trả lời**: Bộ base gồm 33 đặc trưng vi phân 1 giây (throughput, packet size, PRB, HARQ, BSR, PHR). Bộ burstiness gồm 12 đặc trưng bổ sung tính toán ở thang đo 10ms (độ lệch chuẩn, hệ số biến thiên CV, tỷ lệ khe rỗng zero fraction, p95 over mean).  
- **Căn cứ**: [run/tools/build_dataset.py:52-60, 626-638](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L52-L60), [run/tools/train_eval2.py:20-22](file:///home/henry/thesis_final_one/run/tools/train_eval2.py#L20-L22).

**Câu 14: Tại sao trong mô hình chính thức `slice_clf_v1.joblib` không sử dụng các đặc trưng burstiness?**  
- **Trả lời**: Thực nghiệm đánh giá chéo tại `final_eval.out` cho thấy bộ `base` đạt độ chính xác 0.889 trên tập test hoán vị, trong khi `base+burst` chỉ đạt 0.853 (bị giảm do các đặc trưng 10ms nhạy cảm với jitter của môi trường CPU ảo hóa). Do đó bộ `base` ổn định và khái quát hóa tốt hơn.  
- **Căn cứ**: [results/final_eval_perm18only.out:17-34](file:///home/henry/thesis_final_one/results/final_eval_perm18only.out#L17-L34), [results/model_card.txt:4, 8](file:///home/henry/thesis_final_one/results/model_card.txt#L4).

**Câu 15: Hệ thống giải quyết hiện tượng xung đột dữ liệu giữa luồng đọc E2 Agent và luồng ghi Scheduler như thế nào?**  
- **Trả lời**: Bằng kỹ thuật Lock-free Double Buffering trong `nr_slice_prb_ctrl.h`. Dùng mảng 2 phần tử và một biến chỉ mục nguyên tử `atomic_int g_slice_active_idx`. Luồng E2 ghi vào buffer rảnh rồi tráo con trỏ bằng `memory_order_release`, bộ lập lịch đọc bằng `memory_order_acquire` mà không cần mutex lock.  
- **Căn cứ**: [openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h:27-46](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h#L27-L46).

**Câu 16: Tại sao lỗi tràn bộ đệm từng xảy ra trong `sqlite3_wrapper.c` khi mở rộng lên 10 UE?**  
- **Trả lời**: FlexRIC ban đầu cố định kích thước buffer tạo chuỗi SQL là 2048 bytes (`char buffer[2048]`), trong khi hàm ghi mỗi UE yêu cầu bộ đệm tối thiểu 1024 bytes. Khi có 10 UE cùng gửi bản tin trong một chu kỳ, lệnh ghi vượt quá 2048 bytes vi phạm `assert(out_len >= max)`.  
- **Căn cứ**: [flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c:331, 1036](file:///home/henry/thesis_final_one/flexric/src/xApp/db/sqlite3/sqlite3_wrapper.c#L331), [docs/STATE_LOG.md:107-109](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L107-L109).

**Câu 17: Tại sao mô hình học máy bị đoán sai 2 mẫu URLLC kích thước gói nhỏ trong tập test?**  
- **Trả lời**: Trong tập train, kích thước gói nhỏ nhất của URLLC là 75 bytes. Trong tập test hoán vị, hàm sinh ngẫu nhiên tạo ra 2 mẫu có kích thước gói là 68 bytes và 74 bytes. Do nằm ngoài miền giá trị phân phối đã học (Out-of-Distribution), mô hình bị nhầm lẫn sang eMBB.  
- **Căn cứ**: [results/don_vi_sai.out:4, 6](file:///home/henry/thesis_final_one/results/don_vi_sai.out#L4), [results/bad_vs_train.out:20, 26](file:///home/henry/thesis_final_one/results/bad_vs_train.out#L20).

**Câu 18: Sự khác biệt cơ bản giữa việc chạy phân loại trực tiếp qua SQLite DB của xApp C và xApp Python (`py_probe.py`) là gì?**  
- **Trả lời**: xApp C (`xapp_gmrp_rate`) ghi dữ liệu liên tục vào SQLite theo cơ chế streaming của mã C tối ưu. xApp Python sử dụng SWIG wrapper để gọi backend C, DB được ghi vào `/tmp/xapp_db_*`. Khi chạy vòng lặp đọc đồng thời từ Python xApp, cần thiết lập biến môi trường `GLIBC_TUNABLES` và `LD_PRELOAD` để giải quyết lỗi execstack của thư viện ASN.1.  
- **Căn cứ**: [run/tools/live_py_loop.py:64-70](file:///home/henry/thesis_final_one/run/tools/live_py_loop.py#L64-L70), [docs/STATE_LOG.md:82-84](file:///home/henry/thesis_final_one/docs/STATE_LOG.md#L82-L84).

**Câu 19: Làm cách nào trích xuất nhãn thực tế (`ground truth`) khi đánh giá chất lượng phân loại mà không làm rò rỉ dữ liệu vào mô hình?**  
- **Trả lời**: Nhãn thực tế được lưu độc lập trong `manifest.json` (tạo từ `plan.tsv` lúc sinh tải) và được kiểm chứng đối soát chéo với bản tin KPM SM. Cột `label_manifest` được dùng duy nhất làm biến mục tiêu $y$ khi huấn luyện hoặc để tính hàm chấm điểm, tuyệt đối không nằm trong danh sách đặc trưng $X$.  
- **Căn cứ**: [run/tools/build_dataset.py:367, 647](file:///home/henry/thesis_final_one/run/tools/build_dataset.py#L367), [run/tools/train_save.py:18-20](file:///home/henry/thesis_final_one/run/tools/train_save.py#L18-L20).

**Câu 20: Nếu lưu lượng của lát cắt eMBB bị bóp xuống 15%, tài nguyên PRB dôi dư có tự động cấp cho lát cắt khác không?**  
- **Trả lời**: Không. Thuật toán hiện tại là Hard Slicing (cô lập nghiêm ngặt). Khi UE thuộc lát cắt eMBB dùng hết 15 PRB, các PRB còn lại trong khung truyền bị bỏ trống (unused), không cho phép chia sẻ động cho slice khác. Điều này bảo vệ tính độc lập và cam kết SLA cho các lát cắt ưu tiên cao.  
- **Căn cứ**: [openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c:318](file:///home/henry/thesis_final_one/openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c#L318).

---

## G. DANH SÁCH ĐIỂM CHƯA KIỂM CHỨNG VÀ FILE BỎ QUA

### 1. Danh sách các điểm ghi chú "CHƯA KIỂM CHỨNG"
1. **Khả năng tương thích trên phần cứng USRP SDR thực tế**: Toàn bộ hệ thống mới được đo kiểm trên kênh mô phỏng vô tuyến ảo RFsim (`--rfsim`). Hành vi lập lịch và suy hao công suất khi kết nối qua phần cứng vô tuyến USRP B210/N310 chưa được kiểm chứng thực tế trong codebase này.
2. **Cơ chế điều khiển PRB đường lên (Uplink PRB Cap)**: Bộ lập lịch `gNB_scheduler_ulsch.c` chưa được tích hợp bản vá đọc `nr_slice_prb_ctrl.h`. Cơ chế đóng vòng hiện tại mới chỉ hoạt động cho Downlink.
3. **Ảnh hưởng lâu dài của hiện tượng crash khi dừng xApp Python**: Trong `STATE_LOG.md` (ngày 01/11), ghi nhận xApp Python đôi khi gặp lỗi `assoc_rb_tree_extract, core dumped` khi thoát tiến trình. Nguyên nhân sâu xa trong cơ chế giải phóng bộ nhớ của thư viện SWIG FlexRIC chưa được giải quyết dứt điểm.

### 2. Danh sách các file nhị phân / dữ liệu lớn không đọc trực tiếp bằng script thực thi
Theo đúng quy tắc an toàn, các file nhị phân và dữ liệu lớn sau đây chỉ được kiểm tra metadata qua shell (ls/stat), không thực thi mã độc hại:
- `openairinterface5g/build/nr-softmodem` (Binary gNB, 123MB).
- `flexric/build/examples/ric/nearRT-RIC` (Binary RIC).
- `flexric/build_py/libasn1_nr_rrc.so` (Thư viện chia sẻ ASN.1, 24MB).
- `models/slice_clf_v1.joblib` (Chỉ đọc nội dung metadata `keys()`, `cols`, `train` qua script Python nhỏ, không nạp chạy dự đoán).
- `run/tools/log.txt` (File log rác kích thước ~70MB, bỏ qua để tránh tràn bộ nhớ).
- Toàn bộ các cơ sở dữ liệu SQLite trong các run (`gmrp.db`, `kpm_sst*.db`).
