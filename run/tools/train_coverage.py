#!/usr/bin/env python3
import os, pandas as pd, warnings
warnings.filterwarnings("ignore")
ROOT=os.path.expanduser("~/thesis_final_one"); D=f"{ROOT}/run/data"
HARD=f"{D}/batch_20261029_223406/batch_log.tsv"; PERM=f"{D}/batch_20261031_135310/batch_log.tsv"
def load(tsv,design):
    out=[]
    for l in list(open(tsv))[1:]:
        r=l.rstrip("\n").split("\t")
        if len(r)<4 or r[2]!="OK": continue
        f=os.path.join(r[3],"dataset_v2.csv")
        if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
        x=pd.read_csv(f); x["design"]=design; out.append(x)
    return pd.concat(out,ignore_index=True)
d=pd.concat([load(HARD,"hard"),load(PERM,"perm")],ignore_index=True)
d=d[(d.phase=="traffic")&(d.label_agree.astype(str)!="False")&(d.b_dt_ok.astype(str)=="True")].copy()
d["unit"]=d.run_dir.astype(str).str[-30:]+"_"+d.cu_ue_id.astype(str)
u=d.groupby("unit").agg(design=("design","first"),profile=("profile","first"),dir=("meta_direction","first"),rate=("meta_rate_kbps","first"),pkt=("meta_pkt_len","first")).reset_index()
u["rate"]=pd.to_numeric(u.rate); u["pkt"]=pd.to_numeric(u.pkt)
H=u[u.design=="hard"]; P=u[u.design=="perm"]
for nm,x in (("TRAIN",H),("TEST",P)): print(nm,"- so don vi theo profile x huong:\n",pd.crosstab(x.profile,x.dir),"\n")
t=lambda x:sorted(x[["rate","pkt","dir"]].itertuples(index=False,name=None))
print("TRAIN eMBB huong UL (rate,pkt,dir):",t(H[(H.profile=="embb")&(H.dir=="ul")]))
print("TRAIN URLLC goi<=100 (rate,pkt,dir):",t(H[(H.profile=="urllc")&(H.pkt<=100)]))
print("TRAIN mMTC khong-UL (rate,pkt,dir):",t(H[(H.profile=="mmtc")&(H.dir!="ul")]))
