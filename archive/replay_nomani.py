#!/usr/bin/env python3
"""Replay build_dataset.py on a run with a synthetic (no-manifest) manifest and compare."""
import json, os, subprocess, sys
import numpy as np, pandas as pd, joblib

run = os.path.abspath(sys.argv[1])
tmp = f"/tmp/replay_{os.path.basename(run.rstrip('/'))}"
os.makedirs(tmp, exist_ok=True)
names = ["gmrp.db", "kpm_sst1.db", "kpm_sst2.db", "kpm_sst3.db", "gnb.log"]
for n in list(names):
    if n.endswith(".db"):
        names += [n + "-shm", n + "-wal"]
for n in names:
    src, dst = os.path.join(run, n), os.path.join(tmp, n)
    if os.path.exists(src):
        if os.path.lexists(dst):
            os.remove(dst)
        os.symlink(src, dst)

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

out = os.path.join(tmp, "dataset_nomani.csv")
r = subprocess.run([sys.executable, os.path.expanduser("~/thesis_final_one/run/tools/build_dataset.py"),
                    "--run-dir", tmp, "--out", out, "--report", os.path.join(tmp, "report.txt")])
if r.returncode != 0:
    print(f"build_dataset.py FAILED rc={r.returncode}")
    sys.exit(1)

cols = joblib.load("/home/henry/thesis_final_one/models/slice_clf_v1.joblib")["cols"]
a = pd.read_csv(os.path.join(run, "dataset.csv"))
a = a[a["phase"] == "traffic"]
b = pd.read_csv(out)
key = ["cu_ue_id", "window_start_utc"]
m = a.merge(b, on=key, suffixes=("_a", "_b"))
print("traffic rows (dataset.csv):", len(a))
print("matched rows:", len(m))
bad, maxd = [], 0.0
for c in cols:
    x, y = m[c + "_a"], m[c + "_b"]
    xn, yn = pd.to_numeric(x, errors="coerce"), pd.to_numeric(y, errors="coerce")
    both_nan = x.isna() & y.isna()
    eq = both_nan | (x == y) | np.isclose(xn, yn, rtol=0, atol=0, equal_nan=True)
    if not eq.all():
        d = (xn - yn).abs().max()
        bad.append((c, int((~eq).sum()), d))
        if pd.notna(d):
            maxd = max(maxd, d)
print("mismatched cols:", len(bad))
for c, k, d in bad:
    print(f"  {c}: {k} rows, max|diff|={d}")
print("max |diff|:", maxd)
