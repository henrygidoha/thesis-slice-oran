#!/usr/bin/env python3
"""Classify UEs directly from xApp SQLite DB and gnb.log without plan/manifest/kpm.

Usage: classify_db.py DB_XAPP GNB_LOG
Only writes to /tmp/cls_<db_name>/.
"""
import json, os, shutil, sqlite3, subprocess, sys
import pandas as pd, joblib

TOOLS = os.path.expanduser("~/thesis_final_one/run/tools")
sys.path.insert(0, TOOLS)
import build_dataset as bd  # noqa: E402

GATE_KBPS = 5.0
MODEL_PATH = "/home/henry/thesis_final_one/models/slice_clf_v1.joblib"

if len(sys.argv) < 3:
    print("Usage: classify_db.py DB_XAPP GNB_LOG")
    sys.exit(1)

db_xapp = os.path.abspath(sys.argv[1])
gnb_log = os.path.abspath(sys.argv[2])
db_name = os.path.basename(db_xapp)
tmp = f"/tmp/cls_{db_name}"

# 1. fresh tmp dir
os.makedirs(tmp, exist_ok=True)
for f in os.listdir(tmp):
    p = os.path.join(tmp, f)
    if os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p)
    else:
        os.remove(p)

# Copy -wal / -shm if present before opening ?mode=ro
db_dir = os.path.dirname(db_xapp)
for ext in ("-wal", "-shm"):
    side_file = os.path.join(db_dir, db_name + ext)
    if os.path.exists(side_file):
        shutil.copy2(side_file, os.path.join(tmp, f"gmrp.db{ext}"))

# gmrp.db = sqlite3 .backup from DB_XAPP (?mode=ro, uri=True)
dst_db_path = os.path.join(tmp, "gmrp.db")
src = sqlite3.connect(f"file:{db_xapp}?mode=ro", uri=True)
dst = sqlite3.connect(dst_db_path)
src.backup(dst)
src.close()

# query MAC_UE samples for mapping check
mac = dst.execute("SELECT tstamp/1e6, rnti FROM MAC_UE").fetchall()
dst.close()

# Copy GNB_LOG to gnb.log
shutil.copyfile(gnb_log, os.path.join(tmp, "gnb.log"))

# 2. Synthetic manifest ONLY from gnb.log
iv = bd.parse_gnb_log(os.path.join(tmp, "gnb.log"))
# Unique cu_ue_id in order of increasing t_start
cu_ue_first = {}
for item in sorted(iv, key=lambda x: x["t_start"]):
    cid = item["cu_ue_id"]
    if cid not in cu_ue_first:
        cu_ue_first[cid] = item["t_start"]

manifest = []
for n, (cid, t_start) in enumerate(cu_ue_first.items(), start=1):
    manifest.append({
        "ns": f"ue{n}",
        "imsi": "",
        "sst": 0,
        "profile": "unknown",
        "ue_ip": "",
        "ue_start_ts": int(t_start),
        "capture_start": 0,
        "capture_stop": 9999999999,
        "traffic_start": 0,
        "traffic_stop": 9999999999,
        "params": {"rate_kbps": "", "pkt_len": "", "direction": ""},
        "seed": 0
    })
with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)

# Check MAC_UE mapping branches
cnt = [0, 0, 0]
for ts, rnti in mac:
    if any(i["rnti_dec"] == rnti and i["t_start"] <= ts <= i["t_end"] + 1.0 for i in iv):
        cnt[0] += 1
    elif any(i["t_start"] <= ts <= i["t_end"] + 1.0 for i in iv):
        cnt[1] += 1
    else:
        cnt[2] += 1

# 3. Run build_dataset.py with nice -n 19, suppress stdout
out_csv = os.path.join(tmp, "dataset_cls.csv")
r = subprocess.run(
    ["nice", "-n", "19", sys.executable, os.path.join(TOOLS, "build_dataset.py"),
     "--run-dir", tmp, "--out", out_csv, "--report", os.path.join(tmp, "report.txt")],
    stdout=subprocess.DEVNULL
)
if r.returncode != 0:
    print(f"build_dataset.py FAILED rc={r.returncode}")
    sys.exit(1)

# 4. Load model
pack = joblib.load(MODEL_PATH)
model, cols = pack["model"], pack["cols"]
model.n_jobs = 1

df = pd.read_csv(out_csv)
missing = [c for c in cols if c not in df.columns]
if missing:
    print(f"STOP: thieu cot {missing}")
    sys.exit(2)

# 5. Gate & Prediction
kbps = (df["dl_bytes_per_s"] + df["ul_bytes_per_s"]).fillna(0) * 8 / 1e3
g = df[kbps > GATE_KBPS].copy()

if len(g):
    g["pred"] = model.predict(g[cols].fillna(0.0))

print(f"{'cu_ue_id':>8} {'n':>4} {'du_doan':>8}")
for cid in sorted(cu_ue_first.keys()):
    gs = g[g["cu_ue_id"] == cid].sort_values("window_start_utc") if len(g) else g
    n = len(gs)
    if n >= 3:
        pred = gs["pred"].head(10).mode().iloc[0]
    else:
        pred = "chua_du"
    print(f"{cid:>8} {n:>4} {str(pred):>8}")

# 6. Print MAC_UE mapping branch statistics
print(f"MAC_UE mapping: khop_RNTI {cnt[0]} du_phong_thoi_gian {cnt[1]} du_phong_cuoi {cnt[2]}")

if cnt[1] + cnt[2] > 0:
    print("STOP: fallback mapping samples > 0")
    sys.exit(3)
