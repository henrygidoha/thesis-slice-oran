# PREREG: danh gia online doc lap (viet 2026-11-10, TRUOC khi chay)

## Dong bang
- model: models/slice_clf_v1.joblib sha256=890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0
- build_dataset.py sha256=11db43adcbb2a300b8350751822ef4d1b4d351e8a69665ca78d73baed01596e7
- classify_db.py sha256=32ff9330d57fdc7ad6be04f06a52fb805601c424961b14c278dad4a7ac745a74
- classify_db_batch.py sha256=41a40a90e30985d8d95b3acb9ec6be95bf32fea4583e15320ac7c27164393432
- perm_specs.py sha256=ca1e58035ab6564a701bfc8282852026a9a9e2595c58d1a9acb0f47aa4e392c6
- capture_multi.sh sha256=ef62f14b94dc54d76f5ff12ec711d8f290aa0fd141ddfdbe753e1fc79fce30cd
- run_batch.sh sha256=c9360e8a2936417073a9829211b97d445372d03cb57058089ea6f06356717314
- Khong retrain, khong sua ma, khong dung ket qua de chinh mo hinh.

## Thiet ke
- Lenh: PLANSET=v2 PERM=1 ./run_batch.sh 18 1000 60 (seed 1000-1017, 60 s/run)
- 18 run x 3 UE = 54 don vi. Hoan vi lop theo seed%6 (perm_specs.py): moi hoan vi dung 3 lan (can bang, khong ngau nhien hoan toan). Toc do, kich thuoc goi, huong truyen ngau nhien theo seed (capture_multi.sh, PLANSET=v2).
- Seed da dung truoc do, khong dung lai: 100-129, 200-202, 300-316, 400-402, 500-529, 600-601, 700-702, 800-817, 900, 918, 919, 950-952, 960-966; 1100 chi de thu ha tang (khong tinh).
- Phat lai tren DB that cua run moi qua classify_db.py, KHONG phai closed-loop.

## Quy tac quyet dinh (nhu classify_db.py)
- cong 5 kbps tren (dl+ul bytes_per_s)*8/1e3, n>=3 cua so, mode cua toi da 10 cua so dau, fillna(0.0). Don vi bi bo qua tinh la SAI, mau so giu 54.

## Chi so
- Chinh: accuracy don vi + Clopper-Pearson 95% (gia dinh doc lap giua don vi; cac run dung chung bo sinh tai nen CI thuc te rong hon).
- Phu: theo lop, confusion matrix, theo hoan vi.
- Moc tham chieu mo ta: perm18 48/54 = 88.9% [77.4%, 95.8%]. KHONG so sanh thong ke voi luat nguong (54 don vi khong du cong suat).

## Dieu kien run
- governor=performance, chrome=0 ghi o dong dau; khong dat thi dung.
- Chi loai run vi loi ha tang: UE khong attach, gNB/core khong san sang, label_agree False>0 hoac traffic loi (tieu chi cua run_batch.sh). Moi lan thu, ke ca FAIL, giu trong batch_log.tsv. Khong loai theo ket qua. Khong chay lai vi ket qua xau.
- Run loi thay bang seed 1018, 1019,... (liet ke trong bao cao; can bang hoan vi co the lech).

## Lan thu truoc (ha tang)
- batch_20261109_224346_online_v2 (2026-11-09 toi): seed 900, 918, 919 deu FAIL_INFRA "UE khong len (proc=0)", 920 co core log; khong co du lieu hay du doan. Khong dung lai cac seed nay.

## ERRATUM (2026-11-11, sau khi chay)
- Dieu kien "governor=performance, chrome=0 ghi o dong dau" KHONG duoc run_batch.sh / capture_multi.sh thuc hien: hai script khong ghi governor hay chrome, va khong tim thay ghi chu nao trong results/online_v2*. Dieu kien khong kiem chung duoc cho 18 run; day la sai lech so voi dang ky.
- Bootstrap theo run (83.3-96.3%) la phan tich bo sung, khong nam trong dang ky.
