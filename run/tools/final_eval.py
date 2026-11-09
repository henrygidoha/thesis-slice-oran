#!/usr/bin/env python3
# usage: final_eval.py HARD.tsv PERM1.tsv [PERM2.tsv ...]   (NSHUF=50 mac dinh)
import sys, os, warnings, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import confusion_matrix
warnings.filterwarnings("ignore"); rng=np.random.RandomState(0)
def load(tsv,design):
    out=[]
    for l in list(open(tsv))[1:]:
        r=l.rstrip("\n").split("\t")
        if len(r)<4 or r[2]!="OK": continue
        f=os.path.join(r[3],"dataset_v2.csv")
        if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
        if os.path.exists(f): d=pd.read_csv(f); d["design"]=design; out.append(d)
        else: print("THIEU",f)
    return pd.concat(out,ignore_index=True)
raw=pd.concat([load(sys.argv[1],"hard")]+[load(p,"perm") for p in sys.argv[2:]],ignore_index=True)
df=raw[(raw.phase=="traffic")&(raw.label_agree.astype(str)!="False")&(raw.b_dt_ok.astype(str)=="True")].reset_index(drop=True)
print("hang",len(raw),"->",len(df),"| run",df.groupby("design").run_dir.nunique().to_dict())
df["y"]=df.label_manifest.astype(int); df["unit"]=df.run_dir.astype(str)+"_"+df.cu_ue_id.astype(str)
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio","design","y","unit"}
num=lambda c: pd.api.types.is_numeric_dtype(df[c])
base=[c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples","b_")) and num(c)]
bur=[c for c in df.columns if c.startswith("b_") and c!="b_dt_ok" and num(c)]
rate=[c for c in ("dl_bytes_per_s","ul_bytes_per_s","dl_pkt_per_s","ul_pkt_per_s") if c in base]
size=[c for c in ("dl_mean_pkt_size","ul_mean_pkt_size") if c in base]
mac=[c for c in ("d_dl_aggr_tbs","d_ul_aggr_tbs","d_dl_aggr_sdus","d_ul_aggr_sdus","d_dl_aggr_prb","d_ul_aggr_prb","d_dl_harq_round0","d_ul_harq_round0","phr_mean","bsr_mean","bsr_max","dl_curr_tbs_mean","dl_curr_tbs_max","dl_sched_rb_mean") if c in base]
sets={"base":base,"base+burst":base+bur,"chi_toc_do":rate,"chi_kich_thuoc":size,"chi_MAC":mac}
med={c:df[c].median() for c in size}
def feats(d,cols,imp=False):
    X=d[cols].copy()
    if imp:
        for c in size:
            if c in X: X[c]=X[c].fillna(med[c])
    return X.fillna(0.0)
RF=lambda n=150: RandomForestClassifier(n_estimators=n,random_state=0,n_jobs=-1)
def fit_pred(tr,te,cols,imp=False,n=150): return RF(n).fit(feats(tr,cols,imp),tr.y).predict(feats(te,cols,imp))
def cv_pred(d,cols,imp=False,n=150):
    p=np.zeros(len(d),int)
    for a,b in GroupKFold(5).split(d,d.y,d.run_dir): p[b]=fit_pred(d.iloc[a],d.iloc[b],cols,imp,n)
    return p
def units(d,p): return pd.DataFrame({"run":d.run_dir.values,"ok":(p==d.y.values)}).assign(u=d.unit.values).groupby(["run","u"]).ok.mean().reset_index()
def ci(u,B=2000):
    runs=u.run.unique(); g={r:u.ok[u.run==r].values for r in runs}
    s=[np.concatenate([g[r] for r in rng.choice(runs,len(runs))]).mean() for _ in range(B)]
    return f"{u.ok.mean():.3f} CI_theo_run[{np.percentile(s,2.5):.3f},{np.percentile(s,97.5):.3f}] ({len(u)} don vi,{u.run.nunique()} run)"
H=df[df.design=="hard"].reset_index(drop=True); P=df[df.design=="perm"].reset_index(drop=True)
print("\nCheo cu_ue_id x nhan (HOAN VI; neu hoan vi deu, moi o ~ bang nhau):\n",pd.crosstab(P.cu_ue_id,P.y))
print("\nHuong x profile (HOAN VI):\n",pd.crosstab(P.profile,P.meta_direction) if "meta_direction" in P else "khong co meta_direction")
for name,cols in sets.items():
    for imp in ((False,True) if name=="base" else (False,)):
        tag=name+(" [NaN->trung vi]" if imp else "")
        print(f"\n== {tag} ==")
        print("  CV gan cung        :",ci(units(H,cv_pred(H,cols,imp))))
        ph=fit_pred(H,P,cols,imp); print("  train gan cung->hoan vi:",ci(units(P,ph)))
        print("  CV hoan vi         :",ci(units(P,cv_pred(P,cols,imp))))
        print("  train hoan vi->gan cung:",ci(units(H,fit_pred(P,H,cols,imp))))
        if name=="base" and not imp: print("  nham lan hard->perm (hang=that 1,2,3):",confusion_matrix(P.y,ph,labels=[1,2,3]).tolist())
N=int(os.environ.get("NSHUF","50")); acc=[]
ul=P.groupby("unit").y.first(); 
for i in range(N):
    perm=dict(zip(ul.index,rng.permutation(ul.values))); Q=P.copy(); Q["y"]=Q.unit.map(perm).astype(int)
    acc.append((cv_pred(Q,base,n=50)==Q.y.values).mean())
print(f"\nBASELINE xao nhan theo don vi ({N} lan, CV hoan vi, base): {np.mean(acc):.3f} +- {np.std(acc):.3f}  [2.5%,97.5%]=[{np.percentile(acc,2.5):.3f},{np.percentile(acc,97.5):.3f}]")
