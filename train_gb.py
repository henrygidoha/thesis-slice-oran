#!/usr/bin/env python3
"""Train GradientBoostingClassifier(random_state=0) on the 30 training runs, same row filter and
33 features as slice_clf_v1; save in the same pack format so existing scripts can load it.
Usage: cp train_gb.py ~/thesis_final_one/run/tools/ && python3 run/tools/train_gb.py"""
import joblib, hashlib, os, pandas as pd
from sklearn.ensemble import GradientBoostingClassifier

ROOT = "/home/henry/thesis_final_one"
TRAIN_TSV = f"{ROOT}/run/data/batch_20261029_223406/batch_log.tsv"
v1 = joblib.load(f"{ROOT}/models/slice_clf_v1.joblib"); cols = v1["cols"]
print("pack keys of v1:", list(v1.keys()), "| n cols:", len(cols))

dfs = []
for l in open(TRAIN_TSV).readlines()[1:]:
    p = l.strip().split("\t")
    if len(p) >= 4 and p[2] == "OK":
        f = os.path.join(p[3], "dataset_v2.csv")
        if not os.path.exists(f): f = os.path.join(p[3], "dataset.csv")
        d = pd.read_csv(f); d["run_dir"] = os.path.basename(p[3]); dfs.append(d)
raw = pd.concat(dfs, ignore_index=True)
tr = raw[(raw.phase == "traffic") & (raw.label_agree.astype(str) != "False") & (raw.b_dt_ok.astype(str) == "True")]
print("runs", raw.run_dir.nunique(), "| training windows", len(tr), "(EXPECT 30 runs, 4749 windows)")

X = tr[cols].fillna(0.0); y = tr.label_manifest.astype(int)
gb = GradientBoostingClassifier(random_state=0).fit(X, y)
pack = dict(v1); pack["model"] = gb; pack["name"] = "slice_clf_gb"
out = f"{ROOT}/models/slice_clf_gb.joblib"; joblib.dump(pack, out)
sha = hashlib.sha256(open(out, "rb").read()).hexdigest()
assert (joblib.load(out)["model"].predict(X) == gb.predict(X)).all()
print("saved", out); print("sha256", sha)
print("\nten largest importances:")
for v, n in sorted(zip(gb.feature_importances_, cols), reverse=True)[:10]: print(round(v, 3), n)
open(f"{ROOT}/results/gb_hashes.out", "a").write(f"slice_clf_gb.joblib sha256={sha} GradientBoostingClassifier(random_state=0) windows={len(tr)}\n")
