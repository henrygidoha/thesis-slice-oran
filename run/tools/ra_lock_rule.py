#!/usr/bin/env python3
"""
PHA 2 - Lock state-aware CAP1 decision rule from Phase 1 sweep table
and write docs/PREREG_ra.md with SHA-256 hashes BEFORE running Phase 3.

SLA:
  - URLLC: p95 RTT <= 35.0 ms and loss == 0% (for states with N2 > 0)
  - eMBB:  throughput >= 5.0 Mbps/UE (checked via mean(embb_min_mbps) >= 5.0 and mean(embb_sum_mbps)/N1 >= 5.0)
Rule:
  - If N2_hat == 0 -> CAP1 = 100
  - Else -> CAP1 = largest level in {15, 35, 60} satisfying SLA on the sweep table (indexed by N1_hat).
"""
import csv
import datetime
import hashlib
import json
import os
import sys

ROOT = os.path.expanduser("~/thesis_final_one")
if len(sys.argv) < 2:
    print("Usage: ra_lock_rule.py <results/ra_sweep_dir>")
    sys.exit(1)

sweep_dir = os.path.abspath(sys.argv[1])
agg_path = os.path.join(sweep_dir, "agg_summary.json")
sum_csv_path = os.path.join(sweep_dir, "summary.csv")

if not os.path.exists(agg_path):
    print(f"ERROR: {agg_path} not found")
    sys.exit(1)

with open(agg_path, "r", encoding="utf-8") as f:
    agg = json.load(f)

# State metadata: (N1_embb, N2_urllc, N3_mmtc)
STATE_META = {
    "S1": {"N1": 1, "N2": 1, "N3": 2},
    "S2": {"N1": 2, "N2": 1, "N3": 1},
    "S3": {"N1": 3, "N2": 1, "N3": 0},
    "S4": {"N1": 2, "N2": 0, "N3": 2},
}

CANDIDATE_CAPS = [15, 35, 60]

# Evaluate SLA for each (state, cap1) on the sweep table
cell_eval = {}
for item in agg:
    s = item["state"]
    c = int(item["cap1"])
    meta = STATE_META[s]
    n1, n2 = meta["N1"], meta["N2"]

    p95_mean = item["rtt_p95_mean"]
    loss_max = item["loss_max"]
    embb_sum_mean = item["embb_sum_mean"]
    embb_min_mean = item["embb_min_mean"]
    embb_per_ue = (embb_sum_mean / n1) if (embb_sum_mean is not None and n1 > 0) else 0.0

    if n2 > 0:
        urllc_sla = (p95_mean is not None and p95_mean <= 35.0 and loss_max is not None and loss_max == 0.0)
    else:
        urllc_sla = True

    embb_sla = (embb_min_mean is not None and embb_min_mean >= 5.0 and embb_per_ue >= 5.0)
    cell_sla_ok = bool(urllc_sla and embb_sla)

    cell_eval[(s, c)] = {
        **item,
        "N1": n1,
        "N2": n2,
        "N3": meta["N3"],
        "embb_per_ue_mean": round(embb_per_ue, 3),
        "urllc_sla_ok": urllc_sla,
        "embb_sla_ok": embb_sla,
        "cell_sla_ok": cell_sla_ok,
    }

# Build lookup table by N1_hat for N2_hat > 0
rule_by_n1 = {}
state_by_n1 = {1: "S1", 2: "S2", 3: "S3"}
notes = []

for n1, s in state_by_n1.items():
    satisfying = [c for c in CANDIDATE_CAPS if cell_eval.get((s, c), {}).get("cell_sla_ok", False)]
    if satisfying:
        chosen = max(satisfying)
        note = f"N1={n1} ({s}): cac muc thoa SLA trong {{15,35,60}} la {satisfying} -> chon muc LON NHAT CAP1={chosen}%."
    else:
        # If no level satisfies SLA, record explicitly without modifying SLA, fallback to 15 (or best RTT/throughput trade-off)
        chosen = 15
        note = f"N1={n1} ({s}): KHONG CO muc nao trong {{15,35,60}} thoa dong thoi SLA (ghi nhan nguyen van, khong sua SLA; fallback CAP1={chosen}%)."
    rule_by_n1[str(n1)] = chosen
    notes.append(note)

# Oracle optimal CAP1 per state from sweep table:
# For S4 (N2=0): CAP1=100
# For S1..S3 (N2=1): rule_by_n1[str(N1)]
oracle_by_state = {
    "S1": rule_by_n1["1"],
    "S2": rule_by_n1["2"],
    "S3": rule_by_n1["3"],
    "S4": 100,
}

