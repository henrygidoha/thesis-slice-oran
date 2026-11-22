import os, numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy.stats import beta
R=os.path.expanduser("~/thesis_final_one")
d=pd.read_csv(R+"/results/online_v2_predictions.csv")
d["pred"]=pd.to_numeric(d.pred,errors="coerce"); d["ok"]=(d.true==d.pred)
print("don vi:",len(d),"| chua quyet dinh:",int(d.pred.isna().sum()))
def cp(k,n,a=0.05):
    return (0 if k==0 else beta.ppf(a/2,k,n-k+1), 1 if k==n else beta.ppf(1-a/2,k+1,n-k))
cm=np.zeros((3,3),int)
for t,p in zip(d.true,d.pred):
    if not np.isnan(p): cm[int(t)-1,int(p)-1]+=1
k=int(d.ok.sum()); n=len(d); print("TONG",k,"/",n,[round(x,3) for x in cp(k,n)])
for c,name in enumerate(["eMBB","URLLC","mMTC"],1):
    s=d[d.true==c]; print(name,int(s.ok.sum()),"/",len(s),[round(x,3) for x in cp(int(s.ok.sum()),len(s))])
g=d.groupby("run").ok.agg(["sum","count"]); rng=np.random.default_rng(0)
idx=rng.integers(0,len(g),size=(10000,len(g)))
acc=g["sum"].values[idx].sum(1)/g["count"].values[idx].sum(1)
print("bootstrap theo run:",[round(float(x),3) for x in np.percentile(acc,[2.5,97.5])],"| so run:",len(g),"| run co loi:",int((g["sum"]<g["count"]).sum()))
print("theo hoan vi (seed%6):"); print(d.groupby(d.seed%6).ok.agg(["sum","count"]).T.to_string())
print("cac loi:"); print(d[~d.ok][["seed","run","cu","true","pred"]].to_string(index=False))
L=["eMBB","URLLC","mMTC"]; pc=cm/np.maximum(cm.sum(1,keepdims=True),1)
fig,ax=plt.subplots(figsize=(5.4,4.6)); im=ax.imshow(cm,cmap="Blues")
ax.set_xticks(range(3)); ax.set_yticks(range(3)); ax.set_xticklabels(L); ax.set_yticklabels(L)
ax.set_xlabel("Predicted label"); ax.set_ylabel("True label")
ax.set_title("Online test (54 units)",fontsize=10)
for i in range(3):
    for j in range(3): ax.text(j,i,f"{cm[i,j]}\n({pc[i,j]*100:.1f}%)",ha="center",va="center",color="white" if cm[i,j]>=9 else "black")
fig.colorbar(im,ax=ax); plt.tight_layout(); plt.savefig(R+"/figures/confusion_matrix_online_v2.png",dpi=200)
