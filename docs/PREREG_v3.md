# PREREG v3: bổ sung train URLLC + đánh giá v1/v2 trên tập test mới (viết 2026-11-18, TRƯỚC khi chạy)
Trạng thái (cập nhật 2026-11-18 15:20): train 4000-4023 ĐÃ CHẠY (24/24 OK); v2 ĐÃ TRAIN (hash ở phụ lục mục 7); batch test 5000-5023 ĐÃ CHẠY (batch_20261118_135913, 24/24 OK).

## 0. Vị thế của phân tích
- v1 (đóng băng, models/slice_clf_v1.joblib, sha256=890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0) là KẾT QUẢ CHÍNH và không bị thay thế.
- v2 là phân tích khắc phục sau khi quan sát (post-hoc remediation): được thiết kế SAU khi thấy lỗi URLLC 100 B ở các thí nghiệm trước. v2 KHÔNG phải bằng chứng độc lập về tổng quát hóa. Mọi báo cáo phải nêu điều này.
- Đơn vị lấy mẫu chính là RUN (3 UE của một run dùng chung cell và seed, không độc lập). Số liệu mức UE chỉ mô tả.

## 1. Mục tiêu
(a) Bổ sung train phủ vùng payload URLLC 80-300 B, hướng bidir/dl (train hiện có chỉ 1 đơn vị URLLC gói <=100 B: (625 kbps, 75 B, ul), theo results/train_coverage.out).
(b) Đánh giá v1 và v2 trên CÙNG tập test mới (mục 3), kèm 2 mức payload giữ lại để kiểm tra nội suy.

## 2. Tập train bổ sung (24 run)
- Seed 4000-4023 (24 run x 3 UE = 72 đơn vị). Seed thay thế nếu loại run: 4024, 4025, ...
- Script: run/tools/run_batch_v3.sh gọi perm_specs_v3.py và capture_multi_v3.sh. Hai file này là bản sao của perm_specs_B.py / capture_multi_B.sh (bản _B giữ nguyên, không sửa) chỉ khác công thức ánh xạ và danh sách cell bên dưới. Ghi sha256 của cả 5 file (run_batch_v3.sh, perm_specs_v3.py, capture_multi_v3.sh, và bản _B gốc để đối chiếu) vào phụ lục mục 7 và results/v3_hashes.out TRƯỚC khi chạy.
- URLLC: tốc độ 300 kbps cố định. 10 cell, thứ tự chỉ số:
  0:(100 B,bidir) 1:(100 B,dl) 2:(80 B,bidir) 3:(80 B,dl) 4:(150 B,bidir) 5:(150 B,dl) 6:(200 B,bidir) 7:(200 B,dl) 8:(300 B,bidir) 9:(300 B,dl)
- eMBB và mMTC: giữ đúng cách sinh của capture_multi_B.sh (nhánh v1: eMBB rate randint(2000,20000) kbps, payload randint(800,1400), dl; mMTC rate randint(2,40), payload randint(20,120), ul — đã xác nhận từ capture_multi_B.sh dòng 23, 25).
- Ánh xạ (i = seed - 4000, i = 0..23): cell = i % 10; perm = i % 6, với perm là chỉ số vào list(itertools.permutations(range(3))) (xác nhận quy ước list(itertools.permutations(range(3))) từ perm_specs_B.py dòng 5).
  => mỗi hoán vị đúng 4 run (cân bằng). Do 10 không chia hết 24 nên số run mỗi cell KHÔNG bằng nhau: cell 0-3 có 3 run, cell 4-9 có 2 run (100 B và 80 B được ưu tiên vì là vùng yếu đã biết). Cặp (cell,perm) đều phân biệt (chu kỳ lcm(10,6)=30 > 24). Script phải in bảng đếm (cell x perm) và lưu vào results/v3_plan_train.out để kiểm.