rule_spec = {
    "sweep_dir": sweep_dir,
    "locked_at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(),
    "sla": {
        "urllc_p95_rtt_ms_max": 35.0,
        "urllc_loss_pct_max": 0.0,
        "embb_per_ue_mbps_min": 5.0,
    },
    "candidate_caps_when_n2_gt_0": CANDIDATE_CAPS,
    "cap_when_n2_eq_0": 100,
    "rule_by_n1_hat": rule_by_n1,
    "oracle_cap1_by_state": oracle_by_state,
    "notes": notes,
}

rule_json_path = os.path.join(sweep_dir, "locked_rule.json")
with open(rule_json_path, "w", encoding="utf-8") as f:
    json.dump(rule_spec, f, indent=2)


def sha256_file(path):
    if not os.path.exists(path):
        return "MISSING"
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


files_to_hash = [
    "models/slice_clf_v1.joblib",
    "run/tools/classify_db.py",
    "run/tools/build_dataset.py",
    "run/tools/ra_sweep.sh",
    "run/tools/ra_summarize_sweep.py",
    "run/tools/ra_lock_rule.py",
    "run/tools/ra_compare.sh",
    "run/tools/ra_summarize_compare.py",
    os.path.relpath(sum_csv_path, ROOT),
    os.path.relpath(agg_path, ROOT),
    os.path.relpath(rule_json_path, ROOT),
]

hashes = {rel: sha256_file(os.path.join(ROOT, rel)) for rel in files_to_hash}

prereg_path = os.path.join(ROOT, "docs", "PREREG_ra.md")
lines = [
    f"# PREREG: State-Aware CAP1 Resource Allocation (chốt trước Pha 3: {rule_spec['locked_at']})",
    "",
    "## 1. Mục tiêu và Quy tắc cứng",
    "- Thí nghiệm mở rộng từ nhận diện lớp lưu lượng sang điều khiển phân bổ PRB theo trạng thái (`state-aware CAP1`).",
    "- Không sửa bất kỳ file nào trong `results/v3_hashes.out`, không sửa mã nguồn C của OAI/FlexRIC.",
    "- Bộ phân loại dùng trong Pha 3 (nhánh B2, B3): `models/slice_clf_v1.joblib` qua `run/tools/classify_db.py`, cửa sổ thu `DUR=4s` (`k=3`).",
    "",
    "## 2. Định nghĩa SLA (cố định, không sửa)",
    "- **URLLC** (khi $N_2 > 0$): `p95 RTT <= 35.0 ms` VÀ `loss = 0%` (trên 100 gói ping `-c 100 -i 0.2`).",
    "- **eMBB**: thông lượng mỗi UE `>= 5.0 Mbps/UE`.",
    "",
    "## 3. Kết quả bảng quét Pha 1 và kiểm tra SLA theo `(state, CAP1)`",
    f"- Thư mục dữ liệu quét Pha 1: `{os.path.relpath(sweep_dir, ROOT)}` (48 pha, seed `7000..7047`).",
    "",
    "| State | $(N_1, N_2, N_3)$ | CAP1 (%) | RTT median (mean±sd ms) | RTT p95 (mean±sd ms) | Loss max (%) | Tổng eMBB (mean±sd Mbps) | Min eMBB/UE (mean±sd Mbps) | eMBB/UE mean (Mbps) | `used[1]` PRB/s | Thỏa SLA bảng quét (`{15,35,60}`) |",
    "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
]

for s in ["S1", "S2", "S3", "S4"]:
    for c in [15, 35, 60, 100]:
        ev = cell_eval.get((s, c))
        if not ev:
            continue
        meta = f"({ev['N1']},{ev['N2']},{ev['N3']})"
        med_s = "-" if ev["rtt_med_mean"] is None else f"{ev['rtt_med_mean']:.2f} ± {ev['rtt_med_sd']:.2f}"
        p95_s = "-" if ev["rtt_p95_mean"] is None else f"{ev['rtt_p95_mean']:.2f} ± {ev['rtt_p95_sd']:.2f}"
        loss_s = "-" if ev["loss_max"] is None else f"{ev['loss_max']:.2f}"
        esum_s = f"{ev['embb_sum_mean']:.2f} ± {ev['embb_sum_sd']:.2f}"
        emin_s = f"{ev['embb_min_mean']:.2f} ± {ev['embb_min_sd']:.2f}"
        eper_s = f"{ev['embb_per_ue_mean']:.2f}"
        sla_tag = "CÓ" if ev["cell_sla_ok"] else "KHÔNG"
        if c == 100 and ev["N2"] > 0:
            sla_tag += " (ngoài tập {15,35,60})"
        lines.append(
            f"| {s} | {meta} | {c} | {med_s} | {p95_s} | {loss_s} | {esum_s} | {emin_s} | {eper_s} | {ev['used1_mean']} | {sla_tag} |"
        )

