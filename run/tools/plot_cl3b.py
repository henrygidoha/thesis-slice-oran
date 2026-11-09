import re, glob, os, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=os.path.expanduser("~/thesis_final_one/results/"+os.environ.get("OUTSUB","cl3_runs")); O=os.path.expanduser("~/thesis_final_one/figures")
pat=re.compile(r"(\d+\.\d+)-(\d+\.\d+)\s+sec\s+[\d.]+\s+[KMG]?Bytes\s+([\d.]+)\s+([KMG]?)bits/sec")
U={"K":1e-3,"M":1.0,"G":1e3,"":1e-6}; SK=3
def series(f):
    v=[]
    for l in open(f):
        if "receiver" in l or "sender" in l or "[TX-C]" in l: continue
        m=pat.search(l)
        if m and float(m.group(2))-float(m.group(1))<=1.5: v.append(float(m.group(3))*U[m.group(4)])
    return v
runs=[d for d in sorted(glob.glob(R+"/cl3_*")) if os.path.exists(d+"/D_t1.txt")]
ph={"A":"Cơ sở (không cap)","B":"Cap 15%, chưa ASSOC","D":"Phân loại + ASSOC + cap 15%"}
data={(p,n):[series(f"{d}/{p}_t{n}.txt") for d in runs] for p in ph for n in (1,2,3)}
plt.figure(figsize=(7,4))
for p,lab in ph.items():
    L=min(len(x) for x in data[(p,1)]); M=np.array([x[:L] for x in data[(p,1)]]); t=range(1,L+1)
    plt.plot(t,M.mean(0),marker="o",label=lab); plt.fill_between(t,M.mean(0)-M.std(0),M.mean(0)+M.std(0),alpha=.15)
plt.axvspan(0.5,SK+0.5,color="grey",alpha=.12); plt.text(2,plt.ylim()[1]*0.92,"khởi động iperf3",ha="center",fontsize=8)
plt.xlabel("Thời gian (s)"); plt.ylabel("Thông lượng DL của UE1 (Mbps)"); plt.legend(fontsize=8); plt.grid(alpha=.3); plt.tight_layout()
plt.savefig(O+"/cl3_ue1_thoigian"+os.environ.get("SUF","_v2")+".png",dpi=150)
def ss(p,n): v=[np.mean(x[SK:]) for x in data[(p,n)]]; return np.mean(v),np.std(v)
fig,ax=plt.subplots(1,2,figsize=(9,4),gridspec_kw={"width_ratios":[1,2]}); w=.25
for k,(p,lab) in enumerate(ph.items()):
    m,s=ss(p,1); ax[0].bar(k,m,.7,yerr=s,capsize=3,color=f"C{k}",label=lab); ax[0].text(k,m+1,f"{m:.1f}",ha="center",fontsize=8)
    ax[1].bar(np.arange(2)+k*w,[ss(p,n)[0]*1000 for n in (2,3)],w,yerr=[ss(p,n)[1]*1000 for n in (2,3)],capsize=3,color=f"C{k}")
ax[0].set_xticks([]); ax[0].set_title("UE1 (tải eMBB)"); ax[0].set_ylabel("Thông lượng TB giây 4–8 (Mbps)")
ax[1].set_xticks(np.arange(2)+w); ax[1].set_xticklabels(["UE2 (tải URLLC)","UE3 (tải mMTC)"]); ax[1].set_ylabel("kbps"); ax[1].set_title("UE2 và UE3 (không đổi)")
ax[0].set_ylim(0,ax[0].get_ylim()[1]*1.3); ax[0].legend(fontsize=7,loc="upper right"); [a.grid(alpha=.3,axis="y") for a in ax]; plt.tight_layout(); plt.savefig(O+"/cl3_ue_cot"+os.environ.get("SUF","_v2")+".png",dpi=150)
for n in (1,2,3): print(f"UE{n} giây 4–8:",{p:tuple(round(x,3) for x in ss(p,n)) for p in ph})
