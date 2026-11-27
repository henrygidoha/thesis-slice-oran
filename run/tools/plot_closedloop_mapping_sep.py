import re,glob,os,pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
# moi cau hinh (n UE) mot hinh rieng, mot mau; bo cac run closedloop_3ue truoc 2026-11-25 (khop cl10_tonghop.txt)
R="results"; O="figures/en"; rows=[]
for f in sorted(glob.glob(R+"/cl10_*.out")):
    if "cl10_20261103_1506" in f: continue   # run hong
    m=re.search(r"phan loai dung (\d+)/(\d+)",open(f,errors="ignore").read())
    if m: rows.append((os.path.basename(f),int(m[1]),int(m[2])))
for f in sorted(glob.glob(R+"/closedloop_3ue_*20261125*_r*.out")):
    ok=n=0; on=False
    for l in open(f,errors="ignore"):
        if "du_doan" in l: on=True; continue
        m=re.match(r"\s*(\d+)\s+\d+\s+(\d+)\s*$",l)
        if on and m: n+=1; ok+=int(m[1])==int(m[2])
        elif on and n: break
    if n: rows.append((os.path.basename(f),ok,n))
d=pd.DataFrame(rows,columns=["f","ok","n"]).sort_values(["n","f"])
for n in (3,6,10):
    g=d[d.n==n].reset_index(drop=True)
    fig,ax=plt.subplots(figsize=(max(3.6,0.55*len(g)+1.5),3.2))
    for i,r in g.iterrows():
        ax.bar(i+1,r.ok/r.n,color="tab:blue"); ax.text(i+1,r.ok/r.n+.02,f"{r.ok}/{r.n}",ha="center",fontsize=8)
    ax.set_xticks(range(1,len(g)+1)); ax.set_ylim(0,1.15); ax.set_xlabel("Run"); ax.set_ylabel("Fraction of UEs associated with\nthe slice of their class"); ax.grid(alpha=.3,axis="y")
    plt.tight_layout(); plt.savefig(f"{O}/closedloop_mapping_n{n}.pdf"); plt.savefig(f"{O}/closedloop_mapping_n{n}.png",dpi=200); plt.close()
print(d.groupby("n").agg(runs=("ok","size"),ok=("ok","sum"),tot=("n","sum")))
