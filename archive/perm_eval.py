#!/usr/bin/env python3
# usage: perm_eval.py <batch_log_gan_cung> <batch_log_hoan_vi_1> [<batch_log_hoan_vi_2> ...]
import sys,os,warnings,numpy as np,pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import confusion_matrix
warnings.filterwarnings("ignore")
def load(logs):
    fr=[]
    for lg in logs:
        for l in list(open(lg))[1:]:
            r=l.rstrip("\n").split("\t")
            if len(r)>=4 and r[2]=="OK":
                for n in ("dataset_v2.csv","dataset.csv"):
                    p=os.path.join(r[3],n)
                    if os.path.exists(p): fr.append(pd.read_csv(p)); break
    d=pd.concat(fr,ignore_index=True)
    d=d[(d.phase=="traffic")&(d.label_agree.astype(str)!="False")]
    if "b_dt_ok" in d: d=d[d.b_dt_ok.astype(str)!="False"]
    return d.reset_index(drop=True)
A=load([sys.argv[1]]); B=load(sys.argv[2:])
yA=A.label_manifest.astype(int).values; yB=B.label_manifest.astype(int).values
unit=lambda d:(d.run_dir.astype(str)+"_"+d.cu_ue_id.astype(str)).values
print("GAN CUNG: run",A.run_dir.nunique(),"hang",len(A),"| HOAN VI: run",B.run_dir.nunique(),"hang",len(B),"don vi",len(set(unit(B))))
print("\nBang cheo cu_ue_id (thu tu attach) x nhan:\n gan cung:\n",pd.crosstab(A.cu_ue_id,A.label_manifest),"\n hoan vi:\n",pd.crosstab(B.cu_ue_id,B.label_manifest))
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio"}
base=[c for c in A.columns if c in B.columns and c not in ex and not c.startswith(("label_","meta_","n_samples","b_")) and pd.api.types.is_numeric_dtype(A[c])]
pick=lambda L:[c for c in L if c in base]
sets={"base":base,
 "chi_toc_do":pick(["dl_bytes_per_s","ul_bytes_per_s","dl_pkt_per_s","ul_pkt_per_s"]),
 "chi_kich_thuoc_goi":pick(["dl_mean_pkt_size","ul_mean_pkt_size"]),
 "chi_MAC":pick(["d_dl_aggr_tbs","d_ul_aggr_tbs","d_dl_aggr_sdus","d_ul_aggr_sdus","d_dl_aggr_prb","d_ul_aggr_prb","d_dl_harq_round0","d_ul_harq_round0","phr_mean","bsr_mean","bsr_max","dl_curr_tbs_mean","dl_curr_tbs_max","dl_sched_rb_mean"])}
RF=lambda:RandomForestClassifier(n_estimators=200,random_state=0,n_jobs=-1)
rng=np.random.RandomState(0)
def ua(d,pred,y): return pd.Series((pred==y).astype(float)).groupby(unit(d)).mean()
def ci(s):
    v=s.values; bs=[v[rng.randint(0,len(v),len(v))].mean() for _ in range(2000)]
    return v.mean(),np.percentile(bs,2.5),np.percentile(bs,97.5)
print("\n=== In-distribution (GroupKFold 5 theo run, chi gan cung) ===")
for sn,cs in sets.items():
    X=A[cs].fillna(0.0); a=[]
    for tr,te in GroupKFold(5).split(X,yA,A.run_dir.values):
        a.append((RF().fit(X.iloc[tr],yA[tr]).predict(X.iloc[te])==yA[te]).mean())
    print(f"{sn:20s} acc={np.mean(a):.3f}+-{np.std(a):.3f}")
print("\n=== TRAIN gan cung -> TEST hoan vi (acc theo don vi (run,UE), 95% CI bootstrap) ===")
preds={}
for sn,cs in sets.items():
    p=RF().fit(A[cs].fillna(0.0),yA).predict(B[cs].fillna(0.0)); preds[sn]=p
    m,lo,hi=ci(ua(B,p,yB)); print(f"{sn:20s} acc={m:.3f} CI[{lo:.3f},{hi:.3f}] hang={((p==yB).mean()):.3f}")
print("nham lan (base; hang=that sst1,2,3):",confusion_matrix(yB,preds['base'],labels=[1,2,3]).tolist())
uB=unit(B); lab=pd.Series(yB,index=uB).groupby(level=0).first()
pm=dict(zip(lab.index,np.random.RandomState(1).permutation(lab.values))); ysh=np.array([pm[u] for u in uB]).astype(int)
m,lo,hi=ci(ua(B,preds["base"],ysh)); print(f"BASELINE xao nhan theo don vi (base): acc={m:.3f} CI[{lo:.3f},{hi:.3f}]  (ky vong ~0.33)")
if B.run_dir.nunique()>=10:
    print("\n=== TRAIN hoan vi -> TEST gan cung (chieu nguoc) ===")
    for sn,cs in sets.items():
        p=RF().fit(B[cs].fillna(0.0),yB).predict(A[cs].fillna(0.0)); m,lo,hi=ci(ua(A,p,yA)); print(f"{sn:20s} acc={m:.3f} CI[{lo:.3f},{hi:.3f}]")
