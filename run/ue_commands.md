# HƯỚNG DẪN VÀ DANH SÁCH LỆNH CHẠY 6 UE RF-SIMULATOR (3 SLICE)

Tài liệu tham khảo: `doc/NR_SA_Tutorial_OAI_multi_UE.md` và `tools/scripts/multi-ue.sh`.
Cấu hình mẫu dùng chung: `/home/henry/thesis_final_one/run/ue_base.conf`.

---

## Bảng phân bổ tham số 6 UE

| UE ID | Namespace | Slice | SST | 5QI | IMSI | Server Address (veth) | Telnet Port | IP trong CN5G |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **UE 1** | `ue1` | eMBB | 1 | 9 | `001010000000001` | `10.201.1.100` | 9095 | `10.0.0.2` |
| **UE 2** | `ue2` | eMBB | 1 | 9 | `001010000000002` | `10.202.1.100` | 9096 | `10.0.0.3` |
| **UE 3** | `ue3` | URLLC | 2 | 7 | `001010000000003` | `10.203.1.100` | 9097 | `10.0.0.4` |
| **UE 4** | `ue4` | URLLC | 2 | 7 | `001010000000004` | `10.204.1.100` | 9098 | `10.0.0.5` |
| **UE 5** | `ue5` | mMTC | 3 | 8 | `001010000000005` | `10.205.1.100` | 9099 | `10.0.0.6` |
| **UE 6** | `ue6` | mMTC | 3 | 8 | `001010000000006` | `10.206.1.100` | 9100 | `10.0.0.7` |

---

## Chi tiết lệnh thực thi cho từng UE

### 1. UE 1 (eMBB - SST=1, 5QI=9)
- **Tạo và vào namespace (mở terminal mới):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g
  sudo ./tools/scripts/multi-ue.sh -c1
  sudo ./tools/scripts/multi-ue.sh -o1
  ```
- **Chạy nrUE (trong shell namespace):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g/build
  sudo ./nr-uesoftmodem -O /home/henry/thesis_final_one/run/ue_base.conf \
      -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim \
      --uicc0.imsi 001010000000001 \
      --uicc0.pdu_sessions.[0].nssai_sst 1 \
      --rfsimulator.[0].options chanmod \
      --rfsimulator.[0].serveraddr 10.201.1.100 \
      --telnetsrv --telnetsrv.listenport 9095
  ```

---

### 2. UE 2 (eMBB - SST=1, 5QI=9)
- **Tạo và vào namespace (mở terminal mới):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g
  sudo ./tools/scripts/multi-ue.sh -c2
  sudo ./tools/scripts/multi-ue.sh -o2
  ```
- **Chạy nrUE (trong shell namespace):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g/build
  sudo ./nr-uesoftmodem -O /home/henry/thesis_final_one/run/ue_base.conf \
      -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim \
      --uicc0.imsi 001010000000002 \
      --uicc0.pdu_sessions.[0].nssai_sst 1 \
      --rfsimulator.[0].options chanmod \
      --rfsimulator.[0].serveraddr 10.202.1.100 \
      --telnetsrv --telnetsrv.listenport 9096
  ```

---

### 3. UE 3 (URLLC - SST=2, 5QI=7)
- **Tạo và vào namespace (mở terminal mới):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g
  sudo ./tools/scripts/multi-ue.sh -c3
  sudo ./tools/scripts/multi-ue.sh -o3
  ```
- **Chạy nrUE (trong shell namespace):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g/build
  sudo ./nr-uesoftmodem -O /home/henry/thesis_final_one/run/ue_base.conf \
      -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim \
      --uicc0.imsi 001010000000003 \
      --uicc0.pdu_sessions.[0].nssai_sst 2 \
      --rfsimulator.[0].options chanmod \
      --rfsimulator.[0].serveraddr 10.203.1.100 \
      --telnetsrv --telnetsrv.listenport 9097
  ```

---

### 4. UE 4 (URLLC - SST=2, 5QI=7)
- **Tạo và vào namespace (mở terminal mới):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g
  sudo ./tools/scripts/multi-ue.sh -c4
  sudo ./tools/scripts/multi-ue.sh -o4
  ```
- **Chạy nrUE (trong shell namespace):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g/build
  sudo ./nr-uesoftmodem -O /home/henry/thesis_final_one/run/ue_base.conf \
      -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim \
      --uicc0.imsi 001010000000004 \
      --uicc0.pdu_sessions.[0].nssai_sst 2 \
      --rfsimulator.[0].options chanmod \
      --rfsimulator.[0].serveraddr 10.204.1.100 \
      --telnetsrv --telnetsrv.listenport 9098
  ```

---

### 5. UE 5 (mMTC - SST=3, 5QI=8)
- **Tạo và vào namespace (mở terminal mới):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g
  sudo ./tools/scripts/multi-ue.sh -c5
  sudo ./tools/scripts/multi-ue.sh -o5
  ```
- **Chạy nrUE (trong shell namespace):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g/build
  sudo ./nr-uesoftmodem -O /home/henry/thesis_final_one/run/ue_base.conf \
      -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim \
      --uicc0.imsi 001010000000005 \
      --uicc0.pdu_sessions.[0].nssai_sst 3 \
      --rfsimulator.[0].options chanmod \
      --rfsimulator.[0].serveraddr 10.205.1.100 \
      --telnetsrv --telnetsrv.listenport 9099
  ```

---

### 6. UE 6 (mMTC - SST=3, 5QI=8)
- **Tạo và vào namespace (mở terminal mới):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g
  sudo ./tools/scripts/multi-ue.sh -c6
  sudo ./tools/scripts/multi-ue.sh -o6
  ```
- **Chạy nrUE (trong shell namespace):**
  ```bash
  cd /home/henry/thesis_final_one/openairinterface5g/build
  sudo ./nr-uesoftmodem -O /home/henry/thesis_final_one/run/ue_base.conf \
      -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim \
      --uicc0.imsi 001010000000006 \
      --uicc0.pdu_sessions.[0].nssai_sst 3 \
      --rfsimulator.[0].options chanmod \
      --rfsimulator.[0].serveraddr 10.206.1.100 \
      --telnetsrv --telnetsrv.listenport 9100
  ```

---

## Dọn dẹp namespaces sau khi kết thúc thử nghiệm
```bash
cd /home/henry/thesis_final_one/openairinterface5g
for id in 1 2 3 4 5 6; do
    sudo ./tools/scripts/multi-ue.sh -d$id
done
```
