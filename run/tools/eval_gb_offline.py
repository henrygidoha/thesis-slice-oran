import os, joblib, numpy as np, pandas as pd
from scipy.stats import binomtest
ROOT="/home/henry/thesis_final_one"; D=f"{ROOT}/run/data"
dfs=[]
for l in list(open(f"{D}/batch_20261031_135310/batch_log.tsv"))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    f=os.path.join(r[3],"dataset_v2.csv")
    if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
    d=pd.read_csv(f); d["run_dir"]=os.path.basename(r[3]); dfs.append(d)
raw=pd.concat(dfs,ignore_index=True)
df=raw[(raw.phase=="traffic")&(raw.label_agree.astype(str)!="False")&(raw.b_dt_ok.astype(str)=="True")].copy()
df["unit"]=df.run_dir+"_"+df.cu_ue_id.astype(str)
truth=df.groupby("unit").label_manifest.first().astype(int)
print("run:",df.run_dir.nunique(),"don vi:",len(truth),"cua so:",len(df),"(ky vong 18 / 54 / 2913)")
cols=joblib.load(f"{ROOT}/models/slice_clf_v1.joblib")["cols"]
kb=(df.dl_bytes_per_s.fillna(0)+df.ul_bytes_per_s.fillna(0))*8/1e3
g=df[kb>5.0].sort_values(["unit","window_start_utc"]).copy()
res={}
for name,path in [("RF","models/slice_clf_v1.joblib"),("GB","models/slice_clf_gb.joblib")]:
    m=joblib.load(f"{ROOT}/{path}")["model"]
    g["p"]=m.predict(g[cols].fillna(0.0)).astype(int)
    h=g.groupby("unit").head(10); out={}
    for u in truth.index:
        s=h[h.unit==u].p.values
        out[u]=0 if len(s)<3 else int(np.bincount(s,minlength=4)[1:].argmax()+1)
    res[name]=pd.Series(out)
    ok=(res[name]==truth)
    print(f"{name}: {int(ok.sum())}/{len(truth)}")
okR=(res["RF"]==truth); okG=(res["GB"]==truth)
b=int((okR&~okG).sum()); c=int((~okR&okG).sum())
print("McNemar b(RF dung,GB sai)=",b,"c=",c,"p=",round(binomtest(min(b,c),b+c,0.5).pvalue,3) if b+c else 1.0)
print("GB confusion (hang=that, cot=doan; 0=khong nhan):")
print(pd.crosstab(truth,res["GB"]))
print("GB sai:",[(u,int(truth[u]),int(res["GB"][u])) for u in truth.index if not okG[u]])
