import re, glob, os, csv, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=os.path.expanduser("~/thesis_final_one/results"); O=os.path.expanduser("~/thesis_final_one/figures")
pat=re.compile(r"^\s*(\d+)\s+(embb|urllc|mmtc)\s+(\d+)\s+(\d+)\s+(\d+)\s*\|\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)")
NM={"embb":"eMBB","urllc":"URLLC","mmtc":"mMTC"}
def load(f):
    rows=[]
    for l in open(f):
        m=pat.match(l)
        if m: u,t,sst,dung,doan,a,b,d=m.groups(); rows.append((int(u),t,int(dung),int(doan),float(a),float(b),float(d)))
    return rows
files={n:sorted(glob.glob(f"{R}/cl10_n{n}_*.out"))[-1] for n in (6,10)}
fig,axs=plt.subplots(2,1,figsize=(9,6.5)); summ=[]
for ax,(n,f) in zip(axs,files.items()):
    rows=load(f); x=np.arange(len(rows)); w=.27
    for k,(lab,c) in enumerate((("A: baseline",4),("B: cap, before ASSOC",5),("D: ASSOC + cap",6))):
        ax.bar(x+(k-1)*w,[r[c] for r in rows],w,label=lab)
    ok=sum(r[2]==r[3] for r in rows)
    ax.set_xticks(x); ax.set_xticklabels([f"UE{r[0]} {NM[r[1]]}\n"+("correct" if r[2]==r[3] else "wrong") for r in rows],fontsize=8)
    ax.set_yscale("log"); ax.set_ylabel("Throughput (Mbps)"); ax.set_title(f"{n} UEs: {ok}/{n} classified correctly (single run)",fontsize=10); ax.grid(alpha=.3,axis="y")
    for r in rows: summ.append((n,r[0],r[1],r[2],r[3],r[4],r[5],r[6],os.path.basename(f)))
[a.set_ylim(0.02,60) for a in axs]; axs[0].legend(fontsize=8,ncol=3,loc="upper right"); plt.tight_layout(); plt.savefig(O+"/cl10_n6_n10.png",dpi=150); plt.savefig(O+"/cl10_n6_n10.pdf")
w=csv.writer(open(R+"/cl10_summary.csv","w",newline="")); w.writerow(["n_ue","ue","tai","nhan_dung","nhan_doan","A_mbps","B_mbps","D_mbps","nguon"]); w.writerows(summ)
print({n:os.path.basename(f) for n,f in files.items()}); print("so hang:",len(summ),"(ky vong 16)")