lines.extend([
    "",
    "## 4. Luật chọn `CAP1` chốt cho Pha 3 (nhánh B3 & B4)",
    "- Đầu vào của controller từ bộ phân loại RF (`classify_db.py`): vector nhãn dự đoán $\\hat{y}_u \\in \\{1,2,3\\}$ cho từng UE và số lượng UE dự đoán mỗi lớp $(\\hat{N}_1, \\hat{N}_2, \\hat{N}_3)$.",
    "- **Luật quyết định `CAP1`:**",
    "  1. Nếu $\\hat{N}_2 = 0$ (không có UE URLLC): đặt `CAP1 = 100%` (`CAP2 = 100%, CAP3 = 100%`).",
    "  2. Ngược lại ($\\hat{N}_2 > 0$): tra theo $\\hat{N}_1$ (số UE eMBB dự đoán, kẹp vào $\\{1,2,3\\}$ nếu ngoài miền) lấy mức **LỚN NHẤT** trong $\\{15, 35, 60\\}$ thỏa SLA trên bảng quét Pha 1:",
    f"     - $\\hat{{N}}_1 = 1 \\implies \\text{{CAP1}} = {rule_by_n1['1']}\\%$",
    f"     - $\\hat{{N}}_1 = 2 \\implies \\text{{CAP1}} = {rule_by_n1['2']}\\%$",
    f"     - $\\hat{{N}}_1 = 3 \\implies \\text{{CAP1}} = {rule_by_n1['3']}\\%$",
    "     - (Nếu $\\hat{N}_1 = 0$ nhưng $\\hat{N}_2 > 0$: dùng mức của $\\hat{N}_1 = 1$; nếu $\\hat{N}_1 \\ge 4$: dùng mức của $\\hat{N}_1 = 3$).",
    "- **Ghi nhận chi tiết từng mức $N_1$:**",
])
for n in notes:
    lines.append(f"  - {n}")

lines.extend([
    "- **Bảng `CAP1` tối ưu của nhánh B4 (Oracle, biết nhãn thật và $(N_1, N_2, N_3)$ thật):**",
    f"  - `S1` ($N_1=1, N_2=1, N_3=2$): `CAP1 = {oracle_by_state['S1']}%`",
    f"  - `S2` ($N_1=2, N_2=1, N_3=1$): `CAP1 = {oracle_by_state['S2']}%`",
    f"  - `S3` ($N_1=3, N_2=1, N_3=0$): `CAP1 = {oracle_by_state['S3']}%`",
    f"  - `S4` ($N_1=2, N_2=0, N_3=2$): `CAP1 = {oracle_by_state['S4']}%`",
    "",
    "## 5. Thiết kế Pha 3 (So sánh 5 nhánh, seed `7100..7199`)",
    "- **5 nhánh**:",
    "  - `B0`: `CAP1=100, CAP2=100, CAP3=100`, không ASSOC theo lớp lưu lượng (giữ theo SST đăng ký).",
    "  - `B1`: `CAP1=15, CAP2=100, CAP3=100` áp theo SST đăng ký, không dùng ML.",
    "  - `B2`: RF (`slice_clf_v1`, `DUR=4s`, `k=3`) + `ASSOC` từng UE theo nhãn dự đoán + `CAP1=15` cố định.",
    "  - `B3`: RF (`slice_clf_v1`, `DUR=4s`, `k=3`) + `ASSOC` từng UE theo nhãn dự đoán + `CAP1` theo luật Pha 2 ở mục 4.",
    "  - `B4`: Oracle (nhãn thật + `ASSOC` đúng lớp thật + `CAP1` tối ưu từ bảng quét ở mục 4).",
    "- **Cấu hình lệch SST đăng ký**: `ue1(SST1), ue2(SST1), ue3(SST2), ue4(SST2)` giữ nguyên; ở `S1..S3`, `ue4` (đăng ký `SST2`) luôn chạy eMBB 50 Mbps để đăng ký lệch SST.",
    "- **Số pha**: 4 state $\\times$ 5 nhánh $\\times$ 5 block (lượt) = **100 pha**, ngẫu nhiên hóa thứ tự `(state, branch)` trong từng block với seed `7100..7199`.",
    "",
    "## 6. SHA-256 Checksums (đóng băng trước Pha 3)",
    "```text",
])
for rel, h in hashes.items():
    lines.append(f"{h}  {rel}")
lines.extend([
    "```",
    "",
])

with open(prereg_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"=== LOCKED RULE WRITTEN TO {rule_json_path} AND {prereg_path} ===")
print(json.dumps(rule_spec, indent=2))
