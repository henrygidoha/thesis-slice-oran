# STATE — 5G RAN (OAI) + near-RT RIC (FlexRIC)

Cập nhật: 2026-10-28 00:03 +07 — Bước 0 (khảo sát chỉ-đọc) XONG. Chưa cài/build gì.

## Hệ thống
- OS: Fedora Linux 43 (Workstation), kernel 7.2.5-100.fc43.x86_64 (SUPPORT_END=2026-12-02)
- CPU: 16 nproc; RAM 15Gi (khả dụng ~7.0Gi), swap 8Gi (đang dùng 3.5Gi)
- Disk /home: 98G, trống 37G
- gcc 15.3.1, cmake 3.31.11, Python 3.14.7, git 2.55.0, SWIG 4.3.1

## Repo
- flexric: nhánh `dev`, 206352633fcf709c77c856fd1c48a4bc4d498256 (2026-10-26)
- openairinterface5g: nhánh `develop`, cfee4c20b45ac1cf6d455d3f01bb3e00200438b0 (2026-10-23)
- Submodule OAI `openair2/E2AP/flexric`: ghim 18c3325091ad6890a706ebb2bba38d3c0fb741e5,
  CHƯA init; commit này là tổ tiên của flexric HEAD, chênh 9 commit.

## Kết quả chính bước 0 (theo doc)
- Phiên bản: OAI E2 agent hỗ trợ E2AP v1.01/v2.03/v3.01 x KPM v2.03/v3.00 (mặc định E2AP v2.03 + KPM v2.03);
  FlexRIC hỗ trợ thêm KPM v2.01 (OAI không). RC v1.03 cả hai. FlexRIC thêm CCC v6.00 (OAI E2AP doc không nêu CCC).
- Bắt buộc: OAI và FlexRIC build CÙNG E2AP_VERSION và KPM_VERSION.
- OAI build E2: `./build_oai --gNB --nrUE --build-e2 ... --ninja` hoặc cmake `-DE2_AGENT=ON`.
- FlexRIC: `cmake .. && make -j8` rồi `sudo make install` (SM -> /usr/local/lib/flexric).
- Mâu thuẫn chưa giải quyết (cần người dùng chọn):
  1. FlexRIC doc: gcc-13 (10/12 tương thích), chỉ hướng dẫn apt; máy có gcc 15.3.1.
  2. FlexRIC doc chỉ nêu Ubuntu và CentOS Stream; không có Fedora.
  3. OAI: Supported_Hardware_Operating_System.md ghi Fedora 43/44; system_requirements.md chỉ ghi Fedora 44.
  4. Dùng flexric độc lập (HEAD dev) hay submodule ghim 18c3325 — doc cho phép cả hai (Case 1).
  5. FlexRIC README yêu cầu python3.10-dev (apt); máy có Python 3.14.

## Kết quả bước 1 (2026-10-28 00:09, chỉ đọc)
- Phụ thuộc bắt buộc FlexRIC + OAI (Fedora): ĐÃ CÀI ĐỦ (gcc, gcc-c++, make, automake, libtool, cmake 3.31.11
  [có ccmake], ninja-build, pkgconf, git, readline-devel, libconfig-devel, lksctp-tools(-devel), openssl(-devel),
  zlib-ng-compat-devel [provides zlib-devel], vim-common, yaml-cpp-devel, patch, pcre2-devel, swig 4.3.1,
  python3-devel 3.14.7, libuuid-devel, libxml2-devel).
- Chưa cài: cmake-gui, xxd (gói riêng; vim-common đã có /usr/bin/xxd), libcurl-devel, python3.10-devel (repo có),
  doxygen, xforms/xforms-devel, pcre-devel, libssh-devel (tùy chọn). Không có gói gcc13 trên Fedora 43.
- FlexRIC Python/SWIG: tùy chọn `XAPP_MULTILANGUAGE` (mặc định OFF, CMakeLists.txt:145).
- build_oai: KHÔNG có tùy chọn -j riêng; mặc định `BUILD_TOOL_OPT="-j$(nproc)"`, `--build-tool-opt` chỉ NỐI thêm.
- Bản cũ (chưa xóa): ~/flexric (486M, beabdd07, 10 file bẩn), ~/oai-flexric-deployment (5.2G; chứa
  phase3_cqi_scale_audit ~2.2G CSV + results/ 30M), ~/5G-Source-Development (flexric 338M, OAI 1.5G),
  ~/oai-mac-ai-scheduler 500M, ~/OAI-Network-Slicing 6.7M (19 bẩn), ~/oai-anomaly-detection 31M,
  ~/ns-O-RAN-flexric 2.6G, ~/oai-cn5g 44K.
- Cài hệ thống cũ: /usr/local/lib/flexric có 8 SM .so (24/10, gồm slice/tc), /usr/local/etc/flexric/flexric.conf,
  /usr/local/bin/asn1c. Sẽ bị đè khi `sudo make install` FlexRIC mới.

## Kết quả bước 2 (2026-10-28 00:15, chỉ copy)
- ~/archive_old (2.2G): status/patch cho home_flexric (+untracked.tgz 9 file), 5gsd_flexric, 5gsd_openairinterface5g
  (tên có tiền tố để tránh trùng "flexric"); untracked của 2 repo 5gsd rỗng -> không tạo tgz.
- Lưu ý: 5gsd_openairinterface5g có submodule openair2/E2AP/flexric bị sửa; `git diff` chỉ ghi đổi commit
  submodule, không ghi nội dung bên trong submodule.
- Dữ liệu: rsync ~/oai-flexric-deployment/phase3_cqi_scale_audit (2.2G, chứa phase3_4/results 30M)
  -> ~/archive_old/oai-flexric-deployment/; diff -rq rỗng (khớp).
- FACTS.md, PROGRESS.md, SHA256SUMS, HANDOFF*.md trong ~/oai-flexric-deployment: KHÔNG TỒN TẠI.
- flexric.conf.old + usr_local_lib_flexric_ls.txt đã lưu.
- Ngoài phạm vi: lỡ tạo /tmp/.x_dirs_unused (133 B, vô hại), chưa xóa — chờ người dùng.

## Kết quả bước 3 (mục 1–3) + 3b (2026-10-28 00:18, chỉ copy, CHƯA XÓA)
- Submodule 5GSD OAI openair2/E2AP/flexric: đã init, sạch (patch 0 dòng, @ef6d722f).
- ~/archive_old/oai-flexric-deployment-rest: 14 file cấp 1 + phase1_cqi_audit, phase2_channel_experiment,
  phase3_recovery; cmp/diff -rq đều khớp, không lỗi quyền.
- oaifd OAI (@7f62707380): dirty CMakeLists.txt, cmake_targets/macros.cmake, cmake_targets/tools/build_helper
  -> oaifd_oai_dirty.patch (81 dòng); untracked rỗng.
