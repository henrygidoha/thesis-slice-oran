#!/usr/bin/env python3
import itertools, hashlib, joblib
ROOT="/home/henry/thesis_final_one"
src=open(ROOT+"/run/tools/analysis/run_literature.py").read()
exec(src.split("sc=StandardScaler()")[0], globals())
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import GroupKFold
from xgboost import XGBClassifier
class W:
    def __init__(s,m,off=0): s.m=m; s.off=off; s.classes_=np.array([1,2,3])
    def fit(s,X,y): s.m.fit(X,np.asarray(y)-s.off); return s
    def predict_proba(s,X): return s.m.predict_proba(X)
C=[]
for n,d,l,f in itertools.product([150,300],[None,10],[1,3],["sqrt",0.5]):
    C.append((f"RF n={n} depth={d} leaf={l} mf={f}",lambda n=n,d=d,l=l,f=f:W(RandomForestClassifier(n_estimators=n,max_depth=d,min_samples_leaf=l,max_features=f,random_state=RS,n_jobs=-1))))
for l,f in itertools.product([1,3],["sqrt",0.5]):
    C.append((f"ExtraTrees n=300 leaf={l} mf={f}",lambda l=l,f=f:W(ExtraTreesClassifier(n_estimators=300,min_samples_leaf=l,max_features=f,random_state=RS,n_jobs=-1))))
for d,lr in itertools.product([3,6],[0.05,0.1]):
    C.append((f"XGB depth={d} lr={lr} n=200",lambda d=d,lr=lr:W(XGBClassifier(max_depth=d,learning_rate=lr,n_estimators=200,random_state=RS,n_jobs=-1,verbosity=0),1)))
for nl,lr in itertools.product([15,31],[0.05,0.1]):
    C.append((f"LGBM leaves={nl} lr={lr} n=200",lambda nl=nl,lr=lr:W(LGBMClassifier(num_leaves=nl,learning_rate=lr,n_estimators=200,subsample=0.8,subsample_freq=1,random_state=RS,verbose=-1,n_jobs=-1))))
runs=np.array(sorted(tr.run_dir.unique())); assert len(runs)==30
gkf=GroupKFold(n_splits=10)
def cv(mk):
    ok=n=0
    for a,b in gkf.split(runs,groups=runs):
        d=trc[trc.run_dir.isin(set(runs[a]))]
        m=mk().fit(d[base].fillna(0.0),d["label_manifest"].astype(int))
        r=decide(tr[tr.run_dir.isin(set(runs[b]))],m,base)
        ok+=sum(v[0]==v[1] for v in r.values()); n+=len(r)
    return ok,n
res=[]
for name,mk in C:
    k,n=cv(mk); res.append((k,n,name,mk)); print(f"CV {k}/{n}  {name}",flush=True)
best=max(res,key=lambda r:r[0])
print("\nSELECTED (grouped CV, 30 train runs only):",best[2],f"{best[0]}/{best[1]}")
print("spread CV: min",min(r[0] for r in res),"max",max(r[0] for r in res),"RF v1 config:",res[0][0])
m=best[3]().fit(trc[base].fillna(0.0),y)
p=ROOT+"/models/slice_clf_sel.joblib"; joblib.dump({"model":m,"cols":base,"name":best[2]},p)
print("sha256",hashlib.sha256(open(p,"rb").read()).hexdigest())
for k,v in SETS.items():
    r=stats(decide(load(v),m,base)); print(f"selected {k}: {r[0]}/{r[1]} CP[{r[2]:.1f},{r[3]:.1f}] runBoot[{r[4]:.1f},{r[5]:.1f}]")
