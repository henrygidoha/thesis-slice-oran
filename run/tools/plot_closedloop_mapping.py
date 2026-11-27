import re,glob,os,sys,pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
# usage: python3 run/tools/plot_closedloop_mapping.py [--no-old3]  (--no-old3: bo cac run closedloop_3ue truoc 2026-11-25)
R="results"; O="figures/en"; rows=[]
for f in sorted(glob.glob(R+"/cl10_*.out")):
    if "cl10_20261103_1506" in f: continue   # run hong (xapp_gmrp abort)
    m=re.search(r"phan loai dung (\d+)/(\d+)",open(f,errors="ignore").read())
    if m: rows.append((os.path.basename(f),int(m[1]),int(m[2])))
for f in sorted(glob.glob(R+"/closedloop_3ue_*_r*.out")):
    if "--no-old3" in sys.argv and "20261125" not in f: continue
    ok=n=0; on=False
    for l in open(f,errors="ignore"):
        if "du_doan" in l: on=True; continue
        m=re.match(r"\s*(\d+)\s+\d+\s+(\d+)\s*$",l)
        if on and m: n+=1; ok+=int(m[1])==int(m[2])
        elif on and n: break
    if n: rows.append((os.path.basename(f),ok,n))
d=pd.DataFrame(rows,columns=["f","ok","n"]); d["cap"]=~(d.f.str.contains("nocap")|d.f.str.contains("20261125"))
d=d.sort_values(["n","f"])
fig,axs=plt.subplots(1,3,figsize=(11,3.6),gridspec_kw={"width_ratios":[11,4,12]})
for ax,n in zip(axs,(3,6,10)):
    g=d[d.n==n].reset_index(drop=True)
    for i,r in g.iterrows():
        ax.bar(i+1,r.ok/r.n,color="tab:orange" if r.cap else "tab:blue"); ax.text(i+1,r.ok/r.n+.02,f"{r.ok}/{r.n}",ha="center",fontsize=7)
    ax.set_title(f"{n} UEs"); ax.set_xticks(range(1,len(g)+1)); ax.set_ylim(0,1.15); ax.set_xlabel("Run"); ax.grid(alpha=.3,axis="y")
axs[0].set_ylabel("Fraction of UEs associated with\nthe slice of their class")
axs[0].legend(handles=[plt.Rectangle((0,0),1,1,color="tab:orange"),plt.Rectangle((0,0),1,1,color="tab:blue")],labels=["slice 1 capped at 15%","no cap"],fontsize=7,loc="lower left")
plt.tight_layout(); plt.savefig(O+"/closedloop_mapping_runs.pdf"); plt.savefig(O+"/closedloop_mapping_runs.png",dpi=200)
print(d.groupby(["n","cap"]).agg(runs=("ok","size"),ok=("ok","sum"),tot=("n","sum")))
s=pd.read_csv(R+"/D_timing/D_stages.csv"); c=["parse_gnb_log","build_dataset","nap_mo_hinh","du_doan","sao_chep_db_khac"]
lab=["Parse gNB log","Build features","Load model","Predict","Copy DB"]; m=s[c].mean(); sd=s[c].std()
fig,ax=plt.subplots(figsize=(7,3.2)); ax.barh(lab,m.values*1e3,xerr=sd.values*1e3,color="tab:blue",capsize=3)
ax.set_xscale("log"); ax.set_xlabel("Time per decision (ms, mean ± std, n=%d)"%len(s)); ax.invert_yaxis(); ax.grid(alpha=.3,axis="x")
plt.tight_layout(); plt.savefig(O+"/decision_time_stages.pdf"); plt.savefig(O+"/decision_time_stages.png",dpi=200)