- KHÔNG sao lưu (theo lệnh): oai_eval_readonly (849M, 2 repo sạch), openairinterface5g (mã nguồn; chỉ lưu patch).
- ~/archive_old: 2.2G.
## Kết quả bước 3 (Hoàn tất mục 4 & 5 - 2026-10-28 00:23)
- Người dùng xác nhận: "XAC NHAN XOA".
- Đã chạy xóa an toàn (không sudo, không wildcard):
  `rm -rf /home/henry/flexric /home/henry/oai-flexric-deployment /home/henry/5G-Source-Development /tmp/.x_dirs_unused`
- Kiểm tra lại: Cả 4 mục đều trả về "No such file or directory" (đã xóa sạch).
- Dung lượng ổ cứng /home: từ 36G khả dụng tăng lên 39G khả dụng (Used giảm từ 57G xuống 54G).
- Toàn bộ bản sao lưu (patch, untracked, dữ liệu audit/experiment, config cũ) được bảo toàn nguyên vẹn trong `~/archive_old`.

## Kết quả bước 4 (2026-10-28 00:27, kiểm tra mạng/dnf và gói cần thiết)
- Mạng: ping 8.8.8.8 OK (0% loss, ~30ms), ping mirrors.fedoraproject.org OK (0% loss, ~73ms), curl https://github.com HTTP/2 200 OK.
- dnf: `timeout 60 dnf --refresh ... repoquery` bị chặn / treo do prompt tương tác gpg key Tailscale ("Is this ok [y/N]:") -> DNF ONLINE LỖI (khi chạy không có -y / non-interactive).
- Phân tích điều kiện gói:
  * `libcurl-devel` (hoặc libcurl4-openssl-dev): chỉ được gọi trong `check_install_bladerf_driver`, kích hoạt khi chạy `./build_oai` với cờ `-w BLADERF` hoặc `--hardware BLADERF`. Không cần cho RFsim / USRP.
  * `uuid-dev` / `libxml2-dev`: chỉ được gọi trong `install_lttng_deps` khi chạy `./build_oai` với cờ `--enable-LTTNG` (và script báo LTTng chỉ hỗ trợ Ubuntu). Không cần cho build thông thường.
  * `find_package` / `pkg_check_modules` trong CMakeLists.txt gốc:
    + OAI: CUDA, CUDAToolkit, hip, Git, libconfig (REQUIRED), libcap, GTest, benchmark.
    + FlexRIC: Không có dòng `find_package` hay `pkg_check_modules` nào trong CMakeLists.txt gốc (chỉ có trong sub-module ccc_sm: nlohmann_json).
- Tài nguyên: gcc 15.3.1, RAM 15Gi (available 7.3Gi), Swap zram 8Gi (used 3.5Gi, free 4.5Gi).

## Kết quả bước 5 (2026-10-28 00:32, cấu hình FlexRIC)
- Trạng thái git flexric: sạch (git status rỗng).
- Nhánh ghim: Đã tạo và switch sang nhánh `pin-18c3325` tại commit `18c3325091ad6890a706ebb2bba38d3c0fb741e5` (Merge remote-tracking branch 'origin/new-v3-release' into dev) - khớp chính xác với submodule mà OAI develop ghim.
- Cấu hình cmake mặc định (không truyền cờ): THÀNH CÔNG (exit code 0).
- Các giá trị mặc định thực tế qua cmake:
  * `E2AP_VERSION`: `E2AP_V2` (tương ứng E2AP v2.03)
  * `KPM_VERSION`: `KPM_V2_03` (tương ứng E2SM-KPM v2.03)
  * `E2AP_ENCODING`: `ASN`
  * `SM_ENCODING_KPM`: `ASN`
  * `SM_ENCODING_RC`: `ASN`
  * `XAPP_MULTILANGUAGE`: `OFF`
  * `CMAKE_INSTALL_PREFIX`: `/usr/local` (install prefix path: `/usr/local/flexric`)
  * `CMAKE_BUILD_TYPE`: `Debug`

## Kết quả bước 6 (2026-10-28 00:45, build FlexRIC không lỗi)
- Nhánh build: `pin-18c3325`. Tài nguyên RAM trước build: available 6.5Gi (đạt >= 4Gi).
- Thời gian build (`make -j8`): real 1m17.865s, user 4m47.297s, sys 1m40.546s. Thành công 100%.
- Kiểm tra build.log:
  * warning: 47 (chủ yếu là warning link executable stack do assembly GNU-stack)
  * error thực tế trong compile: 0 (chuỗi "error" xuất hiện 1 lần do tên file nguồn/type `ErrorIndication`)
  * Đầy đủ binary và Service Models .so:
    - nearRT-RIC: `./examples/ric/nearRT-RIC`
    - Emulators: `emu_agent_enb`, `emu_agent_gnb`, `emu_agent_gnb_cu`, `emu_agent_gnb_du`
    - SMs: `libccc_sm.so`, `libgtp_sm.so`, `libkpm_sm.so`, `libmac_sm.so`, `libpdcp_sm.so`, `librc_sm.so`, `librlc_sm.so`, `libslice_sm.so`, `libtc_sm.so`
    - Monitor xApps: `xapp_kpm_moni`, `xapp_rc_moni`, `xapp_gtp_mac_rlc_pdcp_moni`
- Khảo sát đường dẫn cấu hình SM (sm_dir):
  * FlexRIC: Mặc định hardcode trong `src/util/conf_file.c:25` là `/usr/local/lib/flexric/`, cho phép ghi đè qua tham số dòng lệnh `-p <path>`.
  * OAI RAN: Cấu hình qua file config khối `e2_agent = { sm_dir = "/usr/local/lib/flexric/"; }` hoặc cờ CLI `--e2_agent.sm_dir`.
  * Kết luận: Nếu cài bằng `sudo make install`, SM sẽ vào `/usr/local/lib/flexric/`. Nếu không dùng sudo, hoàn toàn có thể trỏ cả FlexRIC (`-p`) và OAI (`--e2_agent.sm_dir`) về trực tiếp thư mục build hoặc một thư mục người dùng.

## Kết quả bước 7 (2026-10-28 00:51, kiểm tra FlexRIC đã cài + khảo sát OAI E2_AGENT)
- Xác nhận cài đặt FlexRIC:
  * Fedora cài SM vào `/usr/local/lib64/flexric/` (9 file `lib*_sm.so`, timestamp 2026-10-28 00:48).
  * Symlink `/usr/local/lib/flexric -> /usr/local/lib64/flexric` trỏ chính xác.
  * Bản cũ đã dời an toàn vào `/usr/local/lib/flexric.old-20261028/`.
  * Thư mục cấu hình `/usr/local/etc/flexric/flexric.conf` tồn tại. Thư mục `/usr/local/bin` không cài binary FlexRIC nào (RỖNG đối với filter nearRT/xapp/emu_agent).
  * So khớp `cmp`: Toàn bộ 9 SM `.so` cài đặt khớp byte 100% với bản build trong `flexric/build/src/sm/`. Không có file thừa.
  * Git repo `flexric`: Nhánh `pin-18c3325`, `git status --short` rỗng, thư mục `build/` được ignore bởi `.gitignore:4`.
