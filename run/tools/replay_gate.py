#!/usr/bin/env python3
# usage: replay_gate.py [THR_kbps]   (mac dinh 5.0, chon truoc)
import os, sys, numpy as np, pandas as pd, joblib, warnings
warnings.filterwarnings("ignore")
ROOT=os.path.expanduser("~/thesis_final_one")
PERM=f"{ROOT}/run/data/batch_20261031_135310/batch_log.tsv"
THR=float(sys.argv[1]) if len(sys.argv)>1 else 5.0
M=joblib.load(f"{ROOT}/models/slice_clf_v1.joblib"); rf,cols=M["model"],M["cols"]
out=[]
for l in list(open(PERM))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    f=os.path.join(r[3],"dataset_v2.csv")
    if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
    out.append(pd.read_csv(f))
d=pd.concat(out,ignore_index=True)
d=d[d.label_agree.astype(str)!="False"].reset_index(drop=True)
d["y"]=d.label_manifest.astype(int); d["unit"]=d.run_dir.astype(str)+"_"+d.cu_ue_id.astype(str)
d["kbps"]=(d.dl_bytes_per_s.fillna(0)+d.ul_bytes_per_s.fillna(0))*8/1e3
d["gate"]=d.kbps>THR
d["pred"]=rf.predict(d[cols].fillna(0.0)); d["ok"]=d.pred==d.y
print(f"NGUONG={THR} kbit/s | {d.run_dir.nunique()} run, {d.unit.nunique()} don vi, {len(d)} hang")
for ph in ("traffic","edge"):
    s=d[d.phase==ph]; g=s[s.gate]
    print(f"phase={ph:8s} hang={len(s):5d} qua_nguong={len(g):5d} ({100*len(g)/max(len(s),1):.1f}%)  acc_hang_qua_nguong={g.ok.mean() if len(g) else float('nan'):.3f}")
g=d[d.gate]; print(f"tat ca hang qua nguong: {len(g)}  acc_hang={g.ok.mean():.3f}")
def vote(x):
    v=x.groupby("unit").agg(y=("y","first"),p=("pred",lambda s:s.mode()[0]),n=("pred","size")); return (v.y==v.p).mean(),len(v),int(v.n.min())
a,n,mn=vote(d[(d.phase=="traffic")&d.gate]); print(f"bo phieu theo don vi, chi phase traffic : acc={a:.3f} ({n} don vi, min {mn} cua so)")
a,n,mn=vote(g); print(f"bo phieu theo don vi, moi cua so qua nguong: acc={a:.3f} ({n} don vi, min {mn} cua so)")
