# Bảng Cấu Hình Phân Lát Mạng (Slice Tables)

Tài liệu gồm 2 bảng cấu hình phân lát mạng: cấu hình tĩnh mức Core 5G theo thuê bao (truy vấn từ MySQL `oai_db`) và cấu hình điều khiển động trong kịch bản vòng kín `cl10`.

---

## Bảng 1: Cấu hình Thuê bao Core 5G (Truy vấn MySQL `oai_db`)

Bảng trích xuất trực tiếp từ bảng `SessionManagementSubscriptionData` trong cơ sở dữ liệu MySQL `oai_db` của mạng lõi OpenAirInterface 5G Core cho 10 UE (IMSI từ `001010000000001` đến `001010000000010`).

*(Lưu ý về nguồn dữ liệu: Nguồn là truy vấn MySQL trực tiếp từ cơ sở dữ liệu `oai_db`, KHÔNG phải từ tệp khởi tạo `oai_db.sql`. Khi kiểm tra tệp `cn5g/database/oai_db.sql` bằng lệnh `grep`, câu lệnh `INSERT INTO SessionManagementSubscriptionData VALUES` chỉ chứa định nghĩa trực tiếp cho 6 IMSI đầu tiên từ `001010000000001` đến `001010000000006`; 4 IMSI sau từ `001010000000007` đến `001010000000010` được bổ sung trong cơ sở dữ liệu qua các câu lệnh `INSERT ... SELECT`).*

| IMSI | SST | 5QI |
| :---: | :---: | :---: |
| 001010000000001 | 1 | 9 |
| 001010000000002 | 1 | 9 |
| 001010000000003 | 2 | 7 |
| 001010000000004 | 2 | 7 |
| 001010000000005 | 3 | 8 |
| 001010000000006 | 3 | 8 |
| 001010000000007 | 1 | 9 |
| 001010000000008 | 1 | 9 |
| 001010000000009 | 2 | 7 |
| 001010000000010 | 3 | 8 |

---

## Bảng 2: Điều Khiển Phân Lát Động Kịch Bản Vòng Kín `cl10`

Bảng đối chiếu 10 UE trong kịch bản `cl10.sh`: lớp lưu lượng thực tế sinh tải, SST đăng ký ban đầu tại mạng lõi, nhãn kỳ vọng của xApp, kết quả đo thực tế qua 3 lần chạy $N=10$ (`cl10_cl6_ue_details.csv`), lát cắt được gán lại sau lệnh điều khiển ASSOC, và chính sách giới hạn tài nguyên vô tuyến (PRB Cap).

| UE | Lớp Traffic | SST Đăng Ký | Nhãn kỳ vọng | Kết quả đo (Đúng / 3 lần N=10) | Slice Index Sau ASSOC | Giới Hạn PRB (Cap) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| UE1 | eMBB | 1 | 1 | 3/3 | 1 | 15% |
| UE2 | URLLC | 1 | 2 | 1/3 | 2 | 100% |
| UE3 | mMTC | 2 | 3 | 3/3 | 3 | 100% |
| UE4 | eMBB | 2 | 1 | 3/3 | 1 | 15% |
| UE5 | URLLC | 3 | 2 | 2/3 | 2 | 100% |
| UE6 | mMTC | 3 | 3 | 3/3 | 3 | 100% |
| UE7 | eMBB | 1 | 1 | 3/3 | 1 | 15% |
| UE8 | URLLC | 1 | 2 | 1/3 | 2 | 100% |
| UE9 | mMTC | 2 | 3 | 3/3 | 3 | 100% |
| UE10 | eMBB | 3 | 1 | 3/3 | 1 | 15% |

### Ghi chú vận hành:
1. **Lệch pha giữa SST và Lưu lượng:** Trong kịch bản kiểm thử vòng kín đa UE, có đúng **7/10 UE (UE2, UE3, UE4, UE5, UE8, UE9, UE10)** có lớp lưu lượng thực tế khác với SST đăng ký ban đầu tại Core 5G; chỉ có 3 UE (UE1, UE6, UE7) có SST đăng ký trùng khớp với lớp traffic thực tế.
2. **Quyết định điều khiển:** Sau giai đoạn thu thập dữ liệu (Phase C), xApp phân loại lưu lượng theo hành vi thực tế và gửi lệnh `send CAP1=15 CAP2=100 CAP3=100 ASSOC_RNTI=<rnti> ASSOC_SLICE=<nhãn>`.
3. **Thực thi chính sách tài nguyên:** Mức cap 15% áp cho cả slice 1, chia chung cho 4 UE eMBB; hiện tại chưa có thí nghiệm đo lợi ích thực tế cho các slice khác.
