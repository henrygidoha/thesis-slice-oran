import re,glob,os,pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R="results"; O="figures/en"; rows=[]
row=re.compile(r"^\s*(\d+)\s+(embb|urllc|mmtc)\s+\d\s+(\d)\s+(\d)\s*\|")
cls3={1:"embb",2:"urllc",3:"mmtc"}
for f in sorted(glob.glob(R+"/cl10_*.out")):
    if "cl10_20261103_1506" in f: continue   # run hong
    ok={"embb":0,"urllc":0,"mmtc":0}; n=0
    for l in open(f,errors="ignore"):
        m=row.match(l)
        if m: n+=1; ok[m[2]]+= m[3]==m[4]
    if n: rows.append((os.path.basename(f),n,ok["embb"]+ok["mmtc"],ok["urllc"]))
    else: print("BO QUA (khong doc duoc bang):",os.path.basename(f))
for f in sorted(glob.glob(R+"/closedloop_3ue_*20261125*_r*.out")):
    a=b=n=0; on=False
    for l in open(f,errors="ignore"):
        if "du_doan" in l: on=True; continue
        m=re.match(r"\s*(\d+)\s+\d+\s+(\d+)\s*$",l)
        if on and m:
            n+=1; c=cls3[int(m[1])]; g=int(m[1])==int(m[2])
            a+= g and c!="urllc"; b+= g and c=="urllc"
        elif on and n: break
    if n: rows.append((os.path.basename(f),n,a,b))
d=pd.DataFrame(rows,columns=["f","n","embb_mmtc","urllc"]).sort_values(["n","f"]); print(d.to_string())
for n in (3,6,10):
    g=d[d.n==n].reset_index(drop=True)
    fig,ax=plt.subplots(figsize=(max(5.4,0.6*len(g)+1.5),3.2))
    for i,r in g.iterrows():
        ax.bar(i+1,r.embb_mmtc,0.65,color="#2f6f9f",label="eMBB and mMTC UEs" if i==0 else None)
        ax.bar(i+1,r.urllc,0.65,bottom=r.embb_mmtc,color="#d1603d",label="URLLC UEs" if i==0 else None)
        ax.bar(i+1,r.n,0.65,fill=False,edgecolor="k",linestyle="--",linewidth=.8,label="UEs in the run" if i==0 else None)
    ax.set_xticks(range(1,len(g)+1)); ax.set_ylim(0,n+1.2); ax.set_xlabel("Run"); ax.set_ylabel("UEs associated with\nthe slice of their class"); ax.grid(axis="y",alpha=.3)
    ax.legend(fontsize=7,loc="upper left",ncol=3); plt.tight_layout()
    plt.savefig(f"{O}/closedloop_split_n{n}.pdf"); plt.savefig(f"{O}/closedloop_split_n{n}.png",dpi=200); plt.close()
print(d.groupby("n").agg(runs=("n","size"),ok=("embb_mmtc","sum"),urllc=("urllc","sum"),tot=("n","sum")))
