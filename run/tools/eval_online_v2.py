import os,sys,subprocess,re,random,pandas as pd,numpy as np
from scipy.stats import beta
T=os.path.expanduser("~/thesis_final_one/run/tools"); tsv=sys.argv[1]
rows=[]
for l in list(open(tsv))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    d=r[3]; seed=int(r[1])
    truth=pd.read_csv(d+"/dataset.csv").groupby("cu_ue_id").label_manifest.first().to_dict()
    p=subprocess.run([sys.executable,T+"/classify_db.py",d+"/gmrp.db",d+"/gnb.log"],capture_output=True,text=True)
    pred={}
    for ln in p.stdout.splitlines():
        m=re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)$",ln)
        if m: pred[int(m.group(1))]=m.group(3)
    for cid,y in truth.items():
        pr=pred.get(int(cid),"-"); rows.append((seed,os.path.basename(d)[:15],int(cid),int(y),pr))
df=pd.DataFrame(rows,columns=["seed","run","cu","true","pred"])
df["ok"]=(df.pred.astype(str)==df.true.astype(str))
def cp(k,n): return (beta.ppf(.025,k,n-k+1) if k>0 else 0, beta.ppf(.975,k+1,n-k) if k<n else 1)
k,n=int(df.ok.sum()),len(df); lo,hi=cp(k,n)
print(f"TONG {k}/{n} = {k/n:.3f}  CP95 [{lo:.3f},{hi:.3f}]")
for c,g in df.groupby("true"):
    kk,nn=int(g.ok.sum()),len(g); a,b=cp(kk,nn); print(f"lop {c}: {kk}/{nn} CP95 [{a:.3f},{b:.3f}]")
print("confusion (hang=that, cot=doan):"); print(pd.crosstab(df.true,df.pred.astype(str)))
print("theo hoan vi (seed%6):"); print(df.groupby(df.seed%6).ok.agg(["sum","count"]))
runs=df.groupby("seed").ok.agg(["sum","count"]); print("run co loi:"); print(runs[runs["sum"]<runs["count"]])
rng=np.random.default_rng(0); acc=[]
for _ in range(10000):
    s=rng.choice(runs.index,len(runs)); acc.append(runs.loc[s,"sum"].sum()/runs.loc[s,"count"].sum())
print(f"bootstrap theo run (10000): [{np.percentile(acc,2.5):.3f},{np.percentile(acc,97.5):.3f}]")
print("sai:"); print(df[~df.ok].to_string())
df.to_csv(os.path.expanduser("~/thesis_final_one/results/online_v2_predictions.csv"),index=False)