- Khảo sát OAI dùng E2:
  * **Bắt buộc submodule**: Theo `openair2/E2AP/CMakeLists.txt:4-14`, OAI **BẮT BUỘC** phải có thư mục mã nguồn submodule `openair2/E2AP/flexric/CMakeLists.txt`. Nếu chưa có, CMake sẽ tự động chạy `git submodule init && git submodule update`, và nếu vẫn không có sẽ `message(FATAL_ERROR "The submodules for E2 agent were not downloaded!")`. OAI compile trực tiếp các file C nguồn trong `flexric/src/` chứ không link thư viện FlexRIC hệ thống cài ngoài.
  * **SM_DIR_PATH trong FlexRIC**: Định nghĩa tại `flexric/CMakeLists.txt:244` (`add_definitions(-DSERVICE_MODEL_DIR_PATH="${SM_DIR_PATH}/")`). Biến `SM_DIR_PATH` không được khởi tạo mặc định trong file (để trống thành `"/"`), không phụ thuộc `CMAKE_INSTALL_LIBDIR`.
  * **Cấu hình gNB rfsim có E2**: File `openairinterface5g/ci-scripts/conf_files/gnb.sa.band78.106prb.rfsim.flexric.conf` (dòng 234-238) có cấu hình sẵn `sm_dir = "/usr/local/lib/flexric/"` (khớp hoàn toàn với symlink).
  * **Docker / CN5G**:
    - `NR_SA_Tutorial_OAI_CN5G.md`: Mục "2.1 OAI CN5G pre-requisites", yêu cầu cài Docker CE, docker-compose-plugin và thêm user vào group docker.
    - Docker trên hệ thống: Docker version 29.8.1, service đang `active`, user hiện tại đã thuộc group `docker`.

## Kết quả bước 8 (2026-10-28 00:55, init submodule E2 + cấu hình OAI thành công)
- Khảo sát asn1c:
  * OAI tìm asn1c qua `find_program(ASN1C_EXEC_PATH asn1c HINTS /opt/asn1c/bin)` (`CMakeLists.txt:85`).
  * Hệ thống đã có `/opt/asn1c/bin/asn1c` (v0.9.29 - bản fork mouse07410 được vá đầy đủ các cờ `-gen-APER`, `-no-gen-UPER`, `-no-gen-JER`, `-no-gen-BER`, `-no-gen-OER`).
  * Hàm `install_asn1c_from_source` trong `build_helper:477` clone `mouse07410/asn1c` và configure `--prefix /opt/asn1c/`.
- Init submodule:
  * Submodule `openair2/E2AP/flexric` đã được clone và checkout đúng commit `18c3325091ad6890a706ebb2bba38d3c0fb741e5` (v3.0.0).
  * `git status --short` trong submodule hoàn toàn sạch.
- Cấu hình OAI CMake:
  * Chạy `cmake .. -GNinja -DE2_AGENT=ON` thành công 100% (Configuring done 3.6s, Generating done 4.4s).
  * asn1c `/opt/asn1c/bin/asn1c` pass toàn bộ các cờ kiểm tra APER/UPER/JER/BER/OER.
- So sánh phiên bản (KHỚP HOÀN TOÀN):
  * OAI cache: `E2AP_VERSION:STRING=E2AP_V2`, `KPM_VERSION:STRING=KPM_V2_03`
  * FlexRIC build: `E2AP_VERSION=E2AP_V2`, `KPM_VERSION=KPM_V2_03`
  * Kết luận: **KHỚP** hoàn toàn giữa OAI E2 Agent và FlexRIC.
- Trạng thái repo OAI:
  * `git status --short` ở gốc OAI sạch hoàn toàn (rỗng).
  * Thư mục `build/` được bỏ qua bởi `.gitignore:10:build*`.

## Kết quả bước 9 (2026-10-28 01:01, build OAI gNB + nrUE + E2 agent + rfsimulator)
- Danh sách target đã xác thực và build:
  `nr-softmodem nr-cuup nr-uesoftmodem params_libconfig rfsimulator coding dfts params_yaml vrtsim rf_emulator ldpc`
- Tiến trình build:
  * Lệnh thực thi: `ninja -j6` (12.909 targets).
  * Thời gian hoàn thành: real 3m44.342s, user 18m50.657s, sys 4m9.342s.
  * Thống kê log: `warning:` 2 (chỉ là warning link executable stack đối với conf_file.c.o), `error:` 0.
- Vị trí và kích thước file nhị phân & thư viện:
  * `nr-softmodem` (gNB, tích hợp E2 agent): 128 MB (`openairinterface5g/build/nr-softmodem`)
  * `nr-uesoftmodem` (nrUE): 44 MB (`openairinterface5g/build/nr-uesoftmodem`)
  * `nr-cuup`: 28 MB (`openairinterface5g/build/nr-cuup`)
  * Thư viện chia sẻ sinh ra đầy đủ: `librfsimulator.so`, `libparams_libconfig.so`, `libldpc.so`, `libldpc_orig.so`, `libcoding.so`, `libparams_yaml.so`, `libvrtsim.so`, `librf_emulator.so`.
- Kiểm tra liên kết động `ldd`:
  * Cả `nr-softmodem` và `nr-uesoftmodem` đều đầy đủ thư viện liên kết, không có thư viện nào báo "not found".
- Trạng thái git OAI: `git status --short` hoàn toàn sạch (rỗng).
- Tài nguyên hệ thống sau build: RAM available 9.2Gi, Swap trống 6.0Gi, ổ cứng /home trống 39G.

## Kết quả bước 10 (2026-10-28 01:06, khảo sát CN5G + multi-slice + nhãn slice qua E2)
- Cách chạy OAI CN5G:
  * Doc `doc/NR_SA_Tutorial_OAI_CN5G.md` yêu cầu lấy thư mục `doc/tutorial_resources/oai-cn5g`. Thư mục này ĐÃ CÓ SẴN tại chỗ trong cây mã nguồn OAI: `openairinterface5g/doc/tutorial_resources/oai-cn5g/`.
  * Khởi động: `docker compose up -d` ; Dừng: `docker compose down`.
  * Các image CN5G `oaisoftwarealliance/oai-*:develop` và `mysql:8.0` ĐÃ CÓ SẴN trên máy (đã từng chạy 2 ngày trước, hiện container đang ở trạng thái Exited).
  * Host network: `net.ipv4.ip_forward = 1` đã bật sẵn, bridge `demo-oai` (192.168.70.129/26) đã tồn tại.
- Cấu hình nhiều slice (S-NSSAI / 5QI):
  * gNB: `ci-scripts/conf_files/gnb.sa.band78.106prb.rfsim.flexric.conf` hiện chỉ có 1 slice: `snssaiList = ({ sst = 1; })`. Cần mở rộng `snssaiList = ({ sst = 1; sd = 0xffffff; }, { sst = 2; sd = 0x112233; }, ...)`.
  * nrUE: Cấu hình `uicc0 = { pdu_sessions = ({ dnn = "oai"; nssai_sst = 1; nssai_sd = 0xffffff; }); }` (được đọc qua `openair3/UICC/pdu_session.c`). Chạy đa UE dùng network namespaces (`multi-ue.sh`) hoặc Docker với IMSI khác nhau.
  * CN5G: Cần cấu hình khai báo slice ở AMF/SMF/UPF trong `conf/config.yaml` và các bản ghi thuê bao trong bảng `SessionManagementSubscriptionData` của database `oai_db.sql`.
