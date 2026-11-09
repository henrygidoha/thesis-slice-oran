# NHẬT KÝ VÀ TÀI LIỆU ÔN TẬP LUẬN VĂN (LEARN_NOTES.md)
**Dự án**: Phân loại Network Slice 5G bằng Machine Learning  
**Sinh viên**: Henry | **Hệ thống**: OAI 5G SA (RFsim) + FlexRIC (near-RT RIC) + OAI CN5G

---

## Module M0: Bản đồ tổng thể hệ thống (2026-10-30)
1. **Kiến trúc luồng kép**: Hệ thống tách biệt hoàn toàn giữa *Luồng dữ liệu người dùng 5G* (UE <-> gNB <-> UPF <-> ext-dn) và *Luồng giám sát O-RAN E2* (gNB E2 Agent -> nearRT-RIC -> xApps -> SQLite).
2. **Mạng lõi 5G (CN5G)**: 10 container chạy trên bridge `oai-cn5g` (dải `192.168.70.128/26`), Host giữ vai trò gateway `192.168.70.129`. AMF nhận tín hiệu N2 tại `192.168.70.132:38412`, UPF xử lý lưu lượng N3 tại `192.168.70.134:2152`.
3. **Mô phỏng vô tuyến (RFsim)**: gNB lắng nghe kết nối RFsim tại cổng 4043; các UE (`nr-uesoftmodem`) được cách ly trong từng network namespace (`ue1`, `ue2`, `ue3`) qua veth pairs (`10.20N.1.0/24`) để tránh xung đột IP và bảng định tuyến của card mạng ảo `oaitun_ue1`.
4. **Thu thập dữ liệu O-RAN E2**: gNB kết nối tới nearRT-RIC tại `127.0.0.1:36421` (SCTP); 4 xApp thu thập độc lập (1 xApp GMRP chu kỳ 10ms xuất `gmrp.db`, 3 xApp KPM Style 4 chu kỳ 1s xuất `kpm_sst1/2/3.db`).
5. **Trích xuất đặc trưng & Huấn luyện ML**: Script `build_dataset.py` đồng bộ mốc thời gian, trích xuất 64 cột (51 cột base + 13 cột burstiness `b_*`) xuất ra `dataset_v2.csv` để mô hình Random Forest/XGBoost phân loại 3 lát cắt mạng (eMBB, URLLC, mMTC).
