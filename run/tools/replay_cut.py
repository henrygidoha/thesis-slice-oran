#!/usr/bin/env python3
"""Cut a run at the end of traffic window K, rebuild the dataset, and compare model features.

Usage: replay_cut.py RUN_DIR K
Only writes to /tmp/cut_<run>_K<K>/.
"""
import json, os, re, sqlite3, subprocess, sys
from datetime import datetime
from zoneinfo import ZoneInfo
import numpy as np, pandas as pd, joblib

run = os.path.abspath(sys.argv[1])
K = int(sys.argv[2])
name = os.path.basename(run.rstrip('/'))

# 1. T_cut
a_all = pd.read_csv(os.path.join(run, "dataset.csv"))
a = a_all[a_all["phase"] == "traffic"]
ws = sorted(a["window_start_utc"].unique())
if K < 1 or K > len(ws):
    print(f"K={K} out of range (traffic windows: {len(ws)})")
    sys.exit(1)
T_cut = float(ws[K - 1]) + 1.0

tmp = f"/tmp/cut_{name}_K{K}"
os.makedirs(tmp, exist_ok=True)

# 2. gmrp.db: backup copy then delete rows >= T_cut
dst_db = os.path.join(tmp, "gmrp.db")
for ext in ("", "-shm", "-wal", "-journal"):
    if os.path.lexists(dst_db + ext):
        os.remove(dst_db + ext)
src = sqlite3.connect(f"file:{os.path.join(run, 'gmrp.db')}?mode=ro", uri=True)
dst = sqlite3.connect(dst_db)
src.backup(dst)
src.close()
for t in ("MAC_UE", "RLC_bearer", "PDCP_bearer"):
    dst.execute(f"DELETE FROM {t} WHERE tstamp/1e6 >= ?", (T_cut,))
dst.commit()
for t in ("MAC_UE", "RLC_bearer", "PDCP_bearer"):
    print(f"gmrp.db {t} rows left: {dst.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
dst.close()

# 3. kpm dbs: symlink as-is
for n in ("kpm_sst1.db", "kpm_sst2.db", "kpm_sst3.db"):
    for ext in ("", "-shm", "-wal"):
        s, d = os.path.join(run, n + ext), os.path.join(tmp, n + ext)
        if os.path.exists(s):
            if os.path.lexists(d):
                os.remove(d)
            os.symlink(s, d)

# 4. gnb.log: truncate at first timestamped line >= T_cut
tz = ZoneInfo("Asia/Ho_Chi_Minh")
dst_log = os.path.join(tmp, "gnb.log")
if os.path.lexists(dst_log):
    os.remove(dst_log)
with open(os.path.join(run, "gnb.log"), "r", encoding="utf-8", errors="replace") as fi, \
        open(dst_log, "w", encoding="utf-8") as fo:
    for line in fi:
        m = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", line)
        if m:
            t = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=tz).timestamp()
            if t >= T_cut:
                break
        fo.write(line)

# 5. synthetic manifest (same logic as replay_nomani.py)
ready = {}
for line in open(os.path.join(run, "ue_ready.txt")):
    p = line.split()
    if len(p) >= 3:
        ready[p[0]] = (p[1], int(p[2]))
man = []
for line in open(os.path.join(run, "plan.tsv")):
    p = line.split()
    if len(p) < 7:
        continue
    n, sst, imsi, prof, rate, ln, d = p[:7]
    ip, ts = ready[n]
    man.append(dict(ns="ue" + n, imsi=imsi, sst=int(sst), profile=prof, ue_ip=ip,
                    ue_start_ts=ts, capture_start=0, capture_stop=9999999999,
                    traffic_start=0, traffic_stop=9999999999,
                    params=dict(rate_kbps=rate, pkt_len=ln, direction=d), seed=0))
json.dump(man, open(os.path.join(tmp, "manifest.json"), "w"), indent=2)

# 6. build
out = os.path.join(tmp, "dataset_cut.csv")
r = subprocess.run([sys.executable, os.path.expanduser("~/thesis_final_one/run/tools/build_dataset.py"),
                    "--run-dir", tmp, "--out", out, "--report", os.path.join(tmp, "report.txt")],
                   stdout=subprocess.DEVNULL)
if r.returncode != 0:
    print(f"build_dataset.py FAILED rc={r.returncode}")
    sys.exit(1)

# 7. compare
cols = joblib.load("/home/henry/thesis_final_one/models/slice_clf_v1.joblib")["cols"]
ref = a[a["window_start_utc"] + 1.0 <= T_cut]
b = pd.read_csv(out)
key = ["cu_ue_id", "window_start_utc"]
m = ref.merge(b, on=key, suffixes=("_a", "_b"))
print(f"K: {K}")
print(f"T_cut: {T_cut}")
print(f"rows to compare: {len(ref)}")
print(f"matched rows: {len(m)}")
bad = []
for c in cols:
    x, y = m[c + "_a"], m[c + "_b"]
    eq = (x.isna() & y.isna()) | (x == y)
    if not eq.all():
        xn, yn = pd.to_numeric(x, errors="coerce"), pd.to_numeric(y, errors="coerce")
        diff = (xn - yn).abs()[~eq]
        first = m.loc[~eq, "window_start_utc"].min()
        bad.append((c, int((~eq).sum()), diff.max(), first))
print(f"mismatched cols: {len(bad)}")
for c, k, d, f in bad:
    print(f"  {c}: rows={k} max|diff|={d} first_window_start_utc={f}")
status = "OK"
if len(ref) == 0 or len(m) < len(ref) or bad:
    status = "STOP"
print(f"status: {status}")
sys.exit(0 if status == "OK" else 2)
