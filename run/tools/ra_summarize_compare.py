#!/usr/bin/env python3
"""
PHA 3 & PHA 4 - Summarize 100-phase comparison (4 states x 5 branches x 5 blocks),
paired block bootstrap (B3-B2, B3-B1, B3-B4, 2000 iterations, RandomState(0)),
report all N_hat misclassification events, and export results/ra_summary.txt.
"""
import csv
import json
import math
import os
import re
import statistics as st
import sys
import numpy as np

O = os.path.abspath(sys.argv[1])
ROOT = os.path.expanduser("~/thesis_final_one")
IV_RE = re.compile(
    r"^\[\s*(?:\d+|RX-C|TX-C)\]\s+(\d+\.\d+)-(\d+\.\d+)\s+sec\s+[\d.]+\s+\S+\s+([\d.]+)\s+([KMG]?)bits/sec"
)
RCV_RE = re.compile(r"([\d.]+)\s+([KMG]?)bits/sec.*receiver")
MUL = {"": 1e-6, "K": 1e-3, "M": 1.0, "G": 1e3}

STATE_ROLES = {
    "S1": {1: "mmtc", 2: "mmtc", 3: "urllc", 4: "embb"},
    "S2": {1: "embb", 2: "mmtc", 3: "urllc", 4: "embb"},
    "S3": {1: "embb", 2: "embb", 3: "urllc", 4: "embb"},
    "S4": {1: "embb", 2: "embb", 3: "mmtc", 4: "mmtc"},
}


def pct(vals, q):
    s = sorted(vals)
    if not s:
        return None
    if len(s) == 1:
        return float(s[0])
    rank = q * (len(s) - 1)
    lo = int(math.floor(rank))
    hi = int(math.ceil(rank))
    return float(s[lo] + (rank - lo) * (s[hi] - s[lo]))


def parse_tput(path, role, a=8.0, b=33.0):
    if not os.path.exists(path):
        return None
    vals = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
    for line in lines:
        if role == "urllc" and "[TX-C]" in line:
            continue
        m = IV_RE.match(line)
        if m:
            s, e = float(m.group(1)), float(m.group(2))
            if (e - s) < 1.5 and s >= a and e <= b:
                vals.append(float(m.group(3)) * MUL[m.group(4)])
    if vals:
        return sum(vals) / len(vals)
    rcv_lines = [l for l in lines if "receiver" in l]
    if role == "urllc":
        rcv_lines = [l for l in rcv_lines if "RX-C" in l] or rcv_lines
    for line in reversed(rcv_lines):
        m = RCV_RE.search(line)
        if m:
            return float(m.group(1)) * MUL[m.group(2)]
    return None


def parse_ping(path):
    if not os.path.exists(path):
        return [], None
    txt = open(path, "r", encoding="utf-8", errors="ignore").read()
    rtts = [float(x) for x in re.findall(r"time=([\d.]+) ms", txt)]
    m = re.search(r"(\d+) packets transmitted,\s*(\d+) received", txt)
    loss = 100.0 * (1.0 - int(m.group(2)) / int(m.group(1))) if m and int(m.group(1)) > 0 else None
    return rtts, loss


def parse_prb(path):
    if not os.path.exists(path):
        return None
    rx = re.compile(r"frame=(\d+)\s+used=\[(\d+),(\d+),(\d+)\]\s+cap=\[(\d+),(\d+),(\d+)\]")
    u1, u2, u3, c1 = [], [], [], []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = rx.search(line)
            if m:
                frm = int(m.group(1))
                if frm == 0 and len(u1) > 0:
                    continue
                u1.append(int(m.group(2)))
                u2.append(int(m.group(3)))
                u3.append(int(m.group(4)))
                c1.append(int(m.group(5)))
                if len(u1) >= 25:
                    break
    if not u1:
        return None
    return {
        "u1_med": st.median(u1),
        "u2_med": st.median(u2),
        "u3_med": st.median(u3),
        "c1_med": st.median(c1),
        "n_prb": len(u1),
    }


