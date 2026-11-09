#!/usr/bin/env python3
"""One-shot live-style inference on a (possibly running) run directory.

Usage: live_once.py RUN_DIR [GNB_LOG]
Only writes to /tmp/live_<run>/.
"""
import json, os, shutil, sqlite3, subprocess, sys, time
import pandas as pd, joblib

TOOLS = os.path.expanduser("~/thesis_final_one/run/tools")
sys.path.insert(0, TOOLS)
import build_dataset as bd  # noqa: E402

GATE_KBPS = 5.0
MODEL = "/home/henry/thesis_final_one/models/slice_clf_v1.joblib"

run = os.path.abspath(sys.argv[1])
gnb_log = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(run, "gnb.log")
name = os.path.basename(run.rstrip('/'))
tmp = f"/tmp/live_{name}"

# 1. fresh tmp dir
os.makedirs(tmp, exist_ok=True)
for f in os.listdir(tmp):
    p = os.path.join(tmp, f)
    if os.path.isdir(p) and not os.path.islink(p):
        shutil.rmtree(p)
    else:
        os.remove(p)

# 2. gmrp.db consistent copy + tmax
db = os.path.join(tmp, "gmrp.db")
src = sqlite3.connect(f"file:{os.path.join(run, 'gmrp.db')}?mode=ro", uri=True)
dst = sqlite3.connect(db)
src.backup(dst)
src.close()
tmax = min(dst.execute(f"SELECT MAX(tstamp)/1e6 FROM {t}").fetchone()[0]
           for t in ("MAC_UE", "RLC_bearer", "PDCP_bearer"))
mac = dst.execute("SELECT tstamp/1e6, rnti FROM MAC_UE").fetchall()
dst.close()

# 3. kpm symlinks, gnb.log copy, synthetic manifest
for n in ("kpm_sst1.db", "kpm_sst2.db", "kpm_sst3.db"):
    for ext in ("", "-shm", "-wal"):
        s = os.path.join(run, n + ext)
        if os.path.exists(s):
            os.symlink(s, os.path.join(tmp, n + ext))
shutil.copyfile(gnb_log, os.path.join(tmp, "gnb.log"))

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
    if n not in ready:
        continue
    ip, ts = ready[n]
    man.append(dict(ns="ue" + n, imsi=imsi, sst=int(sst), profile=prof, ue_ip=ip,
                    ue_start_ts=ts, capture_start=0, capture_stop=9999999999,
                    traffic_start=0, traffic_stop=9999999999,
                    params=dict(rate_kbps=rate, pkt_len=ln, direction=d), seed=0))
json.dump(man, open(os.path.join(tmp, "manifest.json"), "w"), indent=2)

# mapping-branch check (same logic as map_rnti_to_cu_ue_id)
iv = bd.parse_gnb_log(os.path.join(tmp, "gnb.log"))
cnt = [0, 0, 0]
for ts, rnti in mac:
    if any(i["rnti_dec"] == rnti and i["t_start"] <= ts <= i["t_end"] + 1.0 for i in iv):
        cnt[0] += 1
    elif any(i["t_start"] <= ts <= i["t_end"] + 1.0 for i in iv):
        cnt[1] += 1
    else:
        cnt[2] += 1

# 4. build dataset
out = os.path.join(tmp, "dataset_live.csv")
t0 = time.monotonic()
r = subprocess.run(["nice", "-n", "19", sys.executable, os.path.join(TOOLS, "build_dataset.py"),
                    "--run-dir", tmp, "--out", out, "--report", os.path.join(tmp, "report.txt")],
                   stdout=subprocess.DEVNULL)
t_build = time.monotonic() - t0

print(f"tmax: {tmax}")
print(f"build_dataset time (s): {t_build:.2f}")
print(f"MAC_UE mapping: khop_RNTI {cnt[0]} du_phong_thoi_gian {cnt[1]} du_phong_cuoi {cnt[2]}")
stop = False
if r.returncode != 0:
    print(f"build_dataset.py FAILED rc={r.returncode}")
    sys.exit(1)
if cnt[1] + cnt[2] > 0:
    print("STOP: fallback mapping samples > 0")
    stop = True

pack = joblib.load(MODEL)
model, cols = pack["model"], pack["cols"]
model.n_jobs = 1
df = pd.read_csv(out)
missing = [c for c in cols if c not in df.columns]
if missing:
    print(f"STOP: missing cols in dataset_live.csv: {missing}")
    sys.exit(2)

# 5. completed windows + gate
df = df[df["window_start_utc"] + 1.0 <= tmax - 1.0].copy()
kbps = (df["dl_bytes_per_s"] + df["ul_bytes_per_s"]).fillna(0) * 8 / 1e3
g = df[kbps > GATE_KBPS].copy()

# 6. predict
if len(g):
    g["pred"] = model.predict(g[cols].fillna(0.0))

# 7. per-UE vote
print(f"rows after tmax cut: {len(df)}, rows passing gate: {len(g)}")
print(f"{'cu_ue_id':>8} {'n':>4} {'du_doan':>8} {'nhan_that':>9} {'ket_qua':>8}")
for ue in sorted(df["cu_ue_id"].unique()):
    sub = df[df["cu_ue_id"] == ue].sort_values("window_start_utc")
    truth = sub["label_manifest"].iloc[0]
    gs = g[g["cu_ue_id"] == ue].sort_values("window_start_utc") if len(g) else g
    n = len(gs)
    if n >= 3:
        pred = gs["pred"].head(10).mode().iloc[0]
        res = "dung" if pred == truth else "sai"
    else:
        pred, res = "chua_du", "-"
    print(f"{ue:>8} {n:>4} {str(pred):>8} {str(truth):>9} {res:>8}")
sys.exit(2 if stop else 0)
