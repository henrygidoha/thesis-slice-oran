2026-10-28 00:03:48 +0700 | BUOC 0 | Khao sat chi-doc xong; flexric dev@2063526, OAI develop@cfee4c2; chua cai/build gi
2026-10-28 00:09:24 +0700 | BUOC 1 | Anh xa phu thuoc Fedora (bat buoc da du) + liet ke ban cu (khong xoa); dnf online bi treo -> dung dnf -C
2026-10-28 00:15:11 +0700 | BUOC 2 | Sao luu ban cu vao ~/archive_old (2.2G), diff -rq khop; khong xoa/move/sudo
2026-10-28 00:18:43 +0700 | BUOC 3b | Sao luu phan con lai oai-flexric-deployment + patch OAI oaifd; cmp/diff khop; CHUA XOA, cho XAC NHAN XOA
2026-10-28 00:23:23 +0700 | BUOC 3 | Nguoi dung XAC NHAN XOA -> Da rm -rf 4 muc cu; ca 4 muc da xoa sach; dung luong trong tang len 39G
2026-10-28 00:26:48 +0700 | BUOC 4 | Kiem tra mang/dnf (Tailscale prompt gpg gay treo dnf ko -y); Phan tich goi libcurl (BladeRF) va uuid (LTTng) ko bat buoc cho RFsim; Tai nguyen gcc 15.3.1, RAM avail 7.3Gi
2026-10-28 00:32:46 +0700 | BUOC 5 | Switch sang nhanh pin-18c3325 (khop submodule OAI); Cua hinh cmake FlexRIC thanh cong mac dinh: E2AP_V2, KPM_V2_03, MULTILANG=OFF, gcc 15.3.1
2026-10-28 00:45:31 +0700 | BUOC 6 | Build FlexRIC thanh cong 100% (time real 1m17s, gcc 15.3.1 ko loi); 9 SM .so da sinh ra; sm_dir co the cau hinh bang -p (RIC) hoac --e2_agent.sm_dir (OAI)
2026-10-28 00:51:21 +0700 | BUOC 7 | Kiem tra FlexRIC da cai (lib64 + symlink, cmp khop 100%) + khao sat OAI E2_AGENT (bat buoc co submodule nguon flexric); chi doc; ghi: docs/STATE.md, docs/STATE_LOG.md
2026-10-28 00:55:44 +0700 | BUOC 8 | init submodule E2 (18c3325) + cmake OAI E2_AGENT=ON chua build; ghi: openair2/E2AP/flexric (submodule), openairinterface5g/build/*, docs/STATE.md, docs/STATE_LOG.md
2026-10-28 01:02:03 +0700 | BUOC 9 | build OAI ninja -j6 targets: nr-softmodem nr-cuup nr-uesoftmodem params_libconfig rfsimulator coding dfts params_yaml vrtsim rf_emulator ldpc; ket qua: OK (real 3m44s, gcc 15.3.1); ghi: openairinterface5g/build/*, docs/STATE.md, docs/STATE_LOG.md
2026-10-28 01:11:00 +0700 | BUOC 10 | khao sat CN5G + multi-slice S-NSSAI + nhan slice qua E2; chi doc; ghi: docs/STATE.md, docs/STATE_LOG.md
2026-10-28 01:30:00 +0700 | BUOC 11 | kiem chung nhan slice + chuan bi cn5g 3 slice (pha A doc, pha B chi ghi thu muc cn5g moi); ghi: ~/thesis_final_one/cn5g, docs/STATE.md, docs/STATE_LOG.md
2026-10-28 01:38:00 +0700 | BUOC 12 | sua cn5g: bo sd trong snssais YAML, xu ly bang AccessAndMobility; kiem tra tinh compose/images; ghi: ~/thesis_final_one/cn5g, docs/STATE.md, docs/STATE_LOG.md
2026-10-28 01:49:00 +0700 | BUOC 13 | xac minh CN5G 3 slice (doc) + tao run/ gnb.conf, ue_base.conf, scripts; chua chay; ghi: ~/thesis_final_one/run, docs/STATE.md, docs/STATE_LOG.md
2026-10-28 09:58:00 +0700 | BUOC 15 | doc cau dinh danh UE trong E2 SM (RNTI/CU UE ID/TEID), kiem counter DB smoke, doc source xApp; chi doc; ghi: docs/STATE.md, docs/STATE_LOG.md

---
## [2026-10-28T03:33:44Z] BƯỚC 17 — 2 xApp biến thể + script ghép dataset

### Tiền kiểm
```
RAM available: 5.0Gi (> 4Gi OK)
Disk /home: 37G avail (> 10G OK)
flexric branch: pin-18c3325 (trước khi tạo thesis-xapp)
git status: (rỗng OK)
```

### A. Nhánh thesis-xapp
```
git -C ~/thesis_final_one/flexric checkout -b thesis-xapp
Switched to a new branch 'thesis-xapp'
```

### B. Tạo xapp_kpm_sst.c
- Dựa trên xapp_kpm_moni.c (605 dòng)
- Đọc env KPM_SST (default 1) và KPM_PERIOD_MS (default 1000)
- Chỉ subscribe KPM Style 4 (S-NSSAI filter) với SST = g_sst

### C. Tạo xapp_gmrp_rate.c
- Dựa trên xapp_gtp_mac_rlc_pdcp_moni.c (197 dòng)
- Đọc env SM_INTERVAL (default "10_ms"), validate trong {"1_ms","2_ms","5_ms","10_ms"}
- Truyền g_interval cho tất cả 4 SM (MAC/RLC/PDCP/GTP)

### D. Cập nhật CMakeLists.txt
- Thêm target xapp_kpm_sst (link: defer.c, murmur_hash_32.c, assoc_ht_open_address.c, e42_xapp, -pthread, -lsctp, -ldl)
- Thêm target xapp_gmrp_rate (link: defer.c, e42_xapp, -pthread, -lsctp, -ldl)
- Compile definition KPM_MEAS_LIST cho xapp_kpm_sst

### E. Git commit
```
[thesis-xapp 5c3aa732] thesis-xapp: add xapp_kpm_sst + xapp_gmrp_rate variants (BƯỚC 17)
 3 files changed, 660 insertions(+)
 create mode 100644 examples/xApp/c/monitor/xapp_gmrp_rate.c
 create mode 100644 examples/xApp/c/monitor/xapp_kpm_sst.c
```

### F. build_dataset.py
```
python3 -m py_compile ~/thesis_final_one/run/tools/build_dataset.py
syntax OK
```
- Đọc: mac_ue.db, rlc_bearer.db, pdcp_bearer.db, gtp_ngut.db (read-only sqlite3 URI)
- Đọc: gnb.log (regex parse UE Context Create/Release → rnti/amf_ue_ngap_id)
- Đọc: manifest.json (IMSI → sst/label mapping)
- Ghi: dataset.csv + run_report.txt
- Chỉ stdlib (sqlite3, csv, json, argparse, re, collections); pandas optional

### Kết luận bước 17
- PASS: 3 file tạo mới, 1 file cập nhật, git commit thành công, py_compile OK
- Chưa build, chưa chạy RAN/CN5G/RIC

2026-10-28 10:46:00 +0700 | BUOC 17b | Build thanh cong xapp_kpm_sst va xapp_gmrp_rate; ldd OK; cmp 9 SM .so KHOP 100%; build_dataset.py --help OK; khong chay RAN/CN5G/RIC; ghi docs/STATE.md, docs/STATE_LOG.md
2026-10-28 14:58:00 +0700 | BUOC 18 | Viet lai build_dataset.py theo du lieu that; chay 3 run tao dataset_v0.csv (214 dong, 48 cot), run_report_v0.txt; ghep MAC+RLC+PDCP 100%, label_agree 100%, reset=0; ghi docs/STATE.md, docs/STATE_LOG.md
2026-10-28 15:13:00 +0700 | BUOC 19 | Viet start_ue_ns.sh, stop_ue_all.sh, capture_multi.sh; cap nhat build_dataset.py da UE + 3 cot meta_; kiem hoi quy diff rong; bash -n, py_compile OK; khong chay RAN/UE; ghi docs/STATE.md, docs/STATE_LOG.md
2026-10-30 14:15:00 +0700 | BUOC 20 | Them 13 dac trung burstiness b_* 10ms vao build_dataset.py; chay 30 run batch_20261029_223406 tao dataset_v2.csv (6570 hang, dt_false 2.33%); kiem hoi quy diff rong; docs/STATE.md, docs/STATE_LOG.md
- 2026-10-31: chot so offline (train 30 run hard -> test 18 run perm): results/final_eval.out, results/final_eval_perm18only.out. 6 hinh chuong 4 trong figures/, du lieu hinh trong results/hinh_4_*_du_lieu.csv
- 2026-10-31: luu mo hinh models/slice_clf_v1.joblib (results/train_save.out, results/model_card.txt); replay cong "co traffic" khong lam tut acc: results/replay_gate.out
- 2026-10-31: chua lam: xApp online that, bo phieu k cua so dau, kiem map_rnti du phong (results/map_check.out), don_vi_sai.csv
- 2026-10-31: DINH CHINH dong "chua lam" o tren: map_rnti da kiem tren batch_20261031_135310 (bang MAC_UE): 388689 mau, 0 mau dung du phong (results/map_check.out). Con lai chua lam: xApp online that, bo phieu k cua so dau, don_vi_sai.csv
- 2026-10-31: replay_k: acc_don_vi 0.833 (k=1), 0.889 (k>=3) o cong 5 kbit/s; 6 don vi sai khong doi theo k (results/replay_k.out); dang kiem don_vi_sai (results/don_vi_sai.out)
- 2026-10-31: don_vi_sai + bad_vs_train: 6 don vi sai 100% cua so; 3 chong URLLC/mMTC, 2 URLLC goi nho o mep/ngoai vung train (goi 68,74 < min train 75), 1 eMBB UL chua giai thich (results/don_vi_sai.out, results/bad_vs_train.out)
- 2026-10-31: train_coverage: loi test nam o 3 o (URLLC bidir 3/8, mMTC khong-UL 2/4, eMBB UL 1/6), 36/36 don vi con lai dung; train phu thua cac goc nay (results/train_coverage.out). Bat dau online buoc A1 (manifest gia, replay_nomani.py)
- 2026-10-31: A1 replay_nomani.py (manifest gia tu plan.tsv + ue_ready.txt): run 135457 khop 162/162, 0 cot lech; dang chay lai 18 run (results/replay_nomani_all.out). Chua lam: A2 cat cut (kiem look-ahead, nhat la t_end cua gnb.log)
- 2026-10-31: A2 replay_cut.py: Antigravity bao 9/9 OK (3 run x K=10,30,50) -> chua luu results; dang chay lai 18 run x K=1,3,5,10,30,50 (results/replay_cut_all.out). Chua kiem: do tre ghi xApp, nhan KPM online, K<10
- 2026-10-31: A2 xong: 108/108 OK, 0 STOP, 18 run x K=1,3,5,10,30,50 (results/replay_cut_all.out). Dac trung online = offline khi cat cut. Tiep: A3a do tre ghi DB that bang live_probe.py (run phu seed 950, KHONG dua vao train/test), results/live_probe.out
- 2026-10-31: A3a do tre ghi DB that (run phu seed 950, run 20261031_163926, KHONG dua vao train/test): lag p50=0.01s p95=0.02s max=0.51s, 3 bang lech <=0.011s, b_dt_ok 159/162 (results/live_probe_active.out). results/live_probe.out SAI (do ca duoi sau khi run xong), khong dung. Le an toan online: 1.0s. Tiep: A3b (vong lap du doan chay truc tiep)
- 2026-10-31: do thoi gian build 1 run = 2.15s (replay_nomani.py, gom ca nap sklearn). Chay online can nice -n 19, kiem lai b_dt_ok sau run thu. Dang lam A3b-1 live_once.py (Antigravity medium)
- 2026-10-31: A3b-1 live_once.py: smoke test run 135457: 3/3 dung, du_phong=0, build 0.60s (results/live_once_135457.out). Day la smoke test, KHONG phai danh gia. Tiep: A3b-2 live_loop.py chay that tren run phu seed 951 (khong dua vao train/test)
- 2026-10-31: A3b-2 live_loop.py (Antigravity) da doc: OK; va live_once.py model.n_jobs=1 de khong tranh CPU voi gNB. Chay that run phu seed 951 (khong dua vao train/test): results/live_loop.out
- 2026-10-31: A3b-2 chay that (run phu seed 951, run 165644, KHONG dua vao train/test): 3/3 dung tu lan lap 9 nhung CHI la minh chung chay duoc (thu tu UE = thu tu train). dt_ok 132/162 thap bat thuong; chay doi chung seed 952 khong vong lap de so (results/live_loop.out, results/live_dt_ok.out)
- 2026-10-31: A3b-2 chay that (run phu seed 951, run 165644, KHONG dua vao train/test): 3/3 dung tu lan lap 9 nhung CHI la minh chung chay duoc (thu tu UE = thu tu train). dt_ok 132/162 thap bat thuong; chay doi chung seed 952 khong vong lap de so (results/live_loop.out, results/live_dt_ok.out)
- 2026-10-31: dt_ok: run 951 (co vong lap) 132/162, run 952 (khong vong lap) 153/165; 18 run cu mat toi da 6 => may dang nhieu hon luc thu, chua ket luan vong lap anh huong (results/live_dt_ok.out). 2 run phu 951/952 KHONG dua vao train/test
- 2026-10-31: nghi may nhieu (chrome/edge/antigravity mo, load ~3) lam tut dt_ok o run 951/952; dong het roi chay doi chung seed 953 khong vong lap (results/live_dt_ok_clean.out). Run phu KHONG dua vao train/test
- 2026-10-31: xApp Python: SDK chua build (XAPP_MULTILANGUAGE=OFF). Ke hoach: build rieng flexric/build_py, KHONG make install, KHONG dung build/ hien co. Dang P1 kiem swig/python3-devel (Python 3.14 co the chua duoc SWIG ho tro)
- 2026-10-31: P1 xong: swig 4.3.1, python3-devel 3.14.7, cmake 3.31, gcc 15.3 deu co. Dang P2: cmake cau hinh flexric/build_py voi XAPP_MULTILANGUAGE=ON (chua make, khong install, khong dung build/)
- 2026-10-31: P2 xong: cmake build_py OK (E2AP_V2, KPM_V2_03, ASN, khop build/); Python cmake thay 3.14.5 (~/.local) vs lib 3.14.7 (he thong) can kiem luc import. Dang P3: make target SDK Python trong build_py (KHONG install, khong dung build/)
- 2026-10-31: P3 xong: build_py/examples/xApp/python3/{_xapp_sdk.so,xapp_sdk.py} (make xapp_sdk 1m20s, KHONG install). Canh bao execstack o libe42_xapp_shared.so. Dang P4: kiem import, ldd, sklearn khop model_card
- 2026-10-31: P3 xong: build_py/examples/xApp/python3/{_xapp_sdk.so,xapp_sdk.py} (make xapp_sdk 1m20s, KHONG install). Canh bao execstack o libe42_xapp_shared.so. Dang P4: kiem import, ldd, sklearn khop model_card
- 2026-10-31: P4: import xapp_sdk loi execstack (glibc moi tu choi dlopen); sklearn 1.9.0 khop model_card. Thu GLIBC_TUNABLES=glibc.rtld.execstack=2; neu khong duoc thi rebuild build_py voi -ftrampoline-impl=heap
- 2026-10-31: P4: GLIBC_TUNABLES=glibc.rtld.execstack=2 qua execstack; con loi undefined symbol asn_DEF_NR_UL_DCCH_Message trong libe42_xapp_shared.so (build_py). Dang tim thu vien dinh nghia
- 2026-10-31: P4: symbol asn_DEF_NR_UL_DCCH_Message nam trong libasn1_nr_rrc.a (build_py/.../RRC_MESSAGES), libe42_xapp_shared.so khong link; thu goi thanh /tmp/libasn1_nr_rrc.so + LD_PRELOAD
- 2026-10-31: P4 xong: import xapp_sdk OK voi LD_PRELOAD=libasn1_nr_rrc.so + GLIBC_TUNABLES=glibc.rtld.execstack=2; thu vien chep ra flexric/build_py/libasn1_nr_rrc.so. Ban giao: docs/HANDOFF_ONLINE.md. Tiep: P5 chay vi du Python tren he thong that
- 2026-10-31 21:06:00 +0700 | audit xSlice_Paper repo for closed-loop relevance | Da kiem tra toan dien repo xslice-oran (commit 87db3bd) va xSlice_ORAN/gNB (commit 9adc559, goc OAI 850f26f); xac thuc co co che dieu khien PRB thuc qua E2SM-RC Style 2 nhung dung IPC file (slice_ctrl.bin, KPM_UE.txt, SQLite), bypass NSSAI 'if(true)', hardcode 10 UE (i % 3), lech OAI ~2.5 nam (2024 vs 2026.w43); tap tin sua doi: ONLY docs/STATE_LOG.md; Verdict: GO WITH CONDITIONS (chi tham khao E2SM-RC / MAC preprocessor, khong port nguyen repo).
- 2026-10-31 21:18:00 +0700 | audit online-inference and slice-control path of the project | Khao sat toan dien online inference va control path; phat hien: suy luan online hien tai chay ngoai xApp (live_once.py goi build_dataset.py doc gmrp.db sau 2s), feature parity khop 33 cot cua model_card nhung phu thuoc gnb.log; gNB hoan toan CHUA CO co che phan bo PRB theo slice (ran_func_rc.c chi co style 1/3, ran_func_slice.c chi print/mock, gNB_scheduler_dlsch.c chi lay nssai candidate); tap tin doc: docs/HANDOFF_ONLINE.md, run/tools/{live_once.py, live_loop.py, train_save.py, build_dataset.py, capture_multi.sh, run_batch.sh}, flexric/{xapp_gmrp_rate.c, xapp_kpm_sst.c}, OAI/{gNB_scheduler_dlsch.c, ran_func_rc.c, ran_func_slice.c}; tap tin sua doi: ONLY docs/STATE_LOG.md; Bang ban giao tom tat: Telemetry: Done (GMRP+KPM) | Feature ext online: Partial (chay qua build_dataset.py, chua nhung xApp) | Model loading: Done (slice_clf_v1.joblib) | Inference loop: Partial (live_loop.py ngoai xApp, tre tang dan) | Control E2SM-RC: Missing | MAC PRB quota: Missing | Experiment harness: Partial (chi do offline/gia lap, chua co closed loop).
- 2026-10-31 21:50:00 +0700 | design audit: minimal PRB-quota control path | Khao sat thiet ke duong dieu khien PRB toi thieu; phat hien: FlexRIC co san 100% SLICE SM (ID 145) ca C lan Python SWIG xapp_slice_moni_ctrl; OAI co san candidates[n].nssai tu RRC drb->nr.nssai, co the ap PRB cap/weight ngay tai nr_dl_proportional_fair trong ~15 dong; so sanh Option A (SLICE SM) vs Option B (E2SM-RC Style 2): Option A it rui ro va nhanh hon gap nhieu lan vi khong vuong ASN.1 RC; tap tin doc: flexric/{xapp_slice_moni_ctrl.c, xapp_slice_moni_ctrl.py, slice_data_ie.h, swig_wrapper.cpp}, OAI/{ran_func_slice.c, ran_func_mac.c, nr_mac_gNB.h, mac_rrc_dl_handler.c, gNB_scheduler_dlsch.c, gNB_scheduler_dlsch_default_policies.c}; tap tin sua doi: ONLY docs/STATE_LOG.md; Khuyen nghi: Chon Option A (SLICE SM qua ran_func_slice.c -> nr_dl_proportional_fair).
- 2026-10-31: P5 xong: xApp Python (build_py, LD_PRELOAD+GLIBC_TUNABLES) nhan du MAC/RLC/PDCP/GTP, dt_tstamp median 10000us, DB /tmp/xapp_db_* cung cot voi gmrp.db mau, thoat sach (results/py_probe3.out, py_db_check.out). Moi 1 UE, 1 lan chay. Tiep: P6 so khop voi xApp C
- 2026-10-31: P6a dang lam: doc run_batch.sh/capture_multi.sh/py_probe.py de biet cach chay xApp Python song song voi 4 xApp C (chua sua gi). P6b: xApp Python song song + copy DB vao run dir; P6c: dung dataset tu DB Python va so voi DB xApp C (run phu seed 960, khong dua vao train/test)
- 2026-10-31: P6a xong: run_batch khong giet python3; DB xApp Python do SDK ghi /tmp/xapp_db_<ts>; xApp Python va C subscribe rieng nen tstamp lech luoi, khong doi khop tuyet doi. P6b: chay py_probe.py song song voi run_batch.sh 1 960 (run phu, KHONG dua vao train/test), DB Python copy vao RUN/py_db/ (results/py_parallel_960.out)

## 2026-10-31 22:18 - verify + patch minimal per-slice PRB cap, branch closedloop-slice-v1, build only
- **Task**: verify + patch minimal per-slice PRB cap, branch closedloop-slice-v1, build only
- **Branch**: `closedloop-slice-v1` in `openairinterface5g`
- **Files Read**:
  - `openairinterface5g/openair2/E2AP/RAN_FUNCTION/init_ran_func.c`
  - `openairinterface5g/openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c`
  - `openairinterface5g/openair2/E2AP/flexric/src/sm/slice_sm/ie/slice_data_ie.h`
  - `openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c`
  - `openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_mac_gNB.h`
  - `openairinterface5g/openair2/LAYER2/NR_MAC_gNB/mac_proto.h`
  - `openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_ulsch.c`
  - `run/data/runs/20261028_114649_sst2_urllc/gmrp.txt`
- **Files Modified**:
  - `openairinterface5g/openair2/LAYER2/NR_MAC_gNB/nr_slice_prb_ctrl.h` (new file)
  - `openairinterface5g/openair2/LAYER2/NR_MAC_gNB/gNB_scheduler_dlsch_default_policies.c`
  - `openairinterface5g/openair2/E2AP/RAN_FUNCTION/CUSTOMIZED/ran_func_slice.c`
  - `docs/STATE_LOG.md` (append only)
- **What Was Done**:
  - Completed Phase 1 read-only verification (V1: SM 145 registered in OAI E2 Agent and FlexRIC; V2: nr_dl_proportional_fair variable analysis, retransmission behavior, continue behavior; V3: thread locking and lock-free atomic snapshot double-buffering; V4: uplink scheduler candidate inspection).
  - Created git branch `closedloop-slice-v1` in OAI repository.
  - Implemented lock-free double-buffered slice PRB control snapshot (`nr_slice_prb_ctrl.h`).
  - Implemented `write_ctrl_slice_sm` handling in `ran_func_slice.c` for `SLICE_CTRL_SM_V0_ADD` and `SLICE_CTRL_SM_V0_UE_SLICE_ASSOC`.
  - Implemented per-slice hard PRB cap enforcement in `nr_dl_proportional_fair`, fallback to `cand->nssai.sst`, retx bypass, unused PRBs left unused, and 1 Hz `[SLICE_ENFORCE]` log.
  - Verified default disabled behavior is byte-for-byte identical to original.
  - Built `nr-softmodem` target via `ninja -C build nr-softmodem`.
- **Build Status**: Succeeded with 0 errors and 0 compiler warnings in touched files.
- **Untested Scope**: Runtime execution with gNB, rfsim, RIC, xApp, and UEs (strictly deferred as per instructions).
- 2026-10-31: P6b xong (run phu 960, run 221150, KHONG dua vao train/test): DB Python day du (MAC 23079 hang/76.9s vs C 21144/70.5s), dt_ok 156/165; callback Python chi ~400 ban tin (~4s) nen khong tinh dac trung trong callback, phai doc DB cua SDK; xApp Python crash luc tat (sync_ui.c:65 Timeout, core dumped) nguyen nhan chua ro (results/py_vs_c_rows.out, py_parallel_960.out). P6c: tieu chi truoc khi chay: dong y theo cua so >=0.95 va vote 3/3 UE (results/py_vs_c_dataset.out)
- 2026-10-31: P7a: classify_db.py (chi gnb.log + DB, khong plan/manifest/KPM) tren DB python run 960: UE1,2,3 -> 1,2,3, MAC 23079 mau, du phong 0. Tiep: classify_db_batch.py tren 18 run hoan vi, tieu chi truoc: dung 48/54=0.889 (results/classify_db_perm18.out)
- 2026-10-31: P7a xong: classify_db_batch.py tren 18 run hoan vi DB xApp C (gnb.log + DB, khong plan/manifest/KPM): 48/54=0.889, 6 don vi sai dung la 6 don vi da biet (results/classify_db_perm18.out). Day la PHAT LAI tren DB xApp C, chua phai xApp Python chay truc tiep (DB Python that chi co run 960). Tiep: live tren DB Python (>=18 run hoan vi moi), xu ly crash luc tat, hoi thay ve closed-loop
- 2026-10-31: user chon lam ca 2 huong; thu tu: L1 live_py_loop.py (xApp Python chay song song + vong lap doc DB Python, run phu seed 961, KHONG dua vao train/test), roi X1 (mot xApp Python duy nhat). Tieu chi truoc L1: dong y live-offline 3/3 UE, vong loi<=2, dt_ok 156-165. Luu y: classify_db.py copy -wal/-shm truoc backup, KHONG dung cho DB dang ghi
- 2026-11-01: L1 live_py_loop.py chay that tren run phu 961 (run 115940, thu tu UE = train, KHONG dua vao train/test): dong y live-offline 3/3, 0 vong loi, 13/37 vong co du_phong, build_s 0.39->3.7s; chua kiem du_phong chi o vong dau va dt_ok (results/live_py_961.out, live_py_961_check.out)
- 2026-11-01: L1 KHONG DAT tieu chi truoc (run phu 961, run 115940): dt_ok 33/165 (can 156-165), du_phong o 13/36 vong rai den vong 26, xApp Python crash luc tat (assoc_rb_tree_extract, core dumped). Chua ket luan nguyen nhan (so sanh: 960 khong vong lap 156/165, 961 co vong lap 33/165, 951 vong lap tren DB C 132/162; 961 con khac vi warp-cli disconnect). KHONG chay 6 run hoan vi voi vong lap nay
- 2026-10-31: user chon lam ca 2 huong; thu tu: L1 live_py_loop.py (xApp Python chay song song + vong lap doc DB Python, run phu seed 961, KHONG dua vao train/test), roi X1 (mot xApp Python duy nhat). Tieu chi truoc L1: dong y live-offline 3/3 UE, vong loi<=2, dt_ok 156-165. Luu y: classify_db.py copy -wal/-shm truoc backup, KHONG dung cho DB dang ghi
- 2026-11-01: L1 961: dt_ok sai ngay tu giay 0 cua traffic (12 giay dau hong het khi build_s moi 0.4-1.2s), khong tang theo tai vong lap => chua dung de do loi cho vong lap. Do moc may: run tran seed 962 (khong xApp Python, khong vong lap, results/baseline_962.out). Run phu 962 KHONG dua vao train/test
- 2026-11-01: baseline 962 (run tran) dt_ok 108/165 => may co van de, KHONG phai xApp Python/vong lap. Nghi: governor powersave + chrome nen. Doi sang performance, pkill chrome, chay lai run tran seed 963 (results/baseline_963.out). Run phu KHONG dua vao train/test
- 2026-11-01: L1 seed 966 (performance, khong chrome): live-offline 3/3 dong y, 0 vong loi, du_phong 0, build_s max 1.59, dt_ok 153/162 (<156) => CHUA DAT tieu chi truoc (thieu 1 giay). Tran 963 162/162, 965 162/165; 964 co loop 150/165 nhung governor powersave nen khong sach. UE2 (v1, 891K/73B/bidir) bi doan mMTC o ca live va offline: p2=0.41 p3=0.50. Gioi han: loi tap trung vung bien. Chua huan luyen lai; batch v1 thieu b_dt_ok. Run phu KHONG dua vao train/test
- 2026-11-02: closed-loop (a) toi thieu: nhan eMBB -> closed_loop_cap.sh -> ADD cap slice1=15% -> thong luong DL 50.7 -> 30.2 Mbps (UE1, 1 lan, nhan truyen tay); khoi phuc 100% ping OK. Quet cap: >=7 PRB khong chan tai 10Mbps, 5 PRB 9.41, 4 PRB UE mat ket noi (patch khong co san). Chua nhung nhan tu bo phan loai, chua (b). Binary gNB khac luc thu train (enabled=0 mac dinh, chua kiem chung tuong duong)
- 2026-11-02: closed_loop_auto.sh (thu DB 20s -> classify_db.py -> nhan -> cap): UE1 nhan=1, khop RNTI 2736/2736, DL 50.7 -> 29.3 Mbps, khoi phuc OK (results/closedloop_auto_*.out). Phan loai theo dot, 1 UE, quy tac cap tu dat, chua (b)
- 2026-11-02: closed_loop_auto.sh lap 3 lan: baseline 50.7 -> sau cap15% 29.3/30.1/30.0 Mbps, nhan=1, khop RNTI 100%, khoi phuc OK. LUU Y: slice cua UE lay tu SST core (chua gui ASSOC), nen nhan chi quyet dinh co gui cap, khong quyet dinh UE nao bi cap
- 2026-11-02: closed_loop_assoc.sh (UE SST3 + tai eMBB): A baseline 50.6, B cap15% chua ASSOC 50.7 (khong bi cap, used=[0,0,N]), D phan loai->ASSOC slice1->cap 29.1 (used=[N,0,0]); UE song. Nhan quyet dinh UE nao bi cap. Gioi han: phan loai theo dot, 1 UE, tai tu sinh, quy tac cap tu dat, chua (b)
- 2026-11-02: closed_loop_3ue.sh (3 UE, SST hoan doi vs tai): phan loai 3/3 dung (1,2,3), khop RNTI 7713/7713; A baseline ue1 51.5 Mbps; B cap15% chua ASSOC khong doi (51.7); D ASSOC+cap: ue1 15.0 Mbps, ue2/ue3 khong doi, ca 3 UE song (results/closedloop_3ue_*.out). 1 lan chay; can restart gNB+UE giua cac lan vi ASSOC khong bi xoa. Chua chung minh (b)
- 2026-11-03: cl3_repeat.sh 3 lan (3 UE, SST hoan doi): phan loai 3/3 dung ca 3 lan; ue1 51.0/51.5/51.4 -> 14.7/14.5/14.9 Mbps sau ASSOC+cap15%; B (chua ASSOC) 50.8/51.3/51.0 khong doi; ue2 ~699 kbps, ue3 ~59.7 kbps khong doi; ca 3 UE song (results/closedloop_3ue_*_r*.out, results/cl3_runs/)
- 2026-11-03: hinh v2 (bo 3 giay khoi dong iperf3): UE1 giay 4-8: co so 50.01, cap chua ASSOC 50.01, ASSOC+cap15% 15.87 Mbps (std 0.01/0.01/0.08, 3 lan); UE2 0.70 va UE3 0.06 Mbps khong doi (figures/cl3_*_v2.png). Django viewer: webview/app.py
- 2026-11-03: cl3 tai B (30M/1000B, 300K/100B, 30K/80B) 3 lan: phan loai UE1 dung 3/3, UE3 dung 3/3, UE2 (URLLC) SAI 3/3 (doan mMTC); UE1 giay 4-8: 30.0 -> 16.6 Mbps sau ASSOC+cap15%, UE2 0.30, UE3 0.03 khong doi; B (chua ASSOC) 30.0 khong doi. Tai A (50M/700K/60K): 9/9 dung. 100% o tai A chi dung cho kich ban do (results/cl3_runs_b/)
- 2026-11-03: bat dau mo rong 6-10 UE: tao namespace ue4..ue10 (multi-ue.sh -cN tao tung cai); can them IMSI 006..010 vao core (hien co 001..005 va 001010016000006). Chua dung toi gNB/core
- 2026-11-03: vá start_ue_ns.sh (10.$((200+N)).1.100, N=10 loi truoc do); them IMSI 007..010 vao DB mysql dang chay (007,008=SST1; 009=SST2; 010=SST3; sqn reset 0). Chua bat UE nao, chua do RAM
- 2026-11-03: ue_scale_test.sh 6: bat 6 UE tuan tu, do RAM/load (results/ue_scale_6.out); chua thu du lieu
- 2026-11-03: ue_scale_6 OK (6 UE attach, RAM ~330MB/UE, load 1.2->3.7) nhung governor=powersave, chrome=18 tien trinh luc do; thu 10 UE sau khi pkill chrome + governor performance (results/ue_scale_6.out, ue_scale_10.out)
- 2026-11-03: 10 UE attach OK (RAM ~330MB/UE, kha_dung 1290MB, load 5.3, governor performance). Chay cl10.sh: 10 UE, tai xoay vong embb/urllc/mmtc (embb ue1,4,7,10; urllc 2,5,8; mmtc 3,6,9), A/B/C/D nhu cl3 (results/cl10_*.out)
- 2026-11-03: cl10.sh (10 UE) that bai: xapp_gmrp_rate assert 'out_len >= max' (sqlite3_wrapper.c:331 to_sql_string_mac_ue) -> gmrp.db rong -> build_dataset KeyError dt_false_count; xapp_slice_cap crash o buoc D (chua ro). Nguyen nhan nghi: buffer SQL co dinh khong du cho 10 UE. Du lieu 3 UE khong anh huong. Can sua flexric sqlite3_wrapper.c hoac ha so UE (results/cl10_runs/150647)
- 2026-11-03: va flexric sqlite3_wrapper.c: buffer[2048] -> buffer[32768] (MAC/RLC/PDCP ghi theo UE, assert out_len>=max khi nhieu UE); backup .bak10ue, diff results/flexric_sqlite_10ue.diff; build lai monitor xApps; thu N=6 roi 10 bang cl10.sh
- 2026-11-03: cl10 N=6 (sau va flexric): classify rc=0, khop RNTI 15534/15534, 6 UE song, phan loai dung 4/6 (2 UE URLLC bi doan mMTC, giong tai B cl3); ue1/ue4 eMBB sau ASSOC+cap15%: 8.34->3.65, 8.04->3.87 Mbps, URLLC/mMTC khong doi (results/cl10_n6_*.out)
- 2026-11-03: cl10 N=10: 7/10 dung (eMBB 4/4, mMTC 3/3, URLLC 0/3 doan mMTC); URLLC 300K/100B bidir sai 8/8 lan (cl3 B x3, n6 x2, n10 x3), URLLC 700K/150B dung 3/3 (cl3 A). eMBB A bao hoa ~4-5 Mbps/UE (4 UE). ASSOC+cap15% chia cho 4 UE (0.9-1.4 Mbps). results/cl10_n10_*.out
- 2026-11-03: ve figures/cl10_n6_n10.png/pdf tu results/cl10_n6_*.out va cl10_n10_*.out; so lieu: results/cl10_summary.csv
- 2026-11-03: figures/cl10_n6_n10.png: sua thang truc y chung (0.02-60) va vi tri chu thich; so khop results/cl10_n6_*.out, cl10_n10_*.out
- 2026-11-03: chay lai L1 seed 964 tren may sach (performance, khong chrome): results/live_py_964.out, live_py_964_check.out. Tieu chi truoc: dong y live-offline 3/3, vong loi<=2, dt_ok 156-165, du_phong chi o vong dau. Run phu KHONG dua vao train/test
- 2026-11-03: L1 seed 964 (may sach): dong y live-offline 3/3, 0 vong loi, dt_ok 156/162, du_phong 3/44 vong (chi so 0,18,21: khong chi o vong dau); UE3 mMTC doan URLLC (sai, live=offline), chi 21 cua so qua cong; chua ro nguyen nhan (results/live_py_964.out, live_py_964_check.out)
- 2026-11-03: lap closed-loop cl10.sh: N=6 x2, N=10 x2 (them vao N=6 1514, N=10 1547); ket qua results/cl10_n*_rep*.out. Run 964 (mMTC 4 kbps ngoai vung train) UE3 sai, khong dua vao bang do chinh xac
- 2026-11-03: lap cl10: N=6 4/6,4/6,4/6; N=10 7/10,10/10,8/10 (results/cl10_n*_rep*.out, cl10_wrong_ues.out); URLLC KHONG luon sai (N=10 rep1 dung 10/10). LUU Y: plot_cl10.py lay file glob [-1] => se doi sang file rep2 khi chay lai
- 2026-11-03 CHOT: cl10 N=6 x4 lan (4/6 moi lan), N=10 x3 lan (7,10,8 /10); loai cl10_n6_rep2_20261103_1721.out (do dang, khong co bang cuoi). URLLC N=6 0/8, N=10 4/9; eMBB va mMTC khong sai lan nao. plot_cl10.py chua chay lai
- 2026-11-06: lo chay docker compose down core, dung lai core; DB mat IMSI 007..010 (truoc do chi sua trong mysql dang chay, chua ghi oai_db.sql). Da them lai 007,008=SST1; 009=SST2; 010=SST3 vao DB va oai_db.sql (bak: oai_db.sql.bak_1793899070). Bang AccessAndMobilitySubscriptionData dang rong (step11 co du lieu, chua nap, chua ro co dung truoc day khong). Tiep: cl10.sh N=10 de kiem tra
- 2026-11-06: cl10 N=10 sau khi dung lai core (down+up): 10 UE attach OK, 10/10 song, phan loai dung 7/10 (eMBB 4/4, mMTC 3/3, URLLC 0/3), khop RNTI 29930; B chi cap eMBB SST1 (ue1, ue7) => SST IMSI 007..010 dung. LUU Y governor=powersave, chrome con 9 tien trinh => KHONG dua vao bang so lieu chinh (results/cl10_n10_after_down_*.out, cl10_runs/003114). Core coi nhu tuong duong ban truoc down; snapshot: docs/core_compose_snapshot.yaml, docs/oai_db_snapshot.sql
- 2026-11-06: thu Grafana live: cl10_live.sh = cl10.sh + xapp_live_rate ghi ~/live_db/live.db (chi de quan sat/demo, KHONG dua vao bang so lieu chinh); thu N=3 truoc
- 2026-11-06: cl10_live N=3 loi: xapp_live_rate + xapp_gmrp_rate (cung subscribe MAC/RLC/PDCP/GTP o buoc C) cung abort assoc_rb_tree_extract (13:03:58, 13:04:04), sau do xapp_slice_cap abort 4/4 (giong chuoi 03/11). live.db co du 3 RNTI 13:02:22-13:03:58; UE_SLICE/SLICE rong (gmrp khong subscribe SLICE). Huong sua: 1 xApp live duy nhat chay suot, phan loai tu ban sao live.db cat truoc moc buoc C (cl10_live2.sh, chi demo)
- 2026-11-06: chay cl10_live2.sh (EMBB=50M, N=3): 1 xApp live duy nhat + annotation giai doan; chi demo, khong dua vao bang so lieu chinh
- 2026-11-06: cl10_live2.sh EMBB=50M N=3 (results/cl10_runs/131639): KHONG crash (1 xApp live duy nhat), annotation hien; ue1 A 51.1 -> B 14.8 (SST1 nen B bi cap, khong sach) -> D 9.36 (chua ro vi sao thap hon B); phan loai 2/3 (URLLC->mMTC). Dashboard chi ve 1 RNTI (30468) du live.db co du 3 UE; dang chan doan
- 2026-11-06: live.db co du 3 RNTI (ue1=30468, ue2=54665, ue3=39932) nhung dashboard chi ve ue1: doi sang moi UE mot truy van (run/tools/mkdash.py sinh dashboard theo RNTI, nhan UE tu rnti.txt), bo partitionByValues, panel UE_SLICE (bang rong) va BLER, them panel throughput truc log. gnb.log buoc D: slice1 used=24000 co dinh (=15 PRB x1600) => cap dung; D 9.36 < B 14.8 chua ro vi sao
- 2026-11-06: cl10_live2.sh tu goi mkdash.py (sau attach va truoc buoc D); chay lai EMBB=50M N=3 de xem 3 duong ue1/ue2/ue3 live va so MCS giua B va D (giai thich D 9.36 < B 14.8)
- 2026-11-07: cl10_live2.sh EMBB=50M N=3 (results/cl10_runs/134227) THANH CONG: khong crash, dashboard 3 duong ue1/ue2/ue3 co nhan (mkdash.py), thay ro 4 bac A/B/C/D, PRB plateau B,D ~25K/s khop used=24000. ue1 A 51.6 -> B 13.2 -> D 14.7 Mbps; ue2 0.299, ue3 0.030 khong doi; phan loai 2/3 (URLLC->mMTC). D>B lan nay nguoc voi lan 131639 (D 9.36<B 14.8) => nghi dao dong do. governor=powersave, chrome=4 => chi la demo, KHONG dua vao bang so lieu chinh
- 2026-11-07: Bat dau hoc backend web Bai 0; chi giai thich, khong sua file; doc webview/app.py, mkdash.py, cl10_live2.sh, tom tat kien truc va ve so do luong du lieu
- 2026-11-07: tao run/tools/sandbox.sh (dung stack + N UE + xapp_live_rate, giu chay, Enter de tat) va sb.sh (ham cap/ld/res/rtt/tag) de chay tay kich ban tranh chap tai nguyen xem tren Grafana; chua chay; chi quan sat/demo, khong dua vao bang so lieu chinh
- 2026-11-09: đọc SLICE SM/ran_func_slice.c (chỉ đọc), kết quả: SLICE indication gNB dùng dữ liệu ngẫu nhiên giả lập, bảng ASSOC chỉ cập nhật từ xApp UE_SLICE_ASSOC, scheduler tra bảng RNTI trước và fallback về SST core.
- 2026-11-09: debug online 7/10 vs offline (đọc + replay), kết quả: code đặc trưng online và offline đồng nhất 100% (replay 18 run khớp 48/54 = 88.9%), chênh lệch 7/10 và 10/10 không do sửa mã mà nằm hoàn toàn trong biến động thống kê khi lưu lượng URLLC 300K/100B bidir dao động sát biên quyết định (CI 95% chồng lặp [0.692, 0.933], Fisher p=0.2105).
- 2026-11-09: phân tích offline (baseline, ablation, cửa sổ k, CI run, bảng profile/slice): RF đạt 48/54 (88.9% [77.4%, 95.8%]); cấu hình bỏ nhóm hướng đạt 48/54 (đoán đúng 4/6 đơn vị RF sai), tổng hợp không hướng đạt 47/54 (chênh lệch <=2 đơn vị, CI chồng lặp, McNemar p=1.000, không kết luận tương đương); k=3 tương đương k=10.
- 2026-11-10: HIEU DINH (khong sua dong cu 11-09): nguyen nhan dao dong 7/10, 10/10, 8/10 chua xac dinh; Fisher p=0.2105 khong phat hien khac biet, khong chung minh la nhieu; URLLC 300K/100B (goi do 132B, toc do do ~790 kbps) nam o vung URLLC/mMTC chong lan ve kich thuoc goi.
- 2026-11-10: HIEU DINH: k=3 va k=10 cung 48/54 (khong ket luan tuong duong); CI Clopper-Pearson 42/54 la [64.40, 87.96] (REPORT ghi 88.02 la sai); dataset_all.csv (v1) KHONG dung de train slice_clf_v1 (train_save.py:6,12-14), sha256 model 890cfc54...a250f0.
- 2026-11-10: v1 rate-only GroupKFold(5): 108/4884 cua so sai, tap trung o 2 run bien (URLLC 2561-2604 kbps -> eMBB; eMBB 2721-2730 kbps -> URLLC); v1 khong chong lan toc do do (eMBB 2721-20493, URLLC 281-2604); KPM Style 4 phia gNB loc theo lc_config nssai that (ran_func_kpm.c:265-290), chua doc noi gan c->nssai.- 2026-11-10: PREREG online v2 da commit (seed 1000-1017, PLANSET=v2 PERM=1); batch 20261109_224346 FAIL_INFRA giu lai, khong xoa.
- 2026-11-10: online v2 (seed 1000-1017, 18 run, PLANSET=v2 PERM=1) phat lai qua classify_db.py: 49/54=0.907 CP95 [0.797,0.969], bootstrap theo run [0.833,0.963]; eMBB 16/18, URLLC 18/18, mMTC 15/18; 5 loi o 5 run khac nhau, deu doan thanh URLLC; hash khop PREREG; chrome=17 do sau khi chay, chua xac minh dieu kien luc chay; khong phai closed-loop (results/online_v2_eval.out).
- 2026-11-10: online v2 (seed 1000-1017, 18 run) phat lai qua classify_db.py: 49/54=0.907 CP95 [0.797,0.969], bootstrap theo run [0.833,0.963]; eMBB 16/18, URLLC 18/18, mMTC 15/18; 5 loi o 5 run khac nhau deu doan URLLC; hash khop PREREG; chrome=17 do sau khi chay, chua xac minh luc chay; khong phai closed-loop.
- 2026-11-10: cl10_perm hop le seed 2000,2003,2004,2005: 28/40 (eMBB 14/14, mMTC 14/14, URLLC 0/12, deu doan mMTC; tham so 300K/100B co dinh); 2001,2002,2006 loai (sudo timeout); seed 2003 RAM 445MB load 8; closed-loop theo luat, khong do loi ich cho UE khac.
- 2026-11-10: HIEU DINH cl10_perm: 5 lan hop le (2000,2003,2004,2005,2006): 7,7,7,7,9 /10 = 37/50; eMBB+mMTC 35/35, URLLC 2/15 (seed 2006 dung 2/3, nen URLLC khong sai tat dinh); 2001,2002 loai (sudo timeout); thay cho dong truoc ghi 4 lan 28/40 va URLLC 0/12.
- 2026-11-11: S4 (4 UE, 2 eMBB 50M + URLLC + mMTC, A/B/C x3): RTT ue3 avg A 15.6, B 15.8-17.4, C 16.4-17.6 ms; cap 15% khong doi RTT/thong luong UE khac; 0% mat goi; khong co tranh chap thuc o rfsim; governor=powersave chrome=18 (vi pham dieu kien, chi mo ta); chi cap qua SST, chua ASSOC.
- 2026-11-11: HIEU DINH S4: res khong co dong receiver cua ue1/ue2 (khong co thong luong eMBB). Log gNB: B cap=[106..] slice1 used ~167048 PRB/s (~98.5% cua 169600, gia dinh 1600 khe/s) => cell gan day; C cap=[15..] used ~24000 => cap duoc ap. RTT ue3 A 15.6, B 15.8-17.4, C 16.4-17.6 ms (chenh B-C 0.5 ms < dao dong giua lan lap) => khong thay loi ich cap cho URLLC/mMTC; thay cho cau 'khong co tranh chap thuc'.
- 2026-11-11: ERRATUM PREREG_online_v2: governor/chrome khong duoc script ghi nen khong kiem chung duoc 18 run (sai lech so voi dang ky); bootstrap theo run la phan tich bo sung
- 2026-11-14: ra soat chuong 1-5: sua muc tieu/dong gop (classifier ngoai xApp, cap theo luat, khong co policy hoc), nhan = lop traffic, them related work dataset-based + NORI, thay bang 5.2/5.3, viet lai 5.5.4 voi s4_v2_032543 (so can xac nhan tu file)
- 2026-11-18 07:42 +07 — Near-RT recon (chi doc): chua co C feature/predict; map RNTI->CU UE o build_dataset.py; ctrl = xapp_slice_cap qua closed_loop_3ue.sh. Xem results/near_rt_recon.txt
- 2026-11-18 07:46 +07 — RF->C: export_rf_c.py + rf_c/rf_predict.c; 3939 hang (18 run batch_20261031_135310), 0 lech nhan, max|dprob|=2.9e-8, 661 ns/lan -> PASS. Xem results/c_rf_equiv.txt
- 2026-11-18 07:50 +07 — Viet docs/PREREG_v3.md (nhap, chua chay): train bo sung 4000-4023 (bo sinh _B, 6 cell URLLC x 4 run), test 5000-5017 PLANSET=v2 PERM=1; con CHUA DIEN: cach goi ban _B, co che ghi governor/Chrome/MemAvailable, nguong chap nhan v2.
- 2026-11-18 08:02 +07 — Buoc A xong: viet docs/PREREG_v3.md (chot thiet ke train 4000-4023 10 cell, test 5000-5023 8 cell), kiem trung seed -> results/v3_seed_check.out (KHONG TRUNG).
- 2026-11-18 08:04 +07 — Buoc B (tao perm_specs_v3.py, capture_multi_v3.sh, run_batch_v3.sh; --plan -> results/v3_plan_train.out, v3_plan_test.out; hash -> results/v3_hashes.out; syntax OK; --check-only DUNG truoc smoke seed 9000 vi governor=powersave!=performance -> results/v3_smoke.out).
- 2026-11-18 13:42 +07 — Train v2 buoc 1-2: results/v3_train_inspect.out, results/v3_train_runs.out (30 run 500-529 + 24 run 4000-4023, sha256 list f58ec703...). Phat hien mau thuan bo loc dong (tie_count vs train_save cua v1) -> hoi nguoi dung truoc khi train.
- 2026-11-18 13:44 +07 — DUNG theo nguoi dung (chua quyet bo loc train v2). CHUA viet train_v2.py, CHUA tao models/slice_clf_v2.joblib, CHUA sua PREREG_v3.md (buoc 5), CHUA them hash. v1 sha256 van 890cfc54...a250f0.
- 2026-11-18 13:46 +07 — Train v2: bo loc train = train_save.py (phase==traffic & label_agree!=False & b_dt_ok==True; tai tao 150 cay v1 = True). Tao run/tools/train_v2.py, models/slice_clf_v2.joblib (sha 4d25b752...ffb45, pickle model d3fb8045...468d, lan 2 trung), results/v3_train_v2.out; append results/v3_hashes.out; sua docs/PREREG_v3.md (trang thai, muc 3 lenh test PLANSET=v1, muc 4 bo loc, muc 7 hash, muc 8 a-d + ERRATUM bo loc 8646 vs 11826). GroupKFold(5) 149/162 don vi (chi bao cao). Chua chay seed test.
- 2026-11-18 13:57 +07 — Viet va dong bang run/tools/eval_v3.py (sha256 d271d4baf7bc896a61384212ac23cea4504e7231929e3e23adaf080ae39c30f6). Xac dinh bo loc danh gia (results/v3_eval_inspect.out): batch_20261031_135310 la offline 48/54; batch_20261110_140447 la online v2 49/54. Selftest tren du lieu cu tai lap dung 48/54 va 49/54; smoke seed 9000 3/3 (results/v3_eval_selftest.out). Append results/v3_hashes.out; sua docs/PREREG_v3.md (muc 5, 7). Models v1, v2 sha256 khong doi. CHUA chay test 5000-5023.
- 2026-11-18 15:22 +07 — Cap nhat PREREG_v3 muc 8 (a-g): batch test 5000-5023 (batch_20261118_135913, 24/24 OK, 0 loai, v3_excluded 'khong co'); run 5017 true=201; dieu kien may 24/24 run START OK, END OK. Kiem tra v3_batch_test_console.out va v3_eval_test.out: deu TON TAI. Sua docs/PREREG_v3.md; models v1, v2 sha256 khong doi.
- 2026-11-18 15:25 +07 — Cap nhat PREREG_v3 muc 7 va 8: ERRATUM sua 2 dong hien thi eval_v3.py (sha d271d4ba... sang 531fd93a..., .bak luu tai results/eval_v3_frozen_d271d4ba.py.bak); ghi nhan ket qua batch test seed 5000-5023 (v1: 59/72, v2: 65/72, 2x2: 59/0/6/7, 100B doi chieu 6/6, 120B sai 0/6; don vi chua_du: seed 5019 mMTC). Append results/v3_hashes.out; models v1, v2 sha256 khong doi.
- 2026-11-19 07:08 +0700 — đọc để lập runbook (khảo sát chỉ-đọc các script run/, run/tools/ và docs/CODEBASE_GUIDE.md, STATE.md; không sửa file nào).
- 2026-11-19 09:28 +0700 — tạo run/demo/ với wrapper và README, không sửa file có sẵn (tạo mới: run/demo/demo_3ue.sh, run/demo/demo_multi_ue.sh, run/demo/demo_contention.sh, run/demo/README.md).
- 2026-11-22 22:05 +0700 — Don dep repo (Pha C thu hep, tag pre_refactor_20261122): (1) khong sua/di chuyen bat ky file nao trong results/v3_hashes.out, capture_multi.sh, perm_specs.py, cl10_perm.sh, models/, patches/, docs/PREREG_*, results/, 5 file ra_*; (2) chuyen 53 file (18 file bak/old/step/v1/v2, run_s4_complete.sh bi cut dong 76 + dinh \vert{}, va 34 script LEGACY/DEAD/BROKEN) vao archive/ trong repo kem archive/MANIFEST.txt; xoa chuoi mat khau sudo plain-text khoi archive/run_batch_online_v2.sh va upload_for_review; (3) chuyen 26 muc (1.43 GiB: results.bak_1794391906, results.bak_1794409733 sau diff -rq, log.txt 244MB, cn5g/log.txt 50MB, run/tools/log.txt 33MB, run/core_logs_1028..1029 379MB, results/ra_compare_20261121_234036_PARTIAL_0953 175MB, __pycache__, .demo_3ue.sh.swp/.swo, refs_merged.bib 0B, 12 thu muc results rong) ra ~/thesis_archive_20261122/ kem MANIFEST.txt; (4) tao README.md, cap nhat .gitignore, tao va chay run/verify.sh (17/17 sha256 OK; eval_v3.py khop perm18 v1=48/54, online_v2 v1=49/54, v3 v1=59/72 & v2=65/72); (5) ghi nhan trang thai thi nghiem state-aware CAP1 (ra_*): Gate 0 (results/ra_gate0_20261121_220251, 1/1 pha) va Pha 1 (results/ra_sweep_20261121_224947, 48/48 pha seed 7000..7047) + Pha 2 (docs/PREREG_ra.md) da xong, trong Pha 1 co 8 pha thieu so lieu iperf3 eMBB do timeout TCP handshake khi RLC buffer chua xa het (P04, P09, P13, P15, P32, P37, P43, P45); Pha 3 (results/ra_compare_20261121_234036) da hoan tat 83/100 pha (C001..C083, seed 7100..7182, du 4 block dau + 3 pha block 5) va dung do o C084 do server restart.
2026-11-25: 0,66 us CO NGUON: results/c_rf_equiv.txt (661.2 ns/lan, hang 0, gcc -O2, median 5x1e6; C khop Py 3939/3939). Chua ghi CPU. Con lech: 2913 (final_eval_perm18only.out) vs 2937 (replay_gate.out) vs 3939 hang test.
2026-11-25: mapping UE->slice kiem tu gnb.log: cl3_093937 3/3 UE gan dung nhan doan (1,2,3); cl10 n6 (151446) ASSOC 1,3,3,1,3,3 va n10 (154744) 1,3,3,1,3,3,1,3,3,1 khop nhan doan, URLLC bi doan mMTC nen khong UE nao vao slice 2. Ghep theo thu tu thoi gian, chua doi chieu RNTI cl10; nhan that cl3 chua in thanh chu.
2026-11-25: classify_db.py:15 hard-code slice_clf_v1.joblib (Python); khong script .py/.sh trong run/ scripts/ goi ban C (rf_predict/CDLL/librf) nen ban C chi la ban xuat de do; khong thay v2 trong run/ scripts/; chua thay noi gui UE_SLICE_ASSOC; cl10_summary.csv: n6 4/6, n10 7/10.
2026-11-25: XAC NHAN $lab = cot du_doan cua classify.txt (classify_db.py, v1 Python); ASSOC gui 1 lan/run trong closed_loop_3ue.sh:32-37 va cl10_perm.sh:41-45; UE 'chua_du' bi bo qua (khong ASSOC); CAP1=$FLOOR gui kem; rnti.txt = mode rnti_dec theo cu_ue_id tu dataset_cls.csv.
2026-11-25: XAC NHAN run hong do sudo timeout (khong chay): cl10_n6_rep2_20261103_1721, cl10_perm_2001, cl10_perm_2002 (62 byte, noi dung 'sudo: timed out reading password'); cl10_wrong_ues.out khong loc nen ghi 0 UE sai cho run hong. Loai khoi thong ke. n10_rep1_1750 (1324 byte) co noi dung, chua xem; perm_2000/2003 1389 byte chua xem.
2026-11-25: XAC NHAN cl10_n10_rep1_20261103_1750 = 10/10 (hop le); nhan eMBB=1,URLLC=2,mMTC=3; perm_2000,2003-2006 co noi dung (chua doc); perm_2001/2002 loi sudo.
- 2026-11-25 18:19 +0700 — Bo buoc B va CAP1=$FLOOR khoi closed_loop_3ue.sh va cl10_perm.sh (chi giu ANH XA UE vao slice ASSOC, ASSOC gui kem CAP1=100 CAP2=100 CAP3=100); file da sua: run/tools/closed_loop_3ue.sh, run/tools/cl10_perm.sh; file sao luu: run/tools/closed_loop_3ue.sh.bak_cap15, run/tools/cl10_perm.sh.bak_cap15; luu y: moi so lieu cl10/cl3 cu (results/cl10_tonghop.txt, results/cl3_runs*, results/cl10_*) thu khi co cap 15%, can chay lai n3 va n10 de co so khong cap, chua chay.
2026-11-25: n3 khong cap xong (cl3_repeat.sh 3, results/closedloop_3ue_*_r*.out, cl3_nocap_batch_*.out): 3 vong dung 3/3 UE moi vong, thong luong A->D khong tut (UE1 ~51-52 Mbit/s). n10 seed 2003 khong cap: 7/10, eMBB van tut, nguyen nhan chua ro. Can ve lai plot_cl10 (bo cot B), kiem plot_cl3.
2026-11-25: copy du lieu tho n3 khong cap vao results/cl3_runs_nocap/ (cl3_184656, cl3_185005, cl3_185306 = 3 vong cl3_repeat.sh). Thu muc results/cl3_runs la du lieu CO cap, khong dung cho so khong cap.
2026-11-25: ve moi figures/en/closedloop_mapping_runs.* (anh xa dung/sai theo run, cap vs khong cap) va decision_time_stages.* (D_stages.csv n=54). Bo cac hinh thong luong cl3_ue*, cl10_n6_n10.
2026-11-25: luu script ve run/tools/plot_closedloop_mapping.py (closedloop_mapping_runs + decision_time_stages; co --no-old3).
2026-11-25: ve lai closedloop_mapping_n{3,6,10}.* mot mau, khong phan biet cap (khong lien quan phan loai/anh xa).
2026-11-25: ve figures/en/closedloop_split_n{3,6,10}.* bang run/tools/plot_closedloop_split.py (doc results/, tach eMBB+mMTC va URLLC, khong cap). Bo contention_3sessions, cl3_*, cl10_n6_n10, closedloop_runs (fig512, so lieu go tay thieu run).
2026-11-25: sua chu thich bi cat o closedloop_split_n6 (figsize rong hon). s4_rtt chi nam trong archive/, bo. Con kiem nhan 'Baseline (no cap)' o fig_en_run.py:18 (hinh ablation).
2026-11-25: da duyet 7 anh: perm18, online_v2, accuracy_vs_windows, per_run, baseline_ablation khop so. Can sua per_run (bo CI tung run n=3, dung dai CI theo run 0.815-0.963). Bo contention_3sessions, closedloop_runs. Luu y: URLLC closed-loop n6/n10 sai nhieu (6/30, 0/8) so voi offline 15/18, chua ro nguyen nhan.
2026-11-25: duyet them feature_importance, hinh_4_3, closedloop_split_n3: dat. Bo per_run_accuracy_ci (CI moi run n=3 vo nghia, thay bang 1 cau: 12/18 run dung 3/3, 6 run 2/3). Sua nhan 'Baseline (no cap)' o fig_en_run.py. Gia thuyet chua kiem: cl10_perm.sh dung URLLC 300K/100B, closed_loop_3ue.sh dung 700K/150B, URLLC sai o cl10 co the do ngoai vung huan luyen.
2026-11-27: select_model.py (GroupKFold 10 theo run, 28 cau hinh tree) -> results/model_selection.out; CV 81-84/90; chon RF 150 mf=0.5 84/90; test 47/54 va 49/54 (v1: 48, 49). Giu RF v1 chinh. models/slice_clf_sel.joblib sha256 9167a280...
2026-11-27: chay script doi chieu tu dong so lieu Results (cl10 perm, online/offline, timing, window sweep, C 661 ns) voi results/.
2026-11-27: script doi chieu: tat ca PASS (cl10 perm 4/0/3 va 4/2/3, ASSOC=10 moi run, governor=performance chrome=0, online 49/54, offline 0.889, timing, window sweep, C 661 ns). Sai: RAM 5 run perm la 445-2941 MB, khong phai 2.2-2.7 GB. Con kiem: bang payload, baselines, huong, don_vi_sai, online_v2_predictions, cau hinh tham so.
2026-11-27: script doi chieu bang don vi sai + new-run (online_v2_predictions). Phat hien: hinh_4_5 la acc theo cua so (khong phai don vi), hinh_4_6 khac so voi feature_importance_frozen (khong dung). Con kiem: bang payload (B_cells.csv), baselines, cau hinh tham so.
2026-11-27: doi chieu them: payload tab khop B_cells.csv. Sua caption hinh huong (acc theo cua so; don vi 17/18 22/23 9/13) va cau P(mMTC) 'decreases' (dl 200->300 tang nhe). Con kiem: CI Clopper-Pearson, McNemar, bang huong luong, khoang tham so.
2026-11-27: doi chieu: 12 CI Clopper-Pearson PASS; payload 60/60 va URLLC 20/30 khop. Hai chuong tex dan lai van la ban cu: con 10 muc chua sua (tab:cl10 seed 2006, cap 15% perm, Host Conditions RAM/seed 2001-2002, caption huong, P(mMTC) dl, 3 cau Discussion, doan Model v2 trong Design). Con kiem: McNemar p, bang huong luong train/test, khoang tham so URLLC.
2026-11-27: doi chieu cuoi: bang khoang tham so (tab:medians) KHONG khop bad_vs_train.out (URLLC max 1389, mMTC 16-287, eMBB payload 511-1379; trung vi 609/77.5/10104 nam ngoai khoang giua trung vi train va test). Con kiem: McNemar p, 162/162, trung vi do duoc. Sua tay 11 muc trong 2 chuong.
2026-11-27: 162/162 co nguon (baseline_963.out). Nguon McNemar: results/offline_analysis/supplements_output.txt; nguon tab:medians nghi la profile_table.md (chua kiem).
2026-11-27: tab:medians KHOP profile_table.md (meta_* cua dataset_v2), lech voi bad_vs_train.out vi bad_vs_train chi gom 48 run; can ghi ro tap run trong caption (muc 11 doi). Con kiem: McNemar rows (supplements_output.txt dong 40-58), so run dataset_v2, so dac trung threshold rule (CSV ghi 33, van ban ghi 4).
2026-11-27: McNemar: 14/14 p-value khop supplements_output.txt. Con mo: so dac trung threshold rule (4 hay 33) va tap run cua profile_table.md/tab:medians (REPORT.md chi neu 30+18 run).
2026-11-27: ban cuoi: dang xac dinh so dac trung luat nguong (run_offline_analysis.py dong 259-275) va tap run cua tab:medians (cot meta_* trong run/data/runs).
2026-11-27: xac nhan luat nguong dung 4 dac trung (SimpleRuleClassifier). Con xac dinh tap run cua tab:medians: nhom meta_rate/meta_pkt theo ngay thu muc run.
2026-11-27: duyet chuong Design/Results (ban Claude khac): con 4 loi (0.66us co nguon c_rf_equiv.txt khong xoa; Discussion cau 1; P(mMTC) dl; caption huong). Kiem tab:cl10 theo cac file cl10_n10_nocap_s*.
2026-11-27: cl10 nocap (35/50, URLLC 0/15) thay dong 191-192 (series co cap, 37/50); seed 2001/2002 loi sudo; v2 59->65/72 post hoc giu trong Results.
2026-11-27: Design/Results chuong cuoi: chi v1; cl10 nocap 35/50 (URLLC 0/15, 5 UE bi chuyen khoi SST2); fixed-cell 59/72; throughput eMBB 15.3->8.9 Mbit/s (chua tim nguyen nhan); commit OAI/FlexRIC truoc khi ghi hash; ket qua check_thesis.sh trong check_thesis.out
2026-11-27: duyet chuong Design/Results (ban Claude khac): con 4 loi (0.66us co nguon c_rf_equiv.txt khong xoa; Discussion cau 1; P(mMTC) dl; caption huong). Kiem tab:cl10 theo cac file cl10_n10_nocap_s*.
2026-11-28: GB train xong (results/train_gb.out, hash o results/gb_hashes.out); chay eval_gb_offline.py (results/eval_gb_offline.out). Chon GB dua tren CV train + chi phi suy luan; moi so GB tren test la post hoc
2026-11-28: QUYET DINH: giu Random Forest (slice_clf_v1) lam mo hinh luan van; GB chi la thu nghiem post hoc (results/train_gb.out, eval_gb_offline.out: 50/54, McNemar p=0.625). Dong 'Chon GB' ngay 2026-11-28 khong con hieu luc. Ban luu RF: commit cc03e8f, tag rf_final_20261128
