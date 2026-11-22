#!/usr/bin/env python3
"""Summarize Phase 0/1 CAP1 sweep results in results/ra_sweep_*/ or ra_gate0_*/."""
import csv
import json
import math
import os
import re
import statistics as st
import sys

O = sys.argv[1]
IV_RE = re.compile(
    r"^\[\s*(?:\d+|RX-C|TX-C)\]\s+(\d+\.\d+)-(\d+\.\d+)\s+sec\s+[\d.]+\s+\S+\s+([\d.]+)\s+([KMG]?)bits/sec"
)
RCV_RE = re.compile(r"([\d.]+)\s+([KMG]?)bits/sec.*receiver")
MUL = {"": 1e-6, "K": 1e-3, "M": 1.0, "G": 1e3}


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
    """Return steady-state throughput in Mbps from [a, b] sec intervals (fallback to receiver line)."""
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
    # Fallback to receiver summary line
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
    """Parse SLICE_ENFORCE lines for used=[u1,u2,u3] cap=[c1,c2,c3] in steady window (first 25 full-sec lines)."""
    if not os.path.exists(path):
        return None
    rx = re.compile(r"frame=(\d+)\s+used=\[(\d+),(\d+),(\d+)\]\s+cap=\[(\d+),(\d+),(\d+)\]")
    u1, u2, u3, c1 = [], [], [], []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            m = rx.search(line)
            if m:
                frm = int(m.group(1))
                # frame=0 after frame=1000 is a partial 240ms wrap-around bucket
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


STATE_ROLES = {
    "S1": {1: "mmtc", 2: "mmtc", 3: "urllc", 4: "embb"},
    "S2": {1: "embb", 2: "mmtc", 3: "urllc", 4: "embb"},
    "S3": {1: "embb", 2: "embb", 3: "urllc", 4: "embb"},
    "S4": {1: "embb", 2: "embb", 3: "mmtc", 4: "mmtc"},
}

phases_file = os.path.join(O, "phases.csv")
if not os.path.exists(phases_file):
    print(f"ERROR: {phases_file} not found")
    sys.exit(1)

