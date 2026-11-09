import os, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=os.path.expanduser("~/thesis_final_one"); B=R+"/run/data/batch_20261029_223406"
def feats(g):
    dl=g.dl_bytes_per_s.fillna(0).mean(); ul=g.ul_bytes_per_s.fillna(0).mean()
    return (dl+ul)*8/1e3, pd.concat([g.dl_mean_pkt_size,g.ul_mean_pkt_size]).mean()
rows=[]
for l in open(B+"/batch_log.tsv").read().splitlines()[1:]:
    f=l.split("\t")
    if len(f)<4 or f[2]!="OK": continue
    p=f[3]+"/dataset_v2.csv"
    if not os.path.exists(p): p=f[3]+"/dataset.csv"
    d=pd.read_csv(p); d=d[d.phase=="traffic"]
    for cu,g in d.groupby("cu_ue_id"):
        k,pk=feats(g); rows.append((int(g.label_manifest.iloc[0]),k,pk))
u=pd.DataFrame(rows,columns=["y","kbps","pkt"])
plt.figure(figsize=(7,4.5))
for y,n,c in ((1,"eMBB","C0"),(2,"URLLC","C1"),(3,"mMTC","C2")):
    s=u[u.y==y]; plt.scatter(s.kbps,s.pkt,s=18,alpha=.7,color=c,label=f"{n} (train, n={len(s)})")
t=pd.read_csv("/tmp/cls_gmrp.db/dataset_cls.csv"); t["k"]=(t.dl_bytes_per_s.fillna(0)+t.ul_bytes_per_s.fillna(0))*8/1e3; t=t[t.k>5]
for cu in (2,5,8):
    g=t[t.cu_ue_id==cu]
    if len(g): k,pk=feats(g); plt.scatter(k,pk,marker="x",s=70,color="k",label="UE URLLC bị đoán sai (10 UE)" if cu==2 else None)
plt.xscale("log"); plt.xlabel("Tổng tốc độ trung bình của UE (kbps, log)"); plt.ylabel("Kích thước gói PDCP trung bình (B)")
plt.legend(fontsize=8); plt.grid(alpha=.3); plt.tight_layout(); plt.savefig(R+"/figures/overlap_urllc_mmtc.png",dpi=150); print("saved")
