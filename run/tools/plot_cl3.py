import re, glob, os, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=os.path.expanduser("~/thesis_final_one/results/cl3_runs"); O=os.path.expanduser("~/thesis_final_one/figures"); os.makedirs(O,exist_ok=True)
pat=re.compile(r"(\d+\.\d+)-(\d+\.\d+)\s+sec\s+[\d.]+\s+[KMG]?Bytes\s+([\d.]+)\s+([KMG]?)bits/sec")
U={"K":1e-3,"M":1.0,"G":1e3,"":1e-6}
def series(f):
    v=[]
    for l in open(f):
        if "receiver" in l or "sender" in l or "[TX-C]" in l: continue
        m=pat.search(l)
        if m and float(m.group(2))-float(m.group(1))<=1.5: v.append(float(m.group(3))*U[m.group(4)])
    return v
runs=[d for d in sorted(glob.glob(R+"/cl3_*")) if os.path.exists(d+"/D_t1.txt")]
print("so run co du lieu:",len(runs))
ph={"A":"Baseline","B":"Cap 15%, chua ASSOC","D":"Phan loai + ASSOC + cap 15%"}
data={(p,n):[series(f"{d}/{p}_t{n}.txt") for d in runs] for p in ph for n in (1,2,3)}
plt.figure(figsize=(7,4))
for p,lab in ph.items():
    L=min(len(x) for x in data[(p,1)]); M=np.array([x[:L] for x in data[(p,1)]])
    plt.plot(range(1,L+1),M.mean(0),marker="o",label=lab); plt.fill_between(range(1,L+1),M.mean(0)-M.std(0),M.mean(0)+M.std(0),alpha=.15)
plt.xlabel("Thoi gian (s)"); plt.ylabel("Thong luong DL UE1 - eMBB (Mbps)"); plt.legend(); plt.grid(alpha=.3); plt.tight_layout(); plt.savefig(O+"/cl3_ue1_thoigian.png",dpi=150)
plt.figure(figsize=(7,4)); w=.25
for k,(p,lab) in enumerate(ph.items()):
    mu=[np.mean([np.mean(x) for x in data[(p,n)]]) for n in (1,2,3)]; sd=[np.std([np.mean(x) for x in data[(p,n)]]) for n in (1,2,3)]
    plt.bar(np.arange(3)+k*w,mu,w,yerr=sd,capsize=3,label=lab)
plt.xticks(np.arange(3)+w,["UE1 (tai eMBB)","UE2 (tai URLLC)","UE3 (tai mMTC)"]); plt.yscale("log"); plt.ylabel("Thong luong TB (Mbps, log)")
plt.legend(fontsize=8); plt.grid(alpha=.3,axis="y"); plt.tight_layout(); plt.savefig(O+"/cl3_ue_cot.png",dpi=150)
for n in (1,2,3): print(f"UE{n}:",{p:round(np.mean([np.mean(x) for x in data[(p,n)]]),3) for p in ph})
print("da luu:",O)