- Nhãn slice qua E2 (Dataset):
  * **KHÔNG CÓ TRỰC TIẾP** nhãn S-NSSAI (SST/SD) hay 5QI trong các Custom SM L2/L3 (MAC, RLC, PDCP).
  * Các trường định danh có sẵn:
    + MAC / RLC / PDCP: xuất `rnti` (Radio Network Temporary Identifier).
    + GTP: xuất `rnti`, `teidgnb`, `teidupf`, và `qfi` (QoS Flow Indicator).
    + KPM (O-RAN): lọc indication theo điều kiện S-NSSAI (`nssai_matches`), xuất các metric TS 28.552 (DRB.UEThpDl/Ul, RRU.PrbTotDl/Ul, CARR.PDSCHMCSDist...) gắn kèm UE ID (`rrc_ue_id` / `rnti`).
  * Ánh xạ slice: Dùng `rnti` (từ MAC/RLC/PDCP) liên kết với `qfi`/`teid` (từ GTP) hoặc dùng KPM condition-based subscription theo từng S-NSSAI để gán nhãn slice cho mẫu dữ liệu.
  * xApp monitor (`xapp_gtp_mac_rlc_pdcp_moni`, `xapp_kpm_moni`): ghi dữ liệu ra terminal stdout và SQLite database (`MAC_UE`, `RLC_bearer`, `PDCP_bearer`, `GTP_NGUT`, `KPM_MeasRecord`).

## Kết quả bước 11 (2026-10-28 01:29, kiểm chứng nhãn slice + chuẩn bị cấu hình CN5G 3 slice)
- Tóm tắt Pha A (Khảo sát & Kiểm chứng):
  * Docker CN5G cũ: SMF thoát exit code 139 do unhandled boost exception khi đóng socket HTTP2 lúc nhận SIGTERM (signal 15), không phải lỗi cấu hình.
  * KPM & S-NSSAI:
    + `capture_sst_sd`: bắt tùy ý `(sst, sd)` từ test condition value do xApp gửi, không giới hạn ở (1, 0xffffff).
    + `nssai_matches`: nếu `sd` không khai báo hoặc `NULL` thì mặc định so khớp với `0xffffff`.
    + UE thuộc slice 2, 3 được KPM lọc và báo cáo bình thường khi xApp đăng ký điều kiện tương ứng.
    + Nguồn lấy S-NSSAI: CU lấy từ `ue->pduSessions`, DU/Monolithic lấy từ MAC `sched_ctrl->lc_config[l]->nssai`.
  * Giao diện gNB & E2: `near_ric_ip_addr` trong conf gNB mẫu trỏ tới `192.168.70.150`, trong khi `flexric.conf` nearRT-RIC mặc định lắng nghe tại `127.0.0.1` (cần đồng bộ khi chạy).
  * Ánh xạ RNTI -> Slice:
    + Custom SM MAC/RLC/PDCP chỉ có `rnti`, không có S-NSSAI hay 5QI.
    + GTP SM xuất `(rnti, teidupf, qfi)`.
    + Default MAC scheduler không đổi logic lập lịch theo 5QI/QFI.
    + Ánh xạ slice khả thi qua: (1) KPM Style 4 condition-based subscription theo từng S-NSSAI; (2) GTP SM `teidupf`/`qfi` khớp với PDU session log/config của SMF/UPF; (3) RC SM "UE ID" aperiodic subscription.
  * Mẫu multi-slice: tìm thấy mẫu 3 slice chuẩn tại `openairinterface5g/ci-scripts/yaml_files/5g_rfsimulator_e1/mini_nonrf_config_3slices.yaml`.
- Cổng A: ĐẠT toàn bộ điều kiện -> Chuyển sang Pha B.
- Pha B (Chuẩn bị cấu hình độc lập tại `~/thesis_final_one/cn5g`):
  * Thư mục mới: `~/thesis_final_one/cn5g` đã được sao chép từ `tutorial_resources/oai-cn5g`.
  * Cấu hình 3 slice:
    | Slice | SST | SD | 5QI | IMSI / SUPI | IP PDU Session | DNN |
    | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
    | eMBB | 1 | FFFFFF | 9 | 001010000000001, 001010000000002 | 10.0.0.2, 10.0.0.3 | oai |
    | URLLC | 2 | FFFFFF | 7 | 001010000000003, 001010000000004 | 10.0.0.4, 10.0.0.5 | oai |
    | mMTC | 3 | FFFFFF | 8 | 001010000000005, 001010000000006 | 10.0.0.6, 10.0.0.7 | oai |
  * Đã sửa `~/thesis_final_one/cn5g/conf/config.yaml`: thêm 3 slice vào `snssais`, AMF `plmn_support_list`, SMF `sNssaiSmfInfoList` + `local_subscription_infos` (5QI 9/7/8, session_ambr 10Gbps), UPF `sNssaiUpfInfoList`.
  * Đã sửa `~/thesis_final_one/cn5g/database/oai_db.sql`: 6 IMSI trong `AuthenticationSubscription` (key/opc mẫu `fec86...`/`C4244...`), 6 IMSI trong `AccessAndMobilitySubscriptionData` (mặc định cho phép cả 3 slice), 6 IMSI trong `SessionManagementSubscriptionData` (mỗi IMSI 1 slice tương ứng theo bảng thiết kế).
  * Kiểm tra cú pháp: `YAML OK` (python yaml parser) và `COMPOSE OK` (`docker compose config -q`).
  * Toàn bộ repo gốc `openairinterface5g`, `flexric` và `~/oai-cn5g` cũ giữ nguyên 100%.

## Kết quả bước 12 (2026-10-28 01:38, sửa cấu hình CN5G 3 slice + kiểm tra tĩnh compose/images)
- Sao lưu cấu hình bước 11:
  * `~/thesis_final_one/cn5g/conf/config.yaml.step11`
  * `~/thesis_final_one/cn5g/database/oai_db.sql.step11`
- Chuẩn hóa YAML `conf/config.yaml`:
  * Xóa 3 dòng `sd: "FFFFFF"` trong khối `snssais`, chỉ giữ lại `sst: 1`, `sst: 2`, `sst: 3` (đồng nhất với mẫu CI OAI `mini_nonrf_config_3slices.yaml`).
  * Kiểm tra cú pháp YAML: `YAML OK`.
- Xử lý bảng `AccessAndMobilitySubscriptionData` trong `database/oai_db.sql`:
  * Tìm kiếm trong `~/oai-cn5g/database` và `~/OAI-Network-Slicing`: không có mẫu INSERT nào vào bảng này (bảng để rỗng trong mọi tutorial đã chạy thành công).
  * Thực hiện theo quy tắc: XÓA 6 dòng INSERT tạm đã thêm ở bước 11, đưa bảng về trạng thái rỗng nguyên bản để UDM áp dụng chính sách mặc định từ `config.yaml`.
  * Xác nhận `SessionManagementSubscriptionData` và `AuthenticationSubscription` vẫn giữ đủ 6 IMSI cho 3 slice (`grep -c` trả về 12).
