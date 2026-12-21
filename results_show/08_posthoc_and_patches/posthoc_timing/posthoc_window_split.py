#!/usr/bin/env python3
import os, warnings
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold, StratifiedKFold

warnings.filterwarnings("ignore")

ROOT = os.path.expanduser("~/thesis_final_one")
D = f"{ROOT}/run/data"
HARD = f"{D}/batch_20261029_223406/batch_log.tsv"
PERM = f"{D}/batch_20261031_135310/batch_log.tsv"

def load(tsv, design):
    out = []
    for l in list(open(tsv))[1:]:
        r = l.rstrip("\n").split("\t")
        if len(r) < 4 or r[2] != "OK":
            continue
        f = os.path.join(r[3], "dataset_v2.csv")
        if not os.path.exists(f):
            f = os.path.join(r[3], "dataset.csv")
        if os.path.exists(f):
            d = pd.read_csv(f)
            d["design"] = design
            out.append(d)
    return pd.concat(out, ignore_index=True)

raw = pd.concat([load(HARD, "hard"), load(PERM, "perm")], ignore_index=True)
df = raw[
    (raw.phase == "traffic")
    & (raw.label_agree.astype(str) != "False")
    & (raw.b_dt_ok.astype(str) == "True")
].reset_index(drop=True)

df["y"] = df.label_manifest.astype(int)
df["unit"] = df.run_dir.astype(str) + "_" + df.cu_ue_id.astype(str)

ex = {
    "run_dir", "window_start_utc", "cu_ue_id", "rnti_dec", "amf_ue_ngap_id",
    "profile", "phase", "dl_ul_ratio", "design", "y", "unit",
}
base = [
    c for c in df.columns
    if c not in ex
    and not c.startswith(("label_", "meta_", "n_samples", "b_"))
    and pd.api.types.is_numeric_dtype(df[c])
]

H = df[df.design == "hard"].reset_index(drop=True)
P = df[df.design == "perm"].reset_index(drop=True)
ALL = df.reset_index(drop=True)

def rf_fit_pred(tr, te):
    clf = RandomForestClassifier(n_estimators=150, random_state=0, n_jobs=-1)
    clf.fit(tr[base].fillna(0.0), tr.y)
    return clf.predict(te[base].fillna(0.0))

def eval_split(d, splits):
    p = np.zeros(len(d), int)
    for tr_idx, te_idx in splits:
        p[te_idx] = rf_fit_pred(d.iloc[tr_idx], d.iloc[te_idx])
    win_acc = (p == d.y.values).mean()
    tmp = pd.DataFrame({"run": d.run_dir.values, "u": d.unit.values, "y": d.y.values, "p": p})
    tmp["ok"] = (tmp.p == tmp.y)
    unit_mean = tmp.groupby(["run", "u"]).ok.mean().mean()
    vote = tmp.groupby(["run", "u"]).agg(
        y=("y", "first"),
        p=("p", lambda s: s.mode().iloc[0]),
    )
    vote_ok = int((vote.p == vote.y).sum())
    vote_n = len(vote)
    return win_acc, unit_mean, vote_ok, vote_n

print(f"n_features={len(base)} | H: {H.run_dir.nunique()} runs, {len(H)} windows, {H.unit.nunique()} units | P: {P.run_dir.nunique()} runs, {len(P)} windows, {P.unit.nunique()} units")
print()

for name, sub in [("HARD (30 runs)", H), ("PERM (18 runs)", P), ("HARD+PERM (48 runs)", ALL)]:
    g_res = eval_split(sub, GroupKFold(5).split(sub, sub.y, sub.run_dir))
    r_res = eval_split(sub, StratifiedKFold(5, shuffle=True, random_state=0).split(sub, sub.y))
    print(f"=== {name} ===")
    print(f"  Run-level GroupKFold(5)      : win_acc={g_res[0]:.4f} | unit_mean={g_res[1]:.4f} | unit_vote={g_res[2]}/{g_res[3]} ({g_res[2]/g_res[3]:.4f})")
    print(f"  Random-window StratifiedKF(5): win_acc={r_res[0]:.4f} | unit_mean={r_res[1]:.4f} | unit_vote={r_res[2]}/{r_res[3]} ({r_res[2]/r_res[3]:.4f})")
    print(f"  Delta (window - run)         : win_acc={r_res[0]-g_res[0]:+.4f} | unit_mean={r_res[1]-g_res[1]:+.4f} | unit_vote={r_res[2]-g_res[2]:+d} units")
    print()

# Cross-design reference (train hard -> test perm)
p_hp = rf_fit_pred(H, P)
tmp = pd.DataFrame({"run": P.run_dir.values, "u": P.unit.values, "y": P.y.values, "p": p_hp})
tmp["ok"] = (tmp.p == tmp.y)
vote = tmp.groupby(["run", "u"]).agg(y=("y", "first"), p=("p", lambda s: s.mode().iloc[0]))
print("=== Reference: Train HARD (30) -> Test PERM (18) ===")
print(f"  win_acc={(p_hp == P.y.values).mean():.4f} | unit_mean={tmp.groupby(['run','u']).ok.mean().mean():.4f} | unit_vote={int((vote.p==vote.y).sum())}/{len(vote)} ({(vote.p==vote.y).mean():.4f})")
