#!/usr/bin/env python3
import os, numpy as np, pandas as pd, joblib, warnings
warnings.filterwarnings("ignore")
ROOT=os.path.expanduser("~/thesis_final_one")
PERM=f"{ROOT}/run/data/batch_20261031_135310/batch_log.tsv"
M=joblib.load(f"{ROOT}/models/slice_clf_v1.joblib"); rf,cols=M["model"],M["cols"]
out=[]
for l in list(open(PERM))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    f=os.path.join(r[3],"dataset_v2.csv")
    if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
    out.append(pd.read_csv(f))
d=pd.concat(out,ignore_index=True)
d=d[(d.phase=="traffic")&(d.label_agree.astype(str)!="False")&(d.b_dt_ok.astype(str)=="True")].reset_index(drop=True)
d["y"]=d.label_manifest.astype(int); d["unit"]=d.run_dir.astype(str).str[-30:]+"_"+d.cu_ue_id.astype(str)
d["pred"]=rf.predict(d[cols].fillna(0.0)); d["ok"]=d.pred==d.y
u=d.groupby("unit").agg(profile=("profile","first"),y=("y","first"),pred=("pred",lambda s:s.mode()[0]),acc=("ok","mean"),
    dir=("meta_direction","first"),rate=("meta_rate_kbps","first"),pkt=("meta_pkt_len","first"),n=("ok","size")).reset_index()
pd.set_option("display.width",200)
bad=u[u.acc<1].sort_values(["y","unit"]); print("DON VI SAI/PHAN SAI:\n",bad.to_string(index=False))
print("\nPHAN BO (rate kbps, pkt len) theo lop cua don vi DUNG:")
print(u[u.acc==1].groupby("profile")[["rate","pkt"]].agg(["min","median","max"]).to_string())
bad.to_csv(f"{ROOT}/results/don_vi_sai.csv",index=False)