- Kiểm tra tĩnh Docker Compose (`docker compose config`):
  * Cú pháp Compose hợp lệ (dịch vụ gồm: `mysql`, `oai-nrf`, `oai-udr`, `oai-udm`, `oai-ausf`, `oai-amf`, `oai-smf`, `oai-upf`, `oai-ext-dn`, `ims`).
  * Khảo sát Image: Compose yêu cầu tag `:v2.2.1` / `:latest` / `mysql:9.6`, trong khi host hiện có tag `:develop` / `trf-gen-cn5g:jammy` / `mysql:8.0`.
  * Trùng tên container: 9 container cũ (`oai-*`, `mysql`) đang ở trạng thái Exited và trùng tên 100% với compose mới.
  * Cờ SELinux: File compose gốc tutorial thiếu cờ `:z` trên volume mount (khác với `~/oai-cn5g/docker-compose.yaml` đã có `:z` cho Fedora).
- Kết luận: **SẴN SÀNG CHẠY CN5G: KHÔNG** (cần gỡ container cũ, cập nhật tag image hoặc pull image mới, và bổ sung cờ `:z` cho SELinux).

## Kết quả bước 13 (2026-10-28 01:49, xác minh CN5G 3 slice + chuẩn bị run/)
- Xác minh trạng thái CN5G:
  * Toàn bộ 10 container trong `~/thesis_final_one/cn5g/docker-compose.yaml` đang chạy `Up (healthy)` (ims, mysql, oai-nrf, oai-udr, oai-udm, oai-ausf, oai-amf, oai-smf, oai-upf, oai-ext-dn).
  * Không có lỗi nghiêm trọng trong log các NFs; NFs đăng ký và cập nhật heartbeat thành công lên NRF.
  * AMF/SMF/UPF đã nạp thành công 3 slice `SST 1, 2, 3` (kèm `sd: FFFFFF` ngầm định).
- Xác minh dữ liệu MySQL:
  * Cả 6 IMSI đều đã có mặt với đúng 3 slice, 5QI và IP tĩnh theo thiết kế:
    + `001010000000001` & `001010000000002`: SST=1 (eMBB), 5QI=9, IP `10.0.0.2` & `10.0.0.3`
    + `001010000000003` & `001010000000004`: SST=2 (URLLC), 5QI=7, IP `10.0.0.4` & `10.0.0.5`
    + `001010000000005` & `001010000000006`: SST=3 (mMTC), 5QI=8, IP `10.0.0.6` & `10.0.0.7`
  * `AuthenticationSubscription`: đủ 6 IMSI. `AccessAndMobilitySubscriptionData`: 0 bản ghi (để rỗng theo thiết kế).
- Xác minh mạng host & kết nối:
  * Bridge CN5G: `oai-cn5g` có IP `192.168.70.129/26` -> **`HOST_IP = 192.168.70.129`**.
  * Ping kiểm tra: tới AMF (`192.168.70.132`) và UPF (`192.168.70.134`) đạt 0% packet loss (RTT ~0.13-0.17 ms).
  * `net.ipv4.ip_forward = 1`.
- Cổng A: ĐẠT toàn bộ điều kiện -> Chuyển sang Pha B.
- Chuẩn bị thư mục chạy `~/thesis_final_one/run`:
  * `run/gnb.conf`: cấu hình 3 slice `snssaiList = ({ sst = 1; }, { sst = 2; }, { sst = 3; })`, gán IP giao diện NG AMF/UPF về `HOST_IP` (`192.168.70.129`), trỏ E2 agent tới `127.0.0.1`.
  * `run/ue_base.conf`: cấu hình UE sạch không satellite channel model `@include` hay `position0`.
  * `run/start_ric.sh`: script khởi chạy nearRT-RIC với `/usr/local/etc/flexric/flexric.conf`.
  * `run/start_gnb.sh`: script khởi chạy `nr-softmodem` gNB rfsim kèm E2 agent, ghi log ra `run/logs/gnb.log`.
  * `run/ue_commands.md`: bảng phân bổ tham số và lệnh chi tiết khởi tạo namespace và chạy 6 UE rfsimulator qua 3 slice.
  * Cả 2 script đã được `chmod +x` và kiểm tra cú pháp `bash -n` thành công. Chưa chạy bất kỳ tiến trình RAN nào.

## Kết quả bước 15 (2026-10-28 09:55, cầu định danh UE trong E2 + kiểm chứng counter + đọc xApp)
- Bảng định danh UE trong E2 Service Models:
  | SM | Tên trường ID | Loại giá trị | Nguồn (file:dòng) |
  | :--- | :--- | :--- | :--- |
  | MAC | `rnti` | C-RNTI (MAC UE context) | `ran_func_mac.c:58` |
  | RLC | `rnti` | C-RNTI (MAC UE info) | `ran_func_rlc.c:131` |
  | PDCP | `rnti` | `rrc_ue_id` (CU UE ID / RRC UE ID) | `ran_func_pdcp.c:47, 85` |
  | GTP | `rnti`, `teidupf`, `teidgnb`, `qfi` | `rnti` = `rrc_ue_id`; TEID từ PDU session | `ran_func_gtp.c:49-51` |
  | KPM | `ue_id` (amf_ue_ngap_id), `ran_ue_id` | `ran_ue_id` = `rrc_ue_id` | `ran_e2sm_ue_id.c:38`, `ran_func_kpm.c:297` |
  | RC | `ue_id` (amf_ue_ngap_id), `ran_ue_id` | `ran_ue_id` = `rrc_ue_id` | `ran_func_rc.c:815`, `ran_e2sm_ue_id.c:38` |
  * Khả năng nối chuỗi định danh:
    + Cầu nối `PDCP/GTP (rrc_ue_id) -> SMF (teidupf)`: Khả thi 100% trực tiếp trong E2 nhờ GTP SM xuất cả `rnti` (= `rrc_ue_id`) và `teidupf` (khớp chính xác UL F-TEID của Core SMF).
    + Cầu nối `MAC/RLC (C-RNTI) -> PDCP/GTP (rrc_ue_id)`: Không có bản tin E2 nào chứa đồng thời cả hai ID; liên kết được thiết lập qua gNB context/log (`gnb.log:1898`: `CU UE ID 1 DU UE ID 48354 (rnti: bce2)` và `gnb.log:1957`: `UE RNTI bce2 CU-UE-ID 1`).
