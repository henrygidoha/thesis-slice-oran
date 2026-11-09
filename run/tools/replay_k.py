#!/usr/bin/env python3
import os, numpy as np, pandas as pd, joblib, warnings
warnings.filterwarnings("ignore"); rng=np.random.RandomState(0)
ROOT=os.path.expanduser("~/thesis_final_one"); THR=5.0
PERM=f"{ROOT}/run/data/batch_20261031_135310/batch_log.tsv"
M=joblib.load(f"{ROOT}/models/slice_clf_v1.joblib"); rf,cols=M["model"],M["cols"]
out=[]
for l in list(open(PERM))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    f=os.path.join(r[3],"dataset_v2.csv")
    if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
    out.append(pd.read_csv(f))
d=pd.concat(out,ignore_index=True); d=d[d.label_agree.astype(str)!="False"].reset_index(drop=True)
d["y"]=d.label_manifest.astype(int); d["unit"]=d.run_dir.astype(str)+"_"+d.cu_ue_id.astype(str)
d["kbps"]=(d.dl_bytes_per_s.fillna(0)+d.ul_bytes_per_s.fillna(0))*8/1e3
d["pred"]=rf.predict(d[cols].fillna(0.0))
g=d[d.kbps>THR].sort_values(["unit","window_start_utc"]).copy(); g["rank"]=g.groupby("unit").cumcount()
print(f"NGUONG={THR} kbit/s | {g.unit.nunique()} don vi, {g.run_dir.nunique()} run | cua so qua cong/don vi: min {g.groupby('unit').size().min()}")
for k in (1,3,5,10,20,60):
    s=g[g["rank"]<k]
    v=s.groupby("unit").agg(run=("run_dir","first"),y=("y","first"),p=("pred",lambda x:x.mode()[0]))
    ok=(v.y==v.p).astype(float); runs=v.run.unique(); grp={r:ok[v.run==r].values for r in runs}
    bs=[np.concatenate([grp[r] for r in rng.choice(runs,len(runs))]).mean() for _ in range(2000)]
    print(f"k={k:3d}  acc_don_vi={ok.mean():.3f}  CI_theo_run[{np.percentile(bs,2.5):.3f},{np.percentile(bs,97.5):.3f}]  ({len(v)} don vi)")
