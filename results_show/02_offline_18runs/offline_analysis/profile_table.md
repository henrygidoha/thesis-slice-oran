# Bảng Đặc Tả Lưu Lượng Các Lớp Dịch Vụ (Traffic Profiles)

Bảng tổng hợp đặc tả lưu lượng cho 3 lớp dịch vụ mạng 5G (eMBB, URLLC, mMTC) được trích xuất trực tiếp từ các trường siêu dữ liệu `meta_*` trong tập dữ liệu (`dataset_v2.csv`/`dataset.csv`) và tệp cấu hình kịch bản thực nghiệm `manifest.json`.

| Lớp Dịch Vụ | Tốc Độ Đặt (Rate) | Kích Thước Gói (Packet Size) | Hướng Truyền (Direction) | Công Cụ Sinh Tải | Tham Số Lệnh iperf3 | Số Lượng UE Phục Vụ |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **eMBB** | **457 kbps – 19,964 kbps**<br>(Trung vị: 10,104 kbps / ~10.1 Mbps) | **500 – 1400 Bytes**<br>(Trung vị: 1033 Bytes) | Chiều xuống (DL) / Hai chiều (Bidir) / Chiều lên (UL) | `iperf3` (UDP) | `-u -b <rate>K -l <len> [-R / --bidir]` | 1 UE / run (multi3ue); 4 UE / run (cl10: ue1, 4, 7, 10 với `-b 8M -l 1200 -R`) |
| **URLLC** | **50 kbps – 1,433 kbps**<br>(Trung vị: 609 kbps) | **68 – 395 Bytes**<br>(Trung vị: 217 Bytes) | Hai chiều (Bidir) / Chiều lên (UL) / Chiều xuống (DL) | `iperf3` (UDP) | `-u -b <rate>K -l <len> [--bidir / -R]` | 1 UE / run (multi3ue); 3 UE / run (cl10: ue2, 5, 8 với `-b 300K -l 100 --bidir`) |
| **mMTC** | **2 kbps – 294 kbps**<br>(Trung vị: 77.5 kbps) | **21 – 200 Bytes**<br>(Trung vị: 91.5 Bytes) | Chiều lên (UL) / Hai chiều (Bidir) / Chiều xuống (DL) | `iperf3` (UDP) | `-u -b <rate>K -l <len> [-R / --bidir]` | 1 UE / run (multi3ue); 3 UE / run (cl10: ue3, 6, 9 với `-b 30K -l 80`) |

### Ghi Chú Phân Bổ:
1. **eMBB**: Băng thông cao và kích thước gói lớn xấp xỉ MTU mạng (trung vị 1033 Bytes, tối đa 1400 Bytes), phát bằng iperf3 UDP tốc độ cố định.
2. **URLLC**: Băng thông mức trung bình (50 - 1433 kbps), gói tin nhỏ (trung vị 217 Bytes). Lưu lượng iperf3 UDP được gửi với tốc độ cố định; hướng truyền là ngẫu nhiên theo cấu hình seed thực nghiệm (chi tiết số đơn vị mỗi hướng xem tại Bảng chéo A2).
3. **mMTC**: Băng thông thấp (chủ yếu dưới 300 kbps, trung vị 77.5 kbps) với gói tin nhỏ (trung vị 91.5 Bytes), gửi qua iperf3 UDP tốc độ cố định với hướng truyền ngẫu nhiên (chủ yếu chiều lên UL theo Bảng chéo A2).