- Kiểm chứng counter DB smoke (`smoke_5qi8_teidupf2.db`):
  * BSR: 94.645 dòng, 8 dòng = 4294967295 (0.01%). Giá trị bsr còn lại mang đặc trưng underflow (-1, -20, v.v. cast sang uint32); khi lọc các giá trị dưới 1M, BSR phản ánh chính xác kích thước đệm ping (~1.446 bytes).
  * Delta 10 giây (giây 20-30): RLC `txsdu_bytes` và `rxsdu_bytes` tăng đều đúng 5.160 byte/s; PDCP `txpdu_bytes` và `rxpdu_bytes` tăng đúng 5.160 byte/s, khớp hoàn hảo với lưu lượng ping 5 gói/s * 1.032 byte/gói.
  * Đơn vị các cột:
    + RLC `txsdu_bytes`, `rxsdu_bytes`, `txpdu_bytes`, `rxpdu_bytes`: BYTE (SDU/PDU byte counter).
    + PDCP `txpdu_bytes`, `rxpdu_bytes`: BYTE (PDU byte counter).
    + MAC `dl_aggr_tbs`, `ul_aggr_tbs`: BYTE (Transport Block Size tích lũy).
    + MAC `dl_aggr_sdus`, `ul_aggr_sdus`: COUNT/GÓI (số SDU tích lũy).
    + MAC `dl_aggr_prb`, `ul_aggr_prb`: COUNT (số Physical Resource Blocks cấp phát).
  * Trạng thái biến thiên: RLC có 15/42 cột biến thiên, PDCP có 11/25 cột biến thiên; các trường node, PLMN, RNTI, cell id giữ nguyên hằng số.
- Đọc source FlexRIC xApp:
  * Chu kỳ báo cáo custom SM: hỗ trợ các chuỗi `"1_ms"`, `"2_ms"`, `"5_ms"`, `"10_ms"`. Chu kỳ nhỏ nhất là 1 ms, lớn nhất là 10 ms.
  * Cấu hình DB: xApp hỗ trợ tham số dòng lệnh `-d <DB_DIR>` và `-n <DB_NAME>`. Tên mặc định tạo bởi `e42_xapp.c` là `xapp_db_<timestamp>` trong thư mục cấu hình hoặc `/tmp/`.
  * KPM Style 4: Hỗ trợ lọc theo S-NSSAI thông qua `filter_predicate(S_NSSAI_TEST_COND_TYPE, EQUAL_TEST_COND, sst)`. Khai báo 3 subscription độc lập cho 3 slice (SST 1, 2, 3) là hoàn toàn khả thi qua API E2 hiện hữu.
  * Cấu trúc xApp C riêng: Gồm luồng nhận 4 custom SM chu kỳ 10 ms + KPM chu kỳ 100 ms, tra bảng map `teidupf`/`rrc_ue_id` sang nhãn slice và ghi file CSV. Ước lượng ~2.460 dòng/giây cho 6 UE (~300 KB/s băng thông I/O).

## Bước tiếp theo
- Chờ lệnh người dùng.




## Kết quả bước 17 (2026-10-28, 2 xApp biến thể + script ghép dataset)

### A. Hai xApp biến thể (nhánh `thesis-xapp` của repo `flexric`)

**Commit**: `5c3aa732` trên nhánh `thesis-xapp` (tạo từ `pin-18c3325 / v3.0.0`)

| File | Mô tả |
|---|---|
| `examples/xApp/c/monitor/xapp_kpm_sst.c` | Biến thể KPM: lọc theo S-NSSAI Style 4. Env `KPM_SST=1|2|3` (default 1). Env `KPM_PERIOD_MS` (default 1000 ms). |
| `examples/xApp/c/monitor/xapp_gmrp_rate.c` | Biến thể GTP+MAC+RLC+PDCP: chu kỳ cấu hình được. Env `SM_INTERVAL=1_ms|2_ms|5_ms|10_ms` (default `10_ms`). |
| `examples/xApp/c/monitor/CMakeLists.txt` | Thêm target `xapp_kpm_sst` và `xapp_gmrp_rate` (mirror link cùng helper sources như xApp gốc). |

**Cách sử dụng** (sau khi build FlexRIC):
```bash
# SST=2 (URLLC), period 500 ms
KPM_SST=2 KPM_PERIOD_MS=500 ./xapp_kpm_sst -c flexric.conf
# Interval 10 ms
SM_INTERVAL=10_ms ./xapp_gmrp_rate -c flexric.conf
```

### B. Script ghép dataset

| File | Mô tả |
|---|---|
| `run/tools/build_dataset.py` | Merge MAC/RLC/PDCP/GTP SQLite DB + gnb.log + manifest.json → `dataset.csv` + `run_report.txt`. Chỉ dùng stdlib (sqlite3, csv, json, argparse). |

**Kiểm tra cú pháp**: `python3 -m py_compile run/tools/build_dataset.py` → `syntax OK`

**Cách sử dụng**:
```bash
python3 run/tools/build_dataset.py \
  --db-dir   run/data/ \
  --gnb-log  run/logs/gnb.log \
  --manifest run/manifest.json \
  --out-csv  run/data/dataset.csv \
  --out-report run/data/run_report.txt \
  --window-us 1000000
```

### Các ràng buộc chưa thực hiện
- Chưa chạy RAN, CN5G, RIC hay bất kỳ xApp nào.
- `run/manifest.json` chưa tạo (sẽ tạo ở bước trước khi thu thập dataset thực tế).

## Kết quả bước 17b (2026-10-28 10:46 +07, hoàn tất build 2 xApp + xác minh)
- **Nhánh**: `thesis-xapp`, commit `5c3aa732`, git status sạch.
- **Diff & Tunables**:
  - `xapp_kpm_sst.c`: Hỗ trợ biến môi trường `KPM_SST` (1..255) và `KPM_PERIOD_MS` (dòng 32: `static uint64_t g_period_ms = 1000;`, mặc định 1000 ms, khớp 100% giá trị gốc `period_ms = 1000` của `xapp_kpm_moni.c`).
  - `xapp_gmrp_rate.c`: Hỗ trợ biến môi trường `SM_INTERVAL` ("1_ms", "2_ms", "5_ms", "10_ms"; mặc định "10_ms").
- **Build 2 target**: `cmake ..` thành công; `make -j6 xapp_kpm_sst xapp_gmrp_rate` thành công (0 errors).
- **Kiểm tra nhị phân**:
  - `examples/xApp/c/monitor/xapp_kpm_sst`: tồn tại, quyền 755, `ldd` OK (không thiếu thư viện).
  - `examples/xApp/c/monitor/xapp_gmrp_rate`: tồn tại, quyền 755, `ldd` OK (không thiếu thư viện).
  - So sánh `cmp` 9 file SM `.so` trong `build/src/sm/` với `/usr/local/lib/flexric/`: toàn bộ 9 file đều KHỚP byte 100% (`libccc_sm.so`, `libgtp_sm.so`, `libmac_sm.so`, `libpdcp_sm.so`, `librc_sm.so`, `librlc_sm.so`, `libslice_sm.so`, `libtc_sm.so`, `libkpm_sm.so`).
- **Script ghép dataset**: `run/tools/build_dataset.py` (372 dòng), `--help` hiển thị đầy đủ options, cú pháp hợp lệ.
- **Git status**: Sạch (`git status --short` rỗng trên nhánh `thesis-xapp`).