- Kiểm trùng seed (lưu results/v3_seed_check.out, làm trước khi chạy, phải rỗng):
  1. gom mọi seed trong run/data/batch_*/batch_log.tsv; 2. grep seed trong run/data/runs*/*/manifest.json (gồm runs_bad); 3. seed nêu trong docs/PREREG*.md và docs/STATE_LOG.md (900, 918, 919, 920, 2000-2006...); 4. đảm bảo 4000-4023, 5000-5023 và 9000 không xuất hiện ở đâu.

## 3. Tập test mới (24 run)
- Seed 5000-5023 (24 run x 3 UE = 72 đơn vị). Seed thay thế: 5024, 5025, ... Chỉ dùng MỘT lần cho đánh giá cuối; không dùng để huấn luyện, chọn cấu hình, chẩn đoán hay chỉnh ngưỡng.
- URLLC 300 kbps, 8 cell, chỉ số:
  0:(100 B,bidir) 1:(100 B,dl) 2:(300 B,bidir) 3:(300 B,dl)   <- profile chuẩn (có trong train v2)
  4:(120 B,bidir) 5:(120 B,dl) 6:(250 B,bidir) 7:(250 B,dl)   <- payload GIỮ LẠI, không có trong train v2
- Ánh xạ (j = seed - 5000, j = 0..23): cell = j % 8; perm = j % 6. Mỗi cell 3 run, mỗi hoán vị 4 run, cặp (cell,perm) phân biệt (lcm(8,6)=24). Lưu bảng đếm vào results/v3_plan_test.out.
- 120 B nằm giữa 100 và 150 B, 250 B nằm giữa 200 và 300 B của train: đây là NỘI SUY, không phải ngoại suy. Không được diễn giải là kiểm chứng ngoại suy.
- eMBB/mMTC như mục 2 (nhánh v1 của capture_multi_v3.sh, không dùng PLANSET=v2).
- Lệnh test: `PERM=1 ./run_batch_v3.sh 24 5000 60` (từ run/tools), KHÔNG đặt PLANSET=v2: PLANSET=v2 tắt lưới cell và sinh URLLC ngẫu nhiên (phát hiện từ smoke test seed 9000, 2026-11-18). planset.txt của batch test phải là `PLANSET=v1`.
- Chỉ chạy test sau khi v2 đã train xong và sha256 v2 đã ghi vào phụ lục mục 7.

## 4. Quy tắc quyết định (cố định trước khi chạy)
- Dữ liệu train v2: train 30 cũ (batch_20261029_223406, seed 500-529, PLANSET=v2) + train mới (4000-4023, run hợp lệ).
- Mô hình: RandomForestClassifier(n_estimators=150, random_state=0, n_jobs=-1 như v1; n_jobs không ảnh hưởng kết quả), mọi tham số khác mặc định sklearn 1.9.0, GIỐNG HỆT v1. 33 cột theo thứ tự pack["cols"] của v1, fillna(0.0), float32.
- Bộ lọc dòng HUẤN LUYỆN (sửa 2026-11-18, xem ERRATUM mục 8) = bộ lọc của train_save.py (cách v1 thực sự được train): phase == "traffic" & label_agree != False & b_dt_ok == True. Áp dụng cho cả 30 run cũ và 24 run mới. Kiểm chứng: train lại 30 run cũ bằng bộ lọc này cho 150 cây trùng v1.
- File mỗi run: dataset_v2.csv nếu có, không thì dataset.csv (30 run cũ dùng dataset_v2.csv, 24 run mới dùng dataset.csv).
- Đánh giá đơn vị (GroupKFold và test): trên các dòng label_agree != False của run (như tie_count.py), rồi quy tắc classify_db.py bên dưới.
- Script huấn luyện: run/tools/train_v2.py, lưu models/slice_clf_v2.joblib; models/slice_clf_v1.joblib giữ nguyên, không ghi đè.
- GroupKFold(5) theo run_dir trên toàn bộ train CHỈ để báo cáo độ ổn định; không tuning siêu tham số, không chọn cấu hình bằng nó.
- Quy tắc đơn vị như classify_db.py (cổng tổng tốc độ 5 kbit/s, n>=3 cửa sổ, bỏ phiếu đa số tối đa 10 cửa sổ đầu, hòa -> nhãn số nhỏ nhất). Đơn vị bị bỏ qua tính là SAI.
- KHÔNG đặt ngưỡng thắng/thua cho v2. Báo cáo song song v1 và v2 trên cùng tập test; v1 là kết quả chính.

## 5. Chỉ số báo cáo (v1 và v2, cùng tập test)
- Bộ lọc dòng đánh giá (xác định tại Bước 1, khớp classify_db.py và tie_count.py): lọc các dòng `label_agree != False` (với các run OK, giữ 100% dòng), áp cổng thông lượng `(dl_bytes_per_s.fillna(0) + ul_bytes_per_s.fillna(0)) * 8 / 1e3 > 5.0`.
- Quy tắc quyết định đơn vị (classify_db.py): mỗi `cu_ue_id`, lọc `kbps > 5.0`, sắp xếp `window_start_utc` tăng dần. Nếu n < 3 cửa sổ -> "chua_du" (tính là SAI). Nếu n >= 3, lấy `head(10)`, bỏ phiếu đa số `mode()`; hòa phiếu chọn nhãn có chỉ số nhỏ nhất (`iloc[0]`). Mẫu số chuẩn = 3 x số run (72 đơn vị cho 24 run test). Đơn vị bị bỏ qua/thiếu cửa sổ tính là SAI.
- Chính: số đơn vị đúng / 72, và số đúng theo run.
- Recall theo lớp (eMBB/URLLC/mMTC).
- Recall theo profile: 3 bin payload của UE: Small (<= 150 B), Medium (151-350 B), Large (> 350 B). Lưu ý: bin tương quan với lớp (eMBB gần như luôn Large, mMTC Small), nên BẮT BUỘC báo cáo thêm recall URLLC theo từng cell test (8 cell, mỗi cell 3 run) và nêu rõ cỡ mẫu nhỏ.
- Bootstrap theo run: 2000 lần, numpy RandomState(0), lấy mẫu lại run có hoàn lại, khoảng percentile 2.5-97.5%.
- So sánh v1 vs v2: chênh lệch số đúng trên cùng đơn vị, bảng 2x2 (đúng/sai v1 x v2), bootstrap ghép cặp theo run. KHÔNG dùng p-value làm kết luận; chỉ mô tả.

## 6. Điều kiện hợp lệ của một run (tự động kiểm trong run_batch_v3.sh)
- Đầu mỗi run: governor == performance trên MỌI CPU; số tiến trình Chrome == 0; MemAvailable >= 4 GiB; ghi loadavg (1/5/15 phút). Ghi tất cả vào conditions.txt trong thư mục run, cộng một dòng vào batch_conditions.tsv của batch. Vi phạm -> DỪNG ngay toàn batch (không chạy tiếp, không tự sửa).
- Đủ UE attach (6 tiến trình nr-uesoftmodem, 3 UE có IP), label_agree False = 0 và True >= 150, traffic không lỗi (tiêu chí của run_batch.sh).
- Chỉ loại run vì lỗi hạ tầng TRƯỚC khi đánh giá (sudo timeout, xApp abort trước classify, core/gNB không sẵn sàng). Không loại hay chạy lại theo kết quả. Mọi run bị loại: ghi seed + lý do vào results/v3_excluded.txt.

## 7. Hash / bằng chứng
- Trước khi chạy: sha256 của model v1, run_batch.sh, run_batch_v3.sh, perm_specs_B.py, perm_specs_v3.py, capture_multi_B.sh, capture_multi_v3.sh, build_dataset.py, classify_db.py, train_v2.py (nếu chưa tồn tại: ghi "train_v2.py chưa viết, hash bổ sung trước khi train"), lưu vào results/v3_hashes.out.
- Sau train: sha256 models/slice_clf_v2.joblib ghi vào phụ lục này TRƯỚC khi chạy test.
- Đóng băng script đánh giá: `eval_v3.py được đóng băng trước khi chạy seed 5000-5023; mọi thay đổi sau đó phải ghi là erratum.`
- Mỗi con số trong báo cáo có file results/*.out tương ứng (lệnh + output nguyên văn).
- Phụ lục hash (ghi 2026-11-18 08:03 +07, cập nhật 13:56 +07, xem results/v3_hashes.out):
  - `models/slice_clf_v1.joblib`: `890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0`
  - `run/tools/run_batch.sh`: `c9360e8a2936417073a9829211b97d445372d03cb57058089ea6f06356717314`
  - `run/tools/run_batch_v3.sh`: `e9d0dfe18975f305882665517d6bf9e9f8c6ead380bb0376085d7b1ae6ec880b`
  - `run/tools/perm_specs_B.py`: `b2633895c8f980b63ebef6765e7c8f25457f409c09d102e2161e71be06630614`
  - `run/tools/perm_specs_v3.py`: `46a63b6afd0e024572c20011efa86c9470dbb5760cf54debf788c16d29adfd41`
  - `run/tools/capture_multi_B.sh`: `4b4f9d79e069112f81c010bf113f2a208e7c2819be0c1971775085fd692490d0`
  - `run/tools/capture_multi_v3.sh`: `2a392583e7c0cb36b7191d6cd53b22f6edc65ee58ad38d2023932b561e02072e`
  - `run/tools/build_dataset.py`: `11db43adcbb2a300b8350751822ef4d1b4d351e8a69665ca78d73baed01596e7`
  - `run/tools/classify_db.py`: `32ff9330d57fdc7ad6be04f06a52fb805601c424961b14c278dad4a7ac745a74`
  - `run/tools/train_v2.py`: `914346680d5ba4d70cf9c434e4b521a6baece2a43d383c8c925047e9a923049b` (bổ sung 2026-11-18 13:45)
  - `models/slice_clf_v2.joblib`: `4d25b7521cd2719f0cd3ff511741e469e22bce4805a160ce4b01268c147ffb45` (train 2026-11-18 13:45, TRƯỚC khi chạy seed test nào)
  - `run/tools/eval_v3.py`: `d271d4baf7bc896a61384212ac23cea4504e7231929e3e23adaf080ae39c30f6` (đóng băng 2026-11-18 13:56, TRƯỚC khi chạy seed test nào; bản lưu tại `results/eval_v3_frozen_d271d4ba.py.bak`)
  - `run/tools/eval_v3.py (sau erratum)`: `531fd93a0236bb1b3daf9817ddfb271333ba851f1fc4ab3c65a5f3ac57911c6f` (sửa 2 dòng hiển thị ma trận nhầm lẫn)
  - pickle của riêng model v2 (không gồm meta): `d3fb80455da50110a2e805cdf9ce7d85bcde330b9b6a1c297dec7a9d4ff8468d` — chạy lại lần 2 trùng; sha file khác chỉ do meta["created"].
  - sha256 danh sách 54 run_dir train: `f58ec70383a6fde03385a51223c8fdae621d3445778378a16a2eacc5cccf7e99` (results/v3_train_runs.out)

## 8. Sai lệch đã biết
- ERRATUM 2026-11-11 (PREREG_online_v2): governor/Chrome không ghi ở 18 run cũ (1000-1017), không kiểm chứng được; v3 khắc phục bằng mục 6.
- Bootstrap theo run ở v2 cũ là phân tích bổ sung; ở v3 được đăng ký trước.
- PREREG_online_v2 ghi hoán vị theo seed%6; v3 dùng i%6 / j%6 với i, j là chỉ số trong batch (khác công thức _B cũ (seed//6)%6). Seed 700-714 có trong batch_log dù PREREG_online_v2 chỉ liệt kê 700-702 (vẫn coi là đã dùng).
- v2 là post-hoc remediation (mục 0). Train mới tập trung vào profile đã thấy lỗi, nên accuracy v2 trên 4 cell chuẩn của test không phải bằng chứng tổng quát hóa; chỉ 4 cell giữ lại (120/250 B) là nội suy ngoài train.
- Mỗi cell test chỉ 3 run: mọi kết luận theo cell chỉ mang tính mô tả.
- (a) Sửa lệnh test (mục 3): bỏ PLANSET=v2, dùng `PERM=1 ./run_batch_v3.sh 24 5000 60`, planset.txt = PLANSET=v1. Chỉnh sau smoke test seed 9000 (batch_20261118_080718, planset PLANSET=v2) và trước khi chạy seed 4000-5023.
- (b) Train v2 gồm hai nguồn sinh khác nhau: 30 run cũ (seed 500-529, PLANSET=v2: tốc độ/hướng/payload ngẫu nhiên cho cả 3 lớp) và 24 run mới (eMBB luôn dl, mMTC luôn ul, URLLC 300 kbps theo cell). Test mới theo kiểu thứ hai nên hẹp hơn phân phối train.
- (c) Train chạy 2 đợt: batch_20261118_081754 dừng ở seed 4002 vì MemAvailable 4125264 kB < 4194304 kB tại điều kiện START (đợt 1: seed 4000-4001); batch_20261118_082654 dừng ngay vì chrome=16 (không có run); đợt 2 batch_20261118_082718: seed 4002-4023. Run 4001 kết thúc với MemAvailable 4146908 kB (dưới ngưỡng) ở END nhưng hợp lệ vì quy tắc chỉ kiểm lúc bắt đầu (mục 6).
- (d) Không loại run nào trong 4000-4023 (24/24 OK, label_agree true=204 false=0).
- (e) Batch test seed 5000-5023 chạy một đợt (batch_20261118_135913, PLANSET=v1, PERM=1), 24/24 run OK, không loại run nào, results/v3_excluded.txt ghi "không có".
- (f) Run 5017 có true=201 (< 204 như các run khác, vẫn ≥ 150, hợp lệ theo quy tắc).
- (g) Điều kiện START và END của cả 24 run test: điều kiện START đạt 24/24 run OK (đọc từ conditions.txt từng run: toàn bộ governor=tat_ca_performance, chrome=0, MemAvailable từ 5903776 kB đến 8326188 kB đều ≥ 4194304 kB); điều kiện END cũng đạt 24/24 run OK (không có run nào có END khác OK).
- (h) Đơn vị "chua_du" duy nhất trong 72 đơn vị test là seed 5019, UE mMTC 88 B ul (chỉ có 2 cửa sổ qua cổng 5 kbit/s, dưới ngưỡng 3 cửa sổ), được tính là SAI theo đúng quy tắc đã đăng ký cho cả model v1 và v2.
- (i) Kết quả chính trên tập test mới (mô tả, không suy diễn; chi tiết tại results/v3_eval_test.out):
  + Model v1 (kết quả chính): đúng 59/72 đơn vị (81.94% [75.00%, 88.89%]). Recall: eMBB 24/24 (100%), URLLC 12/24 (50.0%), mMTC 23/24 (95.8%).
  + Model v2 (post-hoc remediation): đúng 65/72 đơn vị (90.28% [83.33%, 95.83%]). Chênh lệch +6 đơn vị (+8.33% [+2.78%, +13.89%]). Recall: eMBB 24/24 (100%), URLLC 18/24 (75.0%), mMTC 23/24 (95.8%).
  + Bảng so sánh ghép cặp 2x2: v1 Đúng/v2 Đúng = 59, v1 Đúng/v2 Sai = 0, v1 Sai/v2 Đúng = 6, v1 Sai/v2 Sai = 7.
  + Toàn bộ 6 đơn vị đổi chiều (v1 sai -> v2 đúng) đều ở cell 100 B (3 bidir, 3 dl) mà v2 đã được bổ sung dữ liệu train.
  + Cell nội suy 120 B (chưa có trong train): sai 0/6 ở cả hai model v1 và v2 (đều nhầm sang mMTC).
  + Cell nội suy 250 B: đúng 6/6 ở cả hai model (3/3 bidir, 3/3 dl).
  + Cell chuẩn 300 B: đúng 6/6 ở cả hai model (3/3 bidir, 3/3 dl).
- ERRATUM 2026-11-18 (sửa hiển thị eval_v3.py): Lần chạy đầu eval_v3.py (sha d271d4baf7bc896a61384212ac23cea4504e7231929e3e23adaf080ae39c30f6, lưu tại results/eval_v3_frozen_d271d4ba.py.bak) in đúng toàn bộ mục 1-6 rồi gặp lỗi cú pháp ở mục 7 (ma trận nhầm lẫn) vì ép int chuỗi "chua_du". Chỉ sửa đúng 2 dòng hiển thị crosstab (dòng 309, 312: fillna("chua_du").astype(str)), diff đúng 2 dòng, không sửa bất kỳ hàm đánh giá hay logic dự đoán nào. Chạy lại đúng 1 lần (sha 531fd93a0236bb1b3daf9817ddfb271333ba851f1fc4ab3c65a5f3ac57911c6f), kết quả mục 1-6 trùng khớp hoàn toàn (results/v3_eval_test.out).
- ERRATUM 2026-11-18 (bộ lọc train): mục 4 ban đầu ghi "bộ lọc dòng như tie_count.py (label_agree != False)", SAI so với cách v1 được train (train_save.py: phase==traffic & label_agree!=False & b_dt_ok==True). Sửa trước khi train v2 và trước khi chạy seed test nào. Số hàng trên 54 run train: bộ lọc train_save.py 8646 (cũ 4749, mới 3897); bộ lọc tie_count.py 11826 (cũ 6570, mới 5256). v2 train bằng bộ lọc train_save.py (results/v3_train_v2.out).
