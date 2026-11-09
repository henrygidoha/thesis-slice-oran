#!/usr/bin/env python3
import os, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
ROOT=os.path.expanduser("~/thesis_final_one"); D=f"{ROOT}/run/data"
HARD=f"{D}/batch_20261029_223406/batch_log.tsv"; PERM=f"{D}/batch_20261031_135310/batch_log.tsv"
NAME={1:"embb",2:"urllc",3:"mmtc"}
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
d["kbps"]=(d.dl_bytes_per_s.fillna(0)+d.ul_bytes_per_s.fillna(0))*8/1e3
u=d.groupby("unit").agg(design=("design","first"),profile=("profile","first"),dir=("meta_direction","first"),
    rate=("meta_rate_kbps","first"),pkt=("meta_pkt_len","first"),kbps_med=("kbps","median")).reset_index()
u["rate"]=pd.to_numeric(u.rate); u["pkt"]=pd.to_numeric(u.pkt)
H=u[u.design=="hard"]; P=u[u.design=="perm"]
pd.set_option("display.width",200)
print("TRAIN (30 run hard): so don vi va khoang tham so theo profile")
print(H.groupby("profile")[["rate","pkt"]].agg(["count","min","median","max"]).to_string())
print("\nTEST (18 run perm):")
print(P.groupby("profile")[["rate","pkt"]].agg(["count","min","median","max"]).to_string())
bad=pd.read_csv(f"{ROOT}/results/don_vi_sai.csv")
for _,b in bad.iterrows():
    x=P[P.unit==b.unit].iloc[0]
    dist=np.hypot(np.log10(H.rate/x.rate),np.log10(H.pkt/x.pkt)); nn=H.assign(dist=dist).nsmallest(5,"dist")
    print(f"\n{b.unit}: that={x.profile} doan={NAME[int(b.pred)]} huong={x['dir']} cau_hinh rate={x.rate:.0f} pkt={x.pkt:.0f} | do_duoc kbps_median={x.kbps_med:.0f}")
    print("   5 don vi train gan nhat:",nn.profile.value_counts().to_dict(),"| khoang cach",nn.dist.round(2).tolist())