## Kết quả bước 18 (2026-10-28 14:58 +07, viết lại build_dataset.py theo dữ liệu thật & kiểm chứng)
- **File cập nhật**:
  - `run/tools/build_dataset.py`: Đã viết lại hoàn toàn theo dữ liệu thật, hỗ trợ windowing (mặc định 1.0 s), delta counter có kiểm tra reset (<0 -> NaN), chặn BSR int32, trích xuất đặc trưng MAC/RLC/PDCP, dẫn xuất throughput/packet size, khớp nhãn SST từ KPM Style 4 và manifest, phân tách phase `traffic` ([traffic_start+3, traffic_stop-3]) và `edge`.
  - Sao lưu bản cũ thành `run/tools/build_dataset.py.step17`.
- **Kết quả chạy trên 3 run thực tế** (`20261028_115251_sst1_embb`, `20261028_114649_sst2_urllc`, `20261028_115557_sst3_mmtc`):
  - Tổng số cửa sổ (hàng): 213 (mỗi run 71 cửa sổ 1.0 s).
  - Tỉ lệ ghép đủ 3 tầng MAC+RLC+PDCP: 100.0% (213/213 cửa sổ, đạt yêu cầu >= 95%).
  - Số lần counter reset: 0 trên toàn bộ các cột và cả 3 run.
  - Độ khớp nhãn `label_agree` (giữa KPM và manifest): 100.0% (True = 198, False = 0, None = 15 cho các cửa sổ rìa trước khi KPM khởi động).
  - Kiểm sanity lưu lượng PDCP:
    * eMBB (54s traffic): 69,30 MB DL (~10,27 Mbps, lệch +2.56% so với 54s tỷ lệ của 71,6 MB iperf; toàn bộ 70s đạt 74,38 MB, lệch -0.93% so với 71,6 MB iperf).
    * URLLC (54s traffic): 2,67 MB (~396 Kbps cả 2 chiều, khớp iperf 300 Kbps + UDP/IP overhead).
    * mMTC (54s traffic): 3.392 bytes (~64 B/s, khớp ping 1 gói/giây payload 64B).
- **File sinh ra**:
  - `run/data/dataset_v0.csv`: 214 dòng (1 dòng tiêu đề 48 cột + 213 dòng dữ liệu).
  - `run/data/run_report_v0.txt`: Báo cáo chi tiết từng run, bảng trung bình theo profile, và kiểm tra sanity.

## Kết quả bước 19 (2026-10-28 15:13 +07, script đa UE + manifest nhiều UE)
- **Khảo sát multi-ue.sh và rfsimulator chanmod**:
  - `multi-ue.sh` có cờ `-d <num>` để xóa namespace `ue<num>` (`ip link delete v-eth$num`, `ip netns delete ue$num`), nhưng không dọn các quy tắc iptables NAT/FORWARD đã tạo ở `-c`.
  - UE dùng `ue_base.conf` không có khối `channelmod` nên **bắt buộc phải bỏ** cờ `--rfsimulator.[0].options chanmod` để tránh `AssertFatal(channel_list.numelt>0)` gây crash process.
- **Script mới trong `run/tools/`**:
  - `start_ue_ns.sh <N> <SST> <IMSI>`: Tự tạo namespace `ueN` qua `multi-ue.sh -c`, khởi động `nr-uesoftmodem` trong namespace với telnet port `9094+N`, ghi `ueN.start` (epoch UTC), thăm dò tối đa 60s cho đến khi `oaitun_ue1` có IP. Bật tuần tự từng UE.
  - `stop_ue_all.sh`: Dừng toàn bộ tiến trình `nr-uesoftmodem`, dọn dẹp các namespace `ueN` bằng `multi-ue.sh -d` và xóa các veth dư thừa.
  - `capture_multi.sh <duration> <spec...> [--seed <seed>]`: Khởi tạo server iperf3 tương ứng trên `oai-ext-dn` (port 5200+N), khởi động 4 xApp (1 GMRP 10ms + 3 KPM Style-4), sinh lưu lượng iperf3 song song trong từng namespace theo seed ngẫu nhiên (eMBB DL 2-20M, URLLC bidir 100-1000K, mMTC UL 2-40K), lưu `manifest.json` dạng mảng đa phần tử đầy đủ siêu tham số (`rate_kbps`, `pkt_len`, `direction`, `seed`).
- **Cập nhật `build_dataset.py`**:
  - Hỗ trợ `manifest.json` nhiều phần tử (và tương thích ngược với định dạng 1 phần tử cũ).
  - Ánh xạ phần tử manifest sang `cu_ue_id` qua `ue_start_ts` và log `Create UE context`.
  - Thêm 3 cột metadata: `meta_rate_kbps`, `meta_pkt_len`, `meta_direction`.
  - Kiểm tra hồi quy trên 3 run đợt 3: Loại bỏ 3 cột meta, so sánh với `dataset_v0.csv` khớp 100% (diff rỗng).
- **Kiểm cú pháp**: Toàn bộ 3 script bash pass `bash -n`, `build_dataset.py` pass `py_compile`.

## Kết quả bước 20 (2026-10-30 14:15 +07, thêm đặc trưng burstiness 10 ms vào build_dataset.py)
- **Backup**: Đã sao lưu `run/tools/build_dataset.py` thành `run/tools/build_dataset.py.step20`.
- **Cập nhật đặc trưng Burstiness (10 ms PDCP slots)**:
  - Thêm 13 cột mới: `b_std_dl`, `b_std_ul`, `b_cv_dl`, `b_cv_ul`, `b_zero_frac_dl`, `b_zero_frac_ul`, `b_p95_over_mean_dl`, `b_p95_over_mean_ul`, `b_max_slot_dl`, `b_max_slot_ul`, `b_n_active_slots_dl`, `b_n_active_slots_ul`, `b_dt_ok`.
  - Tính toán delta từng khe 10 ms từ `txpdu_bytes` (DL) và `rxpdu_bytes` (UL) của `PDCP_bearer`.
  - Kiểm tra điều kiện đồng bộ thời gian: nếu khoảng cách giữa 2 mẫu liên tiếp lệch quá 20% so với 10 ms (ngoài khoảng [8000, 12000] $\mu\text{s}$), gắn cờ `b_dt_ok = False` cho cửa sổ đó.
- **Xử lý toàn bộ batch 30 run (`batch_20261029_223406`)**:
  - Đã xuất `dataset_v2.csv` vào từng thư mục run (giữ nguyên `dataset.csv` cũ).
  - Số run xử lý: 30 run.
  - Tổng số hàng (cửa sổ UE): 6.570 hàng.
  - Tỉ lệ `b_dt_ok = False`: 153 / 6.570 hàng (2,33%).
- **Kiểm tra hồi quy**:
  - Kiểm tra trên 3 run bất kỳ (`20261029_223523_multi3ue`, `20261029_230206_multi3ue`, `20261029_234451_multi3ue`):
  - Loại bỏ các cột `b_*`, so sánh với `dataset.csv` gốc: pandas `assert_frame_equal` PASS 100%, `diff -u` trả về 0 dòng diff.
- **Bảng trung vị đặc trưng burstiness theo slice (phase = traffic)**:
  - eMBB (SST=1): `cv_dl = 0.0416`, `zero_frac_dl = 0.0`, `p95_over_mean_dl = 1.0392`.
  - URLLC (SST=2): `cv_dl = 0.1190`, `cv_ul = 1.0741`, `zero_frac_ul = 0.48`.
  - mMTC (SST=3): `cv_dl = 0.1419`, `zero_frac_dl = 1.0`, `zero_frac_ul = 0.37`.

