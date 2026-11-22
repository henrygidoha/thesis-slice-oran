import re, glob, os, numpy as np, matplotlib.pyplot as plt
R=os.path.expanduser("~/thesis_final_one"); D=R+"/results/s4_002157"
pat=re.compile(r"= ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+) ms"); pts={"A":[],"B":[],"C":[]}
for f in sorted(glob.glob(D+"/[ABC]_*_rtt.txt")):
    m=pat.search(open(f).read())
    if m: pts[os.path.basename(f)[0]].append((float(m.group(2)),float(m.group(4))))
fig,ax=plt.subplots(figsize=(5.6,3.6))
for x,k in enumerate("ABC"):
    for j,(avg,sd) in enumerate(pts[k]): ax.errorbar(x+(j-1)*0.12,avg,yerr=sd,fmt="o",color=f"C{x}",capsize=3,alpha=.85)
ax.set_xticks(range(3)); ax.set_xticklabels(["No eMBB load","eMBB load,\nno cap","eMBB load,\ncap 15 PRB"])
ax.set_ylabel("URLLC UE mean RTT (ms)\n(error bars: ping mdev)"); ax.set_ylim(0,None); ax.grid(alpha=.3,axis="y")
plt.tight_layout(); plt.savefig(R+"/figures/s4_rtt.png",dpi=200); print(pts)
