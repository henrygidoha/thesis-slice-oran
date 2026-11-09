#!/usr/bin/env python3
import os, sys, hashlib, warnings, numpy as np, pandas as pd, joblib, sklearn
from sklearn.ensemble import RandomForestClassifier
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
        d=pd.read_csv(f); d["design"]=design; out.append(d)
    return pd.concat(out,ignore_index=True)
raw=pd.concat([load(HARD,"hard"),load(PERM,"perm")],ignore_index=True)
df=raw[(raw.phase=="traffic")&(raw.label_agree.astype(str)!="False")&(raw.b_dt_ok.astype(str)=="True")].reset_index(drop=True)
df["y"]=df.label_manifest.astype(int); df["unit"]=df.run_dir.astype(str)+"_"+df.cu_ue_id.astype(str)
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio","design","y","unit"}
base=[c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples","b_")) and pd.api.types.is_numeric_dtype(df[c])]
H=df[df.design=="hard"].reset_index(drop=True); P=df[df.design=="perm"].reset_index(drop=True)
print("train",H.run_dir.nunique(),"run |",len(H),"hang | test",P.run_dir.nunique(),"run,",P.unit.nunique(),"don vi | so dac trung",len(base))
rf=RandomForestClassifier(n_estimators=150,random_state=0,n_jobs=-1).fit(H[base].fillna(0.0),H.y)
p=rf.predict(P[base].fillna(0.0))
acc=pd.DataFrame({"run":P.run_dir.values,"u":P.unit.values,"ok":p==P.y.values}).groupby(["run","u"]).ok.mean().mean()
print(f"acc don vi (train hard -> test perm18) = {acc:.4f}  (ky vong 0.889)")
path=f"{ROOT}/models/slice_clf_v1.joblib"
joblib.dump({"model":rf,"cols":base,"fill":0.0,"train":"batch_20261029_223406 (30 run hard)","sklearn":sklearn.__version__},path)
sha=hashlib.sha256(open(path,"rb").read()).hexdigest()
open(f"{ROOT}/results/model_card.txt","w").write(f"model={path}\nsha256={sha}\nsklearn={sklearn.__version__}\nn_features={len(base)}\ntrain=30 run hard (batch_20261029_223406)\ntest=18 run perm (batch_20261031_135310)\nacc_don_vi={acc:.4f}\nfeatures={base}\n")
if abs(acc-0.889)>0.002: print("DUNG: khong tai lap duoc 0.889, dung lai va dan output"); sys.exit(1)
print("OK, da luu",path)