## Bước tiếp theo
- Chờ lệnh người dùng.




## Near-RT (2026-11-18 07:42 +07, chi doc)
- Chua co code C dung feature/du doan (KHONG TIM THAY); feature+predict deu o Python (build_dataset.py, slice_clf_v1.joblib).
- Map C-RNTI<->CU UE id: run/tools/build_dataset.py:133-190 (parse gnb.log).
- xApp ctrl: flexric/examples/xApp/c/slice/xapp_slice_cap.c, goi tu run/tools/closed_loop_3ue.sh (env ASSOC_RNTI/ASSOC_SLICE/CAPx).
- Chi tiet: results/near_rt_recon.txt
- RF sang C (2026-11-18 07:46): run/tools/export_rf_c.py sinh run/tools/rf_c/rf_model.h + rf_predict.{c,h}
  (int rf_predict(const float x[33], float prob[3]), C thuan, khong phu thuoc). Kiem tra tuong duong
  (run/tools/test_equiv.py + rf_c/test_equiv.c): 3939 hang, 0 lech nhan, max|dprob|=2.9e-8, ~661 ns/lan -> PASS.
  Luu y: batch_20261031_135310 khong co dataset_v2.csv, dung dataset.csv (fallback tie_count.py). Chi tiet: results/c_rf_equiv.txt

## Near-RT/PREREG_v3 (2026-11-18 07:50 +07, nhap, CHUA CHAY)
- docs/PREREG_v3.md: train bo sung seed 4000-4023 (perm_specs_B + capture_multi_B nhanh v1: URLLC 300 kbps, 100/200/300 B x bidir/dl, 4 run/cell);
  test moi 5000-5017 PLANSET=v2 PERM=1; v2 = RF150 rs=0, GroupKFold(5) theo run; bootstrap run 2000 RandomState(0).
- Mo: run_batch.sh khong goi ban _B; chua co co che ghi governor/Chrome/MemAvailable; payload 80 B khong duoc bo sinh tao.
- Cap nhat (2026-11-18 08:02 +07): Buoc A xong — docs/PREREG_v3.md (v1 la ket qua chinh, v2 la post-hoc remediation; train 4000-4023 10 cell, test 5000-5023 8 cell gom 120/250 B noi suy); seed check -> results/v3_seed_check.out (khong trung).
- Buoc B (2026-11-18 08:04 +07): Da tao `run/tools/perm_specs_v3.py`, `run/tools/capture_multi_v3.sh`, `run/tools/run_batch_v3.sh` (khong sua ban goc/_B); kiem `--plan` (results/v3_plan_train.out, results/v3_plan_test.out), cu phap OK, ghi hash (results/v3_hashes.out + phu luc PREREG_v3.md).
- Run thu seed 9000: DUNG truoc khi chay RAN do `governor=powersave!=performance` (chrome=0, MemAvailable=7202100 kB, loadavg=1.58/1.20/1.31); kiem vi pham gia lap `MIN_MEM_KB=999999999` thoat ma !=0 dung quy tac (`results/v3_smoke.out`). Chua chay batch 4000-4023 / 5000-5023.
- Train v2 (2026-11-18 13:44 +07): TAM DUNG. Da co results/v3_train_inspect.out, results/v3_train_runs.out (30 run 500-529 dataset_v2.csv + 24 run 4000-4023 dataset.csv). Cho nguoi dung chon bo loc dong: v1 that su train bang bo loc train_save.py (phase==traffic & label_agree!=False & b_dt_ok==True, da kiem tai tao trung 150 cay), PREREG muc 4 ghi bo loc tie_count.py (khong tai tao v1). Buoc 3-5 chua lam.
- Train v2 XONG (2026-11-18 13:46 +07): run/tools/train_v2.py -> models/slice_clf_v2.joblib sha256 4d25b7521cd2719f0cd3ff511741e469e22bce4805a160ce4b01268c147ffb45
  (pickle model d3fb8045...468d, chay lai trung). Bo loc train = train_save.py (8646 hang: cu 4749 + moi 3897; doi chieu tie_count 11826).
  GroupKFold(5) chi bao cao: cua so 0.9163, don vi 149/162. PREREG_v3 da sua (lenh test `PERM=1 ./run_batch_v3.sh 24 5000 60`, PLANSET=v1; ERRATUM bo loc). v1 sha256 khong doi. CHUA chay test 5000-5023.
- Dong bang eval_v3.py (2026-11-18 13:57 +07): Da tao `run/tools/eval_v3.py` sha256 `d271d4baf7bc896a61384212ac23cea4504e7231929e3e23adaf080ae39c30f6`.
  Kiem chung tren du lieu cu (results/v3_eval_selftest.out): batch_20261031_135310 ra dung 48/54 (0.8889), batch_20261110_140447 ra dung 49/54 (0.9074), smoke seed 9000 ra 3/3.
  Cap nhat PREREG_v3 muc 5 (bo loc dong danh gia va quy tac classify_db.py) va muc 7 (dong bang eval_v3.py).
  sha256 v1 (`890cfc54...a250f0`) va v2 (`4d25b752...ffb45`) giu nguyen. CHUA chay seed test 5000-5023.
- Cap nhat batch test PREREG_v3 (2026-11-18 15:22 +07): Da cap nhat `docs/PREREG_v3.md` muc 8 ghi nhan batch test seed 5000-5023 (`batch_20261118_135913`, PLANSET=v1, PERM=1) hoan tat 24/24 run OK, khong loai run nao (`results/v3_excluded.txt`: "không có"); run 5017 true=201 (>=150); dieu kien may ca 24 run dat START OK (governor performance, chrome=0, MemAvailable >= 4 GiB) va END OK. `results/v3_batch_test_console.out` va `results/v3_eval_test.out` deu ton tai tren dia. Models v1, v2 sha256 giu nguyen.
- Cap nhat ket qua test PREREG_v3 va ERRATUM eval_v3.py (2026-11-18 15:25 +07):
  + eval_v3.py: sua loi hien thi chuoi "chua_du" tai dong 309, 312 (`results/eval_v3_frozen_d271d4ba.py.bak` luu ban goc; sha256 sau erratum `531fd93a0236bb1b3daf9817ddfb271333ba851f1fc4ab3c65a5f3ac57911c6f` da ghi vao `results/v3_hashes.out`).
  + Ket qua test 5000-5023 (results/v3_eval_test.out, v3_eval_test_detail.csv): v1 dat 59/72 (81.94%), v2 dat 65/72 (90.28%), 2x2 = 59/0/6/7. 6 don vi doi chieu deu thuoc cell 100 B. Cell 120 B ca hai model deu doan nham mMTC (0/6). Don vi "chua_du" duy nhat la seed 5019 mMTC (tinh la SAI).
  + Models v1 (`890cfc54...a250f0`) va v2 (`4d25b752...ffb45`) sha256 giu nguyen tuyet doi.