rule_path = os.path.join(O, "locked_rule.json")
locked_rule = json.load(open(rule_path)) if os.path.exists(rule_path) else {}
oracle_caps = locked_rule.get("oracle_cap1_by_state", {})

phases_file = os.path.join(O, "phases.csv")
rows = []
with open(phases_file, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for p in reader:
        pid = p["phase_id"]
        state = p["state"]
        branch = p["branch"]
        blk = int(p["block"])
        seed = int(p["seed"])
        cap1 = int(p["cap1_applied"])
        roles = STATE_ROLES[state]

        tputs = {}
        embb_vals = []
        for u in range(1, 5):
            tp = parse_tput(os.path.join(O, f"{pid}_ue{u}.txt"), roles[u])
            tputs[u] = tp
            if roles[u] == "embb" and tp is not None:
                embb_vals.append(tp)

        embb_sum = sum(embb_vals) if embb_vals else None
        embb_min = min(embb_vals) if embb_vals else None
        n_embb = sum(1 for u in range(1, 5) if roles[u] == "embb")
        embb_per_ue = (embb_sum / n_embb) if (embb_sum is not None and n_embb > 0) else None

        rtts, loss = parse_ping(os.path.join(O, f"{pid}_ping.txt"))
        rtt_med = st.median(rtts) if rtts else None
        rtt_p95 = pct(rtts, 0.95) if rtts else None
        rtt_mean = st.mean(rtts) if rtts else None

        prb = parse_prb(os.path.join(O, f"{pid}_slice_enforce.log")) or {}

        urllc_ok = True
        if state != "S4":
            urllc_ok = (rtt_p95 is not None and rtt_p95 <= 35.0 and loss is not None and loss == 0.0)
        embb_ok = (embb_min is not None and embb_min >= 5.0)
        sla_violated = int(not (urllc_ok and embb_ok))

        row = {
            **p,
            "seed": seed,
            "block": blk,
            "cap1_applied": cap1,
            "n_ping": len(rtts),
            "loss_pct": round(loss, 4) if loss is not None else None,
            "rtt_mean_ms": round(rtt_mean, 3) if rtt_mean is not None else None,
            "rtt_med_ms": round(rtt_med, 3) if rtt_med is not None else None,
            "rtt_p95_ms": round(rtt_p95, 3) if rtt_p95 is not None else None,
            "ue1_mbps": round(tputs[1], 4) if tputs[1] is not None else None,
            "ue2_mbps": round(tputs[2], 4) if tputs[2] is not None else None,
            "ue3_mbps": round(tputs[3], 4) if tputs[3] is not None else None,
            "ue4_mbps": round(tputs[4], 4) if tputs[4] is not None else None,
            "embb_sum_mbps": round(embb_sum, 3) if embb_sum is not None else None,
            "embb_min_mbps": round(embb_min, 3) if embb_min is not None else None,
            "embb_per_ue_mbps": round(embb_per_ue, 3) if embb_per_ue is not None else None,
            "used1_med": int(prb["u1_med"]) if "u1_med" in prb else None,
            "used2_med": int(prb["u2_med"]) if "u2_med" in prb else None,
            "used3_med": int(prb["u3_med"]) if "u3_med" in prb else None,
            "sla_violated": sla_violated,
        }
        rows.append(row)

out_csv = os.path.join(O, "summary.csv")
cols = [
    "phase_id", "seed", "block", "state", "branch", "cap1_applied",
    "y1_true", "y2_true", "y3_true", "y4_true",
    "y1_hat", "y2_hat", "y3_hat", "y4_hat",
    "n1_true", "n2_true", "n3_true", "n1_hat", "n2_hat", "n3_hat", "nhat_correct",
    "n_ping", "loss_pct", "rtt_mean_ms", "rtt_med_ms", "rtt_p95_ms",
    "ue1_mbps", "ue2_mbps", "ue3_mbps", "ue4_mbps",
    "embb_sum_mbps", "embb_min_mbps", "embb_per_ue_mbps",
    "used1_med", "used2_med", "used3_med", "sla_violated", "t0", "t1"
]
with open(out_csv, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, extrasaction="ignore", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

fmt = lambda x, w=7, d=2: " " * (w - 1) + "-" if x is None else f"{x:{w}.{d}f}"
print("=== GATE 3: RAW PER-PHASE TABLE (100 PHASES) ===")
print("pid  seed blk st br cap1 y_true  y_hat   N_true N_hat  ok rtt_med rtt_p95  loss% embb_sum embb_min  used1   used2   used3 viol")
for r in rows:
    yt = f"{r['y1_true']}{r['y2_true']}{r['y3_true']}{r['y4_true']}"
    yh = f"{r['y1_hat']}{r['y2_hat']}{r['y3_hat']}{r['y4_hat']}"
    nt = f"{r['n1_true']},{r['n2_true']},{r['n3_true']}"
    nh = f"{r['n1_hat']},{r['n2_hat']},{r['n3_hat']}"
    u1 = "-" if r["used1_med"] is None else str(r["used1_med"])
    u2 = "-" if r["used2_med"] is None else str(r["used2_med"])
    u3 = "-" if r["used3_med"] is None else str(r["used3_med"])
    print(
        f"{r['phase_id']:4} {r['seed']:4d} {r['block']:3d} {r['state']:2} {r['branch']:2} {r['cap1_applied']:4d} "
        f"{yt:7} {yh:7} {nt:6} {nh:6} {str(r['nhat_correct']):>2} "
        f"{fmt(r['rtt_med_ms'],7,2)} {fmt(r['rtt_p95_ms'],7,2)} {fmt(r['loss_pct'],6,2)} "
        f"{fmt(r['embb_sum_mbps'],8,2)} {fmt(r['embb_min_mbps'],8,2)} "
        f"{u1:>7} {u2:>7} {u3:>7} {r['sla_violated']:4d}"
    )

print("\n=== PHA 4.1: AGGREGATED TABLE BY (state, branch): mean +/- sd ===")
print("state branch n  cap1_avg  rtt_med_ms (mean+/-sd)   rtt_p95_ms (mean+/-sd)   embb_sum_mbps (mean+/-sd)  embb_min_mbps (mean+/-sd)  sla_viol_rate")
states = ["S1", "S2", "S3", "S4"]
branches = ["B0", "B1", "B2", "B3", "B4"]


def ms_str(vals):
    if not vals:
        return "       -          "
    m = st.mean(vals)
    s = st.stdev(vals) if len(vals) >= 2 else 0.0
    return f"{m:7.2f} +/- {s:6.2f}"


for s in states:
    for b in branches:
        sub = [r for r in rows if r["state"] == s and r["branch"] == b]
        if not sub:
            continue
        c_avg = st.mean([r["cap1_applied"] for r in sub])
        meds = [r["rtt_med_ms"] for r in sub if r["rtt_med_ms"] is not None]
        p95s = [r["rtt_p95_ms"] for r in sub if r["rtt_p95_ms"] is not None]
        esums = [r["embb_sum_mbps"] for r in sub if r["embb_sum_mbps"] is not None]
        emins = [r["embb_min_mbps"] for r in sub if r["embb_min_mbps"] is not None]
        viols = [r["sla_violated"] for r in sub]
        v_cnt = sum(viols)
        v_rate = 100.0 * v_cnt / len(sub)
        print(
            f"{s:5} {b:6} {len(sub):1d}  {c_avg:8.1f}  {ms_str(meds):22}   {ms_str(p95s):22}   "
            f"{ms_str(esums):25}  {ms_str(emins):25}  {v_cnt}/{len(sub)} ({v_rate:5.1f}%)"
        )

print("\n=== PHA 4.2: PAIRED BLOCK BOOTSTRAP (2000 resamples, RandomState(0)) ===")
print("Comparison  State  Metric          Mean_Diff   SD_Diff   95%_CI_Low   95%_CI_High  Paired_Blocks")


def paired_bootstrap(diffs, n_boot=2000, seed=0):
    arr = np.asarray(diffs, dtype=float)
    n = len(arr)
    if n == 0:
        return None
    rng = np.random.RandomState(seed)
    idx = rng.randint(0, n, size=(n_boot, n))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(arr.mean()), float(arr.std(ddof=1) if n > 1 else 0.0), float(lo), float(hi), n


# Index rows by (state, branch, block)
by_sbb = {(r["state"], r["branch"], r["block"]): r for r in rows}
blocks = sorted({r["block"] for r in rows})

for comp_name, b_a, b_b in [("B3-B2", "B3", "B2"), ("B3-B1", "B3", "B1"), ("B3-B4", "B3", "B4")]:
    for s in states + ["ALL"]:
        target_states = [s] if s != "ALL" else states
        for metric in ["rtt_med_ms", "rtt_p95_ms", "embb_sum_mbps", "sla_violated"]:
            # Pair by block: for ALL, average across states within each block or pair (state, block)
            diffs = []
            for blk in blocks:
                blk_diffs = []
                for st_i in target_states:
                    ra = by_sbb.get((st_i, b_a, blk))
                    rb = by_sbb.get((st_i, b_b, blk))
                    if ra and rb and ra.get(metric) is not None and rb.get(metric) is not None:
                        blk_diffs.append(float(ra[metric]) - float(rb[metric]))
                if blk_diffs:
                    diffs.append(sum(blk_diffs) / len(blk_diffs))
            res = paired_bootstrap(diffs, n_boot=2000, seed=0)
            if res:
                m_d, sd_d, lo, hi, n_b = res
                print(f"{comp_name:10}  {s:5}  {metric:14}  {m_d:+9.3f}  {sd_d:8.3f}   [{lo:+9.3f}, {hi:+9.3f}]   n_blk={n_b}")

print("\n=== PHA 4.3: MISCLASSIFICATION & N_HAT ERROR REPORT (B2 & B3) ===")
ml_rows = [r for r in rows if r["branch"] in ("B2", "B3")]
wrong_rows = [r for r in ml_rows if str(r["nhat_correct"]) != "1"]
print(f"Total ML phases (B2+B3): {len(ml_rows)}, N_hat exact match: {len(ml_rows)-len(wrong_rows)}/{len(ml_rows)}, N_hat wrong: {len(wrong_rows)}/{len(ml_rows)}")
if wrong_rows:
    print("pid  seed blk st br y_true y_hat N_true  N_hat   cap1_used cap1_oracle action_wrong rtt_p95 embb_sum sla_viol source_file")
    for r in wrong_rows:
        yt = f"{r['y1_true']}{r['y2_true']}{r['y3_true']}{r['y4_true']}"
        yh = f"{r['y1_hat']}{r['y2_hat']}{r['y3_hat']}{r['y4_hat']}"
        nt = f"({r['n1_true']},{r['n2_true']},{r['n3_true']})"
        nh = f"({r['n1_hat']},{r['n2_hat']},{r['n3_hat']})"
        c_opt = oracle_caps.get(r["state"], 15) if r["branch"] == "B3" else 15
        act_wrong = int(r["cap1_applied"] != c_opt or yh != yt)
        src = os.path.relpath(os.path.join(O, f"{r['phase_id']}_classify.txt"), ROOT)
        print(
            f"{r['phase_id']:4} {r['seed']:4d} {r['block']:3d} {r['state']:2} {r['branch']:2} "
            f"{yt:6} {yh:6} {nt:7} {nh:7} {r['cap1_applied']:9d} {c_opt:11d} {act_wrong:12d} "
            f"{fmt(r['rtt_p95_ms'],7,2)} {fmt(r['embb_sum_mbps'],8,2)} {r['sla_violated']:8d} {src}"
        )
else:
    print("Khong co pha nao N_hat sai (0/40 pha B2+B3).")
