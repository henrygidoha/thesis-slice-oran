# BAN GIAO: phan loai slice online (2026-10-31)
Quy uoc user: tieng Viet, ngan gon, thang; moi so phai dan ve file trong results/; khong tu khen khi chua kiem dinh.
Prompt Antigravity: nho, tung buoc, co dieu kien dung; muc low mac dinh, bao user khi can medium/high; output dan trong khoi code.
Sau moi tac vu: them dong vao docs/STATE_LOG.md (chi ghi them), cap nhat docs/STATE.md.

## 1. DA XONG (offline)
- Thiet ke: train 30 run gan cung (batch_20261029_223406), test 18 run hoan vi deu (batch_20261031_135310). RandomForest 150 cay, bo dac trung "base", NaN->0, GroupKFold theo run.
- So chinh: acc theo don vi (run,UE) = 0.889, CI theo run [0.815,0.963], 54 don vi, 18 run: results/final_eval_perm18only.out. Ban 35 run (hoan vi chua deu): 0.862 [0.793,0.927] va baseline xao nhan 0.339+-0.047 (50 lan): results/final_eval.out.
- 6/54 don vi sai, sai 100% cua so (results/don_vi_sai.out, bad_vs_train.out, train_coverage.out). Loi dan o URLLC bidir, mMTC khong-UL, eMBB UL; train phu thua cac goc nay. 0.889 chi ap dung trong vung tham so train phu. Cac bo dac trung chong CI nhau: khong xep hang. Chua co F1 theo lop.
- 6 hinh chuong 4: figures/hinh_4_*.png/pdf; so lieu hinh: results/hinh_4_*_du_lieu.csv.
- Mo hinh: models/slice_clf_v1.joblib (results/model_card.txt, sklearn 1.9.0, python 3.14.7).

## 2. DA XONG (online gia lap, phan loai ngoai xApp)
- A1 dac trung khong can manifest: 18/18 run khop tuyet doi (results/replay_nomani_all.out).
- A2 cat cut (khong nhin truoc): 108/108 OK, 0 STOP, K=1,3,5,10,30,50 (results/replay_cut_all.out).
- Cong "co traffic" 5 kbit/s (chon truoc): results/replay_gate.out; bo phieu k cua so: k=1 0.833, k>=3 0.889 (results/replay_k.out). Day la can tren (dac trung tinh hau kiem).
- Tre ghi DB that (1 run phu): lag p95 0.02s, max 0.51s (results/live_probe_active.out). results/live_probe.out SAI, khong dung.
- live_once.py, live_loop.py (run/tools): chay duoc tren run phu seed 951: 3/3 dung (results/live_loop.out), NHUNG thu tu UE trung thu tu train => chi la minh chung chay duoc, KHONG phai danh gia. build_dataset chay lai moi 2s, thoi gian tang 0.12s->1.57s o run 73s.
- dt_ok: run 951 (co vong lap) 132/162; run 952 (khong vong lap) 153/165; 18 run cu mat toi da 6. May dang nhieu (chrome/edge/antigravity). CHUA ket luan vong lap anh huong gNB. Luan van chi ghi "chua ket luan".
- Run phu seed 950,951,952 (runs 163926, 165644, 170235) KHONG dua vao train/test.

## 3. DANG LAM: xApp Python (muc tieu: nhung phan loai vao xApp, CHUA chia tai nguyen)
- flexric/build_py da build (cmake XAPP_MULTILANGUAGE=ON, khop build/: E2AP_V2, KPM_V2_03, ASN). KHONG make install, KHONG dung flexric/build.
- Import chay duoc khi:
  cd ~/thesis_final_one/flexric/build_py/examples/xApp/python3
  LD_PRELOAD=$HOME/thesis_final_one/flexric/build_py/libasn1_nr_rrc.so GLIBC_TUNABLES=glibc.rtld.execstack=2 PYTHONPATH=$PWD python3 -c "import xapp_sdk"
  (libasn1_nr_rrc.so goi tu build_py/examples/xApp/c/monitor/RRC_MESSAGES/libasn1_nr_rrc.a bang gcc -shared -Wl,--whole-archive ...; glibc 2.42 tu choi execstack nen can GLIBC_TUNABLES.)
- Chua chay xApp Python tren he thong that. File mau: flexric/examples/xApp/python3/xapp_mac_rlc_pdcp_gtp_moni.py (callback MAC/RLC/PDCP).

## 4. BUOC TIEP (moi buoc co dieu kien dung, dung lai neu khong khop)
P5. Chay he thong that (gNB rfsim + core + UE, dung capture_multi.sh/run_batch.sh nhu cu, doc truoc de biet cach khoi dong xApp) va chay ban sao cua ve du Python de xem callback nhan duoc truong nao (tstamp, rnti, bo dem tich luy). Dung neu: import loi, hoac khong nhan duoc ban tin.
P6. Viet xApp Python ghi du lieu tuong duong bang MAC_UE/RLC_bearer/PDCP_bearer (cung cot, cung don vi, tstamp/1e6) de build_dataset.py doc duoc; so khop dataset.csv theo cach A1/A2 (khop tuyet doi tren cot trong model_card.txt). Dung neu lech bat ky cot nao.
P7. Chi sau P6: nhung dac trung + du doan vao xApp; nhan cham diem lay tu plan.tsv (khong dung manifest, khong dung phase). Do rieng so online, khong gop voi 0.889; chay tren >=18 run hoan vi moi (seed chua dung, khong dua vao train/test).
Moi lan chay he thong phai kiem b_dt_ok va label_agree sau run; dong chrome/edge truoc; chay nice -n 19.

## 5. CHUA LAM / KHONG BIET
- Closed-loop dieu khien (chia PRB theo slice): chua lam. gNB_scheduler_dlsch.c chi lay nssai "cho external policies"; co ran_func_slice.c, ran_func_rc.c, flexric slice_sm/rc_sm nhung chua kiem chung chia duoc tai nguyen. Chua biet de cuong co yeu cau closed-loop khong: HOI THAY HUONG DAN.
- Chuong 4 (ket qua) chua viet; chua soan khung.
- docs/STATE.md chua cap nhat voi cac muc tren (chua thay cau truc cu).
