#!/usr/bin/env python3
# usage: train_eval.py <batch_log.tsv>
import sys, os, warnings
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score, f1_score, confusion_matrix
warnings.filterwarnings("ignore")
rows=[l.rstrip("\n").split("\t") for l in open(sys.argv[1])][1:]
frames=[pd.read_csv(os.path.join(r[3],"dataset.csv")) for r in rows if r[2]=="OK" and os.path.exists(os.path.join(r[3],"dataset.csv"))]
df=pd.concat(frames,ignore_index=True)
print("tong hang",len(df),"so run",df.run_dir.nunique())
df=df[(df.phase=="traffic")&(df.label_agree.astype(str)!="False")].copy()
y=df.label_manifest.astype(int).values; g=df.run_dir.values
print("hang traffic",len(df),"theo lop",dict(zip(*np.unique(y,return_counts=True))))
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio"}
cols=[c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples"))
      and pd.api.types.is_numeric_dtype(df[c])]
X=df[cols].fillna(0.0)
print("so dac trung",len(cols)); print(cols)
tot=(df.dl_bytes_per_s.fillna(0)+df.ul_bytes_per_s.fillna(0))
print("\nTong byte/s theo lop (p5/p50/p95):")
for k in (1,2,3): print(" sst",k,[round(v) for v in np.percentile(tot[y==k],[5,50,95])])
if "meta_direction" in df: print("\nHuong theo profile:\n",pd.crosstab(df.profile,df.meta_direction))
rate=[c for c in ("dl_bytes_per_s","ul_bytes_per_s","dl_pkt_per_s","ul_pkt_per_s") if c in cols]
size=[c for c in ("dl_mean_pkt_size","ul_mean_pkt_size") if c in cols]
mac=[c for c in ("d_dl_aggr_tbs","d_ul_aggr_tbs","d_dl_aggr_sdus","d_ul_aggr_sdus","d_dl_aggr_prb","d_ul_aggr_prb",
     "d_dl_harq_round0","d_ul_harq_round0","phr_mean","bsr_mean","bsr_max","dl_curr_tbs_mean","dl_curr_tbs_max","dl_sched_rb_mean") if c in cols]
sets={"tat_ca":cols,"chi_toc_do":rate,"chi_kich_thuoc_goi":size,"chi_MAC":mac}
models={"LogReg":lambda:make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000)),
        "RF":lambda:RandomForestClassifier(n_estimators=200,random_state=0,n_jobs=-1)}
cv=GroupKFold(n_splits=5)
def run(Xs,yy,mk):
    acc=[];f1=[];cm=np.zeros((3,3),int)
    for tr,te in cv.split(Xs,yy,g):
        m=mk().fit(Xs.iloc[tr],yy[tr]); p=m.predict(Xs.iloc[te])
        acc.append(accuracy_score(yy[te],p)); f1.append(f1_score(yy[te],p,average="macro"))
        cm+=confusion_matrix(yy[te],p,labels=[1,2,3])
    return np.mean(acc),np.std(acc),np.mean(f1),cm
print("\n=== Ket qua (GroupKFold 5 theo run) ===")
for sn,sc in sets.items():
    for mn,mk in models.items():
        a,s,f,cm=run(X[sc],y,mk)
        print(f"{sn:20s} {mn:7s} acc={a:.3f}+-{s:.3f} macroF1={f:.3f}")
        if sn in("tat_ca","chi_kich_thuoc_goi") and mn=="RF": print("  nhamlan (hang=that sst1,2,3):\n ",cm.tolist())
rng=np.random.RandomState(0); ys=rng.permutation(y)
a,s,f,_=run(X[cols],ys,models["RF"])
print(f"\nBASELINE xao nhan (RF, tat ca): acc={a:.3f}+-{s:.3f}  (ky vong ~0.33)")
