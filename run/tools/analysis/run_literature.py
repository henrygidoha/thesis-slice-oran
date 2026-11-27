#!/usr/bin/env python3
import os, warnings
import numpy as np, pandas as pd, joblib
from scipy.stats import beta
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from lightgbm import LGBMClassifier
warnings.filterwarnings("ignore")
ROOT="/home/henry/thesis_final_one"; D=ROOT+"/run/data"
TRAIN=D+"/batch_20261029_223406/batch_log.tsv"
SETS={"perm18":D+"/batch_20261031_135310/batch_log.tsv","new18":D+"/batch_20261110_140447/batch_log.tsv"}
GATE=5.0; RS=0
pack=joblib.load(ROOT+"/models/slice_clf_v1.joblib"); v1=pack["model"]; base=pack["cols"]
MAC=["d_dl_aggr_tbs","d_ul_aggr_tbs","d_dl_aggr_sdus","d_ul_aggr_sdus","d_dl_aggr_prb","d_ul_aggr_prb","d_dl_harq_round0","d_ul_harq_round0","phr_mean","bsr_mean","bsr_max","dl_curr_tbs_mean","dl_curr_tbs_max","dl_sched_rb_mean"]
ROLL=["d_dl_aggr_tbs","d_ul_aggr_tbs","d_dl_aggr_prb","d_ul_aggr_prb","d_dl_harq_round0","dl_curr_tbs_mean"]
assert all(c in base for c in MAC)
RC=[c+s for c in ROLL for s in ("_rmean","_rstd")]
def load(tsv):
    dfs=[]
    for line in open(tsv).readlines()[1:]:
        p=line.strip().split("\t")
        if len(p)>=4 and p[2]=="OK":
            f=os.path.join(p[3],"dataset_v2.csv")
            if not os.path.exists(f): f=os.path.join(p[3],"dataset.csv")
            d=pd.read_csv(f); d["run_dir"]=os.path.basename(p[3]); dfs.append(d)
    return add_roll(pd.concat(dfs,ignore_index=True))
def add_roll(df):
    df=df.sort_values(["run_dir","cu_ue_id","window_start_utc"]).copy()
    g=df.groupby(["run_dir","cu_ue_id"])
    for c in ROLL:
        r=g[c].rolling(3,min_periods=1)
        df[c+"_rmean"]=r.mean().reset_index(level=[0,1],drop=True)
        df[c+"_rstd"]=r.std().reset_index(level=[0,1],drop=True).fillna(0.0)
    return df
tr=load(TRAIN)
bf=(tr.phase=="traffic")&(tr.label_agree.astype(str)!="False")
cands={"!=False":bf&(tr.b_dt_ok.astype(str)!="False"),"==True":bf&(tr.b_dt_ok.astype(str)=="True")}
trc=None
for k,m in cands.items():
    if int(m.sum())==4749: trc=tr[m]; break
assert trc is not None, {k:int(m.sum()) for k,m in cands.items()}
y=trc["label_manifest"].astype(int)
def decide(df,m,cols,scaler=None):
    kb=(df["dl_bytes_per_s"].fillna(0)+df["ul_bytes_per_s"].fillna(0))*8/1e3
    g=df[kb>GATE].copy()
    X=g[cols].fillna(0.0)
    if scaler is not None: X=scaler.transform(X)
    P=m.predict_proba(X); g["pred"]=m.classes_[np.argmax(P,axis=1)]
    for i,c in enumerate(m.classes_): g[f"prob_{c}"]=P[:,i]
    res={}
    for (r,c),grp in df.groupby(["run_dir","cu_ue_id"]):
        yt=int(grp["label_manifest"].iloc[0])
        gs=g[(g.run_dir==r)&(g.cu_ue_id==c)].sort_values("window_start_utc")
        if len(gs)>=3:
            sub=gs.head(10); vc=sub["pred"].value_counts().to_dict()
            votes={k:vc.get(k,0) for k in (1,2,3)}; mv=max(votes.values())
            cd=[k for k,v in votes.items() if v==mv]
            pred=cd[0] if len(cd)==1 else max(cd,key=lambda k:sub[f"prob_{k}"].mean() if f"prob_{k}" in sub else 0.0)
        else: pred=-1
        res[(r,c)]=(yt,pred)
    return res
def q5(df):
    out={}
    for (r,c),g in df.groupby(["run_dir","cu_ue_id"]):
        q=pd.to_numeric(g["label_5qi"],errors="coerce").dropna()
        out[(r,c)]=(int(g["label_manifest"].iloc[0]),{9:1,7:2,8:3}.get(int(q.mode().iloc[0]),-1) if len(q) else -1)
    return out