rows = []
with open(phases_file, "r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for p in reader:
        pid = p["phase_id"]
        state = p["state"]
        cap1 = int(p["cap1"])
        rep = int(p["rep"])
        seed = int(p["seed"])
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

        # SLA check: URLLC p95 <= 35ms and loss == 0 (if URLLC present); eMBB >= 5 Mbps/UE
        urllc_ok = True
        if state != "S4":
            urllc_ok = (rtt_p95 is not None and rtt_p95 <= 35.0 and loss is not None and loss == 0.0)
        embb_ok = (embb_min is not None and embb_min >= 5.0)
        sla_ok = int(urllc_ok and embb_ok)

        row = {
            "phase_id": pid,
            "seed": seed,
            "state": state,
            "cap1": cap1,
            "rep": rep,
            "t0": p["t0"],
            "t1": p["t1"],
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
            "cap1_prb": int(prb["c1_med"]) if "c1_med" in prb else None,
            "n_prb_sec": prb.get("n_prb", 0),
            "sla_ok": sla_ok,
        }
        rows.append(row)

out_csv = os.path.join(O, "summary.csv")
cols = [
    "phase_id", "seed", "state", "cap1", "rep", "t0", "t1",
    "n_ping", "loss_pct", "rtt_mean_ms", "rtt_med_ms", "rtt_p95_ms",
    "ue1_mbps", "ue2_mbps", "ue3_mbps", "ue4_mbps",
    "embb_sum_mbps", "embb_min_mbps", "embb_per_ue_mbps",
    "used1_med", "used2_med", "used3_med", "cap1_prb", "n_prb_sec", "sla_ok"
]
with open(out_csv, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, cols, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)

fmt = lambda x, w=7, d=2: " " * (w - 1) + "-" if x is None else f"{x:{w}.{d}f}"
print("=== RAW PER-PHASE TABLE ===")
print("pid  seed state cap1 rep n_pg  loss% rtt_med rtt_p95   ue1     ue2     ue3     ue4   embb_sum embb_min  used1   used2   used3 sla")
for r in rows:
    u1 = "-" if r["used1_med"] is None else str(r["used1_med"])
    u2 = "-" if r["used2_med"] is None else str(r["used2_med"])
    u3 = "-" if r["used3_med"] is None else str(r["used3_med"])
    print(
        f"{r['phase_id']:4} {r['seed']:4d} {r['state']:5} {r['cap1']:4d} {r['rep']:3d} "
        f"{r['n_ping']:4d} {fmt(r['loss_pct'],6,2)} {fmt(r['rtt_med_ms'],7,2)} {fmt(r['rtt_p95_ms'],7,2)} "
        f"{fmt(r['ue1_mbps'],7,2)} {fmt(r['ue2_mbps'],7,2)} {fmt(r['ue3_mbps'],7,2)} {fmt(r['ue4_mbps'],7,2)} "
        f"{fmt(r['embb_sum_mbps'],8,2)} {fmt(r['embb_min_mbps'],8,2)} "
        f"{u1:>7} {u2:>7} {u3:>7} {r['sla_ok']:3d}"
    )

print("\n=== AGGREGATED TABLE BY (state, CAP1): mean +/- sd ===")
print("state  cap1  n   rtt_med_ms (mean+/-sd)   rtt_p95_ms (mean+/-sd)   loss_max%  embb_sum_mbps (mean+/-sd)  embb_min_mbps (mean+/-sd)  used1_med   sla_pass")
states = sorted({r["state"] for r in rows})
caps = sorted({r["cap1"] for r in rows})


def ms_str(vals):
    if not vals:
        return "       -          "
    m = st.mean(vals)
    s = st.stdev(vals) if len(vals) >= 2 else 0.0
    return f"{m:7.2f} +/- {s:6.2f}"


agg_summary = []
for s in states:
    for c in caps:
        sub = [r for r in rows if r["state"] == s and r["cap1"] == c]
        if not sub:
            continue
        meds = [r["rtt_med_ms"] for r in sub if r["rtt_med_ms"] is not None]
        p95s = [r["rtt_p95_ms"] for r in sub if r["rtt_p95_ms"] is not None]
        losses = [r["loss_pct"] for r in sub if r["loss_pct"] is not None]
        esums = [r["embb_sum_mbps"] for r in sub if r["embb_sum_mbps"] is not None]
        emins = [r["embb_min_mbps"] for r in sub if r["embb_min_mbps"] is not None]
        u1s = [r["used1_med"] for r in sub if r["used1_med"] is not None]
        sla_cnt = sum(r["sla_ok"] for r in sub)
        loss_max = max(losses) if losses else 0.0
        u1_mean = int(round(st.mean(u1s))) if u1s else 0
        print(
            f"{s:5}  {c:4d}  {len(sub):1d}   {ms_str(meds):22}   {ms_str(p95s):22}   "
            f"{loss_max:8.2f}%  {ms_str(esums):25}  {ms_str(emins):25}  {u1_mean:9d}   {sla_cnt}/{len(sub)}"
        )
        agg_summary.append({
            "state": s,
            "cap1": c,
            "n": len(sub),
            "rtt_med_mean": round(st.mean(meds), 3) if meds else None,
            "rtt_med_sd": round(st.stdev(meds), 3) if len(meds) >= 2 else (0.0 if meds else None),
            "rtt_p95_mean": round(st.mean(p95s), 3) if p95s else None,
            "rtt_p95_sd": round(st.stdev(p95s), 3) if len(p95s) >= 2 else (0.0 if p95s else None),
            "loss_max": round(loss_max, 4) if losses else None,
            "embb_sum_mean": round(st.mean(esums), 3) if esums else None,
            "embb_sum_sd": round(st.stdev(esums), 3) if len(esums) >= 2 else (0.0 if esums else None),
            "embb_min_mean": round(st.mean(emins), 3) if emins else None,
            "embb_min_sd": round(st.stdev(emins), 3) if len(emins) >= 2 else (0.0 if emins else None),
            "used1_mean": u1_mean,
            "sla_pass": sla_cnt,
        })

with open(os.path.join(O, "agg_summary.json"), "w", encoding="utf-8") as f:
    json.dump(agg_summary, f, indent=2)
