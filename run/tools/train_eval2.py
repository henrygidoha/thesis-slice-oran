#!/usr/bin/env python3
# usage: train_eval2.py <batch_log.tsv>
import sys,os,warnings,numpy as np,pandas as pd
from sklearn.model_selection import GroupKFold,GroupShuffleSplit
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import accuracy_score,f1_score,confusion_matrix
warnings.filterwarnings("ignore")
rows=[l.rstrip("\n").split("\t") for l in open(sys.argv[1])][1:]
fr=[pd.read_csv(os.path.join(r[3],"dataset_v2.csv")) for r in rows if r[2]=="OK" and os.path.exists(os.path.join(r[3],"dataset_v2.csv"))]
df=pd.concat(fr,ignore_index=True)
df=df[(df.phase=="traffic")&(df.label_agree.astype(str)!="False")&(df.b_dt_ok.astype(str)=="True")].reset_index(drop=True)
y=df.label_manifest.astype(int).values; g=df.run_dir.values
print("hang",len(df),"run",df.run_dir.nunique(),"theo lop",dict(zip(*np.unique(y,return_counts=True))))
for c in ("b_cv_dl","b_cv_ul","b_p95_over_mean_dl","b_p95_over_mean_ul"): df[c+"_isna"]=df[c].isna().astype(int)
num=lambda c: pd.api.types.is_numeric_dtype(df[c])
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio"}
base=[c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples","b_")) and num(c)]
bur=[c for c in df.columns if c.startswith("b_") and c!="b_dt_ok" and num(c)]
sets={"base":base,"base+burst":base+bur,"chi_burst":bur}
RF=lambda:RandomForestClassifier(n_estimators=200,random_state=0,n_jobs=-1)
LR=lambda:make_pipeline(StandardScaler(),LogisticRegression(max_iter=3000))
def oof(cs,mk):
    X=df[cs].fillna(0.0); p=np.zeros(len(df),int); a=[]
    for tr,te in GroupKFold(5).split(X,y,g):
        p[te]=mk().fit(X.iloc[tr],y[tr]).predict(X.iloc[te]); a.append(accuracy_score(y[te],p[te]))
    return p,a
print("\n=== GroupKFold 5 theo run; acc chung + acc theo nhom huong traffic (meta_direction) ===")
res={}
for sn,cs in sets.items():
    for mn,mk in (("RF",RF),("LogReg",LR)):
        p,a=oof(cs,mk); res[(sn,mn)]=p
        d={k:round(accuracy_score(y[df.meta_direction==k],p[df.meta_direction==k]),3) for k in ("dl","ul","bidir")}
        print(f"{sn:11s} {mn:6s} acc={np.mean(a):.3f}+-{np.std(a):.3f} F1={f1_score(y,p,average='macro'):.3f} theo_huong={d}")
print("\nSo luong hang theo huong:",df.meta_direction.value_counts().to_dict())
print("\nNhamlan RF base+burst, chi hang UL (hang=that sst1,2,3):")
m=df.meta_direction=="ul"; print(confusion_matrix(y[m],res[("base+burst","RF")][m],labels=[1,2,3]).tolist())
print("Nhamlan RF base, chi hang UL:"); print(confusion_matrix(y[m],res[("base","RF")][m],labels=[1,2,3]).tolist())
print("\n=== 20 lan chia ngau nhien 80/20 theo run: base+burst tru base (RF) ===")
dif=[];A=[];B=[]
Xb=df[base].fillna(0.0); Xa=df[base+bur].fillna(0.0)
for tr,te in GroupShuffleSplit(20,test_size=0.2,random_state=1).split(Xb,y,g):
    a=accuracy_score(y[te],RF().fit(Xb.iloc[tr],y[tr]).predict(Xb.iloc[te]))
    b=accuracy_score(y[te],RF().fit(Xa.iloc[tr],y[tr]).predict(Xa.iloc[te]))
    A.append(a);B.append(b);dif.append(b-a)
print(f"base {np.mean(A):.3f}+-{np.std(A):.3f} | base+burst {np.mean(B):.3f}+-{np.std(B):.3f} | chenh lech {np.mean(dif):+.3f}+-{np.std(dif):.3f} (so lan burst > base: {sum(d>0 for d in dif)}/20)")
imp=RF().fit(df[base+bur].fillna(0),y).feature_importances_; ix=np.argsort(imp)[::-1][:10]
print("Top 10 do quan trong (base+burst):",[((base+bur)[i],round(float(imp[i]),3)) for i in ix])
