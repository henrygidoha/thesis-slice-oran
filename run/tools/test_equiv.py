#!/usr/bin/env python3
"""Sinh du lieu kiem tra tuong duong C<->Python cho RF.
Bo loc giong het run/tools/tie_count.py (batch_log.tsv: status==OK; dataset_v2.csv, neu khong co thi dataset.csv;
label_agree != False), fillna(0.0), ep float32.
Ghi run/tools/rf_c/: feat.bin (int32 N, int32 F, float32 N*F), py_label.bin (int32 N, int32 label[N]),
py_prob.bin (int32 N, int32 3, float64 N*3), rows_meta.csv."""
import os, sys, hashlib, numpy as np, pandas as pd, joblib, warnings
warnings.filterwarnings("ignore")
ROOT = os.path.expanduser("~/thesis_final_one")
PERM = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/run/data/batch_20261031_135310/batch_log.tsv"
OUT = f"{ROOT}/run/tools/rf_c"
MODEL = f"{ROOT}/models/slice_clf_v1.joblib"
M = joblib.load(MODEL); rf, cols = M["model"], M["cols"]

out, src = [], []
for l in list(open(PERM))[1:]:
    r = l.rstrip("\n").split("\t")
    if len(r) < 4 or r[2] != "OK": continue
    f = os.path.join(r[3], "dataset_v2.csv")
    if not os.path.exists(f): f = os.path.join(r[3], "dataset.csv")
    src.append(f); out.append(pd.read_csv(f))
d = pd.concat(out, ignore_index=True); d = d[d.label_agree.astype(str) != "False"].reset_index(drop=True)

X = d[cols].fillna(0.0).to_numpy(dtype=np.float32)
Xdf = pd.DataFrame(X, columns=cols)
lab = rf.predict(Xdf).astype(np.int32)
prob = rf.predict_proba(Xdf).astype(np.float64)
N, F = X.shape

def w(name, shape, a):
    with open(f"{OUT}/{name}", "wb") as fh:
        np.asarray(shape, dtype=np.int32).tofile(fh); np.ascontiguousarray(a).tofile(fh)
w("feat.bin", [N, F], X); w("py_label.bin", [N], lab); w("py_prob.bin", [N, 3], prob)
d[["run_dir", "cu_ue_id", "window_start_utc"]].to_csv(f"{OUT}/rows_meta.csv", index_label="row")

n_v2 = sum(s.endswith("dataset_v2.csv") for s in src)
print(f"runs={len(src)} (dataset_v2.csv: {n_v2}, dataset.csv fallback: {len(src)-n_v2})")
print(f"rows={N} features={F} classes={list(rf.classes_)} label_counts={dict(zip(*np.unique(lab, return_counts=True)))}")
print("sha256", hashlib.sha256(open(MODEL, "rb").read()).hexdigest())
