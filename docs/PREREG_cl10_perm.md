# PREREG: cl10 hoan vi (viet 2026-11-10, TRUOC khi chay)
- Mo hinh dong bang: sha256=890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0
- classify_db.py sha256=32ff9330d57fdc7ad6be04f06a52fb805601c424961b14c278dad4a7ac745a74
- cl10_perm.sh sha256=e72d2827f924718c66f2f2a36322879d3715f1c9d572347ddaaa32611aaf934c (cl10.sh + hoan vi lop theo seed + chan dieu kien)
- Lenh: SEED=2000..2004 ./cl10_perm.sh (5 lan, N=10 UE, 4 eMBB 3 URLLC 3 mMTC xao tron theo seed). SST theo IMSI giu nguyen.
- Tham so tai co dinh nhu cl10 (eMBB 8M/1200B, URLLC 300K/100B bidir, mMTC 30K/80B): doc lap ve vi tri UE, KHONG doc lap ve tham so. Bao rieng URLLC.
- Chi so chinh: accuracy don vi (UE) gop 50 don vi + tung lan; CP95 (gia dinh doc lap) + bootstrap theo lan. Phu: theo lop, thong luong eMBB A/B/D.
- Chi loai lan vi loi ha tang (UE khong len, core/gNB khong san sang, DIEU KIEN KHONG DAT); giu moi lan thu. Khong chay lai vi ket qua xau. Thay bang seed 2005, 2006.
- Ket qua thap hon cl10 cu (25/30) van bao nguyen van. Day la closed-loop theo luat (phan loai -> ASSOC -> cap 15%); khong do loi ich cho UE khac.
- Seed 2000-2004 chua dung (kiem tra bang grep truoc khi chay).