def stats(res,only=None):
    it=[(k,v) for k,v in res.items() if only is None or v[0] in only]
    ok=np.array([v[0]==v[1] for k,v in it]); n=len(ok); k=int(ok.sum())
    lo=beta.ppf(0.025,k,n-k+1) if k>0 else 0.0; hi=beta.ppf(0.975,k+1,n-k) if k<n else 1.0
    runs=sorted({kk[0] for kk,_ in it}); ix={r:i for i,r in enumerate(runs)}
    c=np.zeros(len(runs)); t=np.zeros(len(runs))
    for (kk,_),o in zip(it,ok): c[ix[kk[0]]]+=o; t[ix[kk[0]]]+=1
    rng=np.random.default_rng(RS); b=[]
    for _ in range(2000):
        s=rng.integers(0,len(runs),len(runs)); b.append(c[s].sum()/t[s].sum())
    return k,n,100*lo,100*hi,np.percentile(b,2.5)*100,np.percentile(b,97.5)*100
def rf(n,cols,m=None):
    d=trc if m is None else trc[m]; return RandomForestClassifier(n_estimators=n,random_state=RS,n_jobs=-1).fit(d[cols].fillna(0.0),d["label_manifest"].astype(int))
def lg(cols,m=None):
    d=trc if m is None else trc[m]
    return LGBMClassifier(boosting_type="gbdt",learning_rate=0.01,n_estimators=500,subsample=0.8,subsample_freq=1,random_state=RS,verbose=-1,n_jobs=-1).fit(d[cols].fillna(0.0),d["label_manifest"].astype(int))
from xgboost import XGBClassifier
class XGBW:
    def __init__(self,cols):
        self.m=XGBClassifier(random_state=RS,n_jobs=-1,verbosity=0).fit(trc[cols].fillna(0.0),trc["label_manifest"].astype(int)-1)
        self.classes_=np.array([1,2,3])
    def predict_proba(self,X): return self.m.predict_proba(X)
sc=StandardScaler().fit(trc[base].fillna(0.0))
mlp=MLPClassifier(hidden_layer_sizes=(4,4,3),max_iter=300,random_state=RS).fit(sc.transform(trc[base].fillna(0.0)),y)
b2=trc["label_manifest"].astype(int).isin([1,2])
CFG3=[("RF-150, 33 feat (v1 frozen)",33,v1,base,None),
 ("RF-10, 33 feat (Mohammedali)",33,rf(10,base),base,None),
 ("MLP 4-4-3, 33 feat (DeepSlice approx.)",33,mlp,base,sc),
 ("LightGBM MAC 14 feat (Altawil)",14,lg(MAC),MAC,None),
 ("LightGBM MAC+rolling 26 feat",26,lg(MAC+RC),MAC+RC,None),
 ("LightGBM all 33 feat",33,lg(base),base,None),
 ("XGBoost default, 33 feat",33,XGBW(base),base,None)]
CFG2=[("RF-150 v1 (3-class model, pred 3 = wrong)",33,v1,base,None),
 ("RF-150 retrained 2-class",33,rf(150,base,b2),base,None),
 ("LightGBM MAC 14 feat 2-class",14,lg(MAC,b2),MAC,None),
 ("LightGBM MAC+rolling 26 feat 2-class",26,lg(MAC+RC,b2),MAC+RC,None)]
T={k:load(v) for k,v in SETS.items()}
for k,d in T.items(): print(k,"units",d.groupby(["run_dir","cu_ue_id"]).ngroups,"runs",d.run_dir.nunique())
out={}
for title,CFG,only in (("3-CLASS",CFG3,None),("2-CLASS eMBB/URLLC",CFG2,(1,2))):
    print("\n==",title)
    for name,nf,m,cols,s in CFG:
        row=[]
        for k,d in T.items():
            r=stats(decide(d,m,cols,s),only); row.append(r)
            print(f"{name:45s} {k}: {r[0]}/{r[1]}  CP[{r[2]:.1f},{r[3]:.1f}]  runBoot[{r[4]:.1f},{r[5]:.1f}]")
        out[(title,name)]=(nf,row)
    if only is None:
        for k,d in T.items():
            r=stats(q5(d)); print(f"{'5QI -> label (label-defining)':45s} {k}: {r[0]}/{r[1]}")
v=out[("3-CLASS","RF-150, 33 feat (v1 frozen)")][1]
if (v[0][0],v[1][0])!=(48,49): print("CHECK: RF v1 khong ra 48/54 va 49/54:",v[0][0],v[1][0])
print("\n%% LaTeX rows: name & feat & perm18 k/n & boot CI & new18 k/n & boot CI")
for (t,name),(nf,row) in out.items():
    a,b=row; print(f"{name} & {nf} & {a[0]}/{a[1]} & {a[4]:.1f}--{a[5]:.1f} & {b[0]}/{b[1]} & {b[4]:.1f}--{b[5]:.1f} \\\\  % {t}")
