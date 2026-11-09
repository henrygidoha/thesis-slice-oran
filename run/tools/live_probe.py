#!/usr/bin/env python3
# Chi doc. Doi run moi xuat hien, hoi MAX(tstamp) moi 0.5 s, ghi lag = dong ho may - tstamp moi nhat.
import os, sys, time, glob, sqlite3, csv, numpy as np
ROOT=os.path.expanduser("~/thesis_final_one"); T_START=time.time(); LIMIT=float(sys.argv[1]) if len(sys.argv)>1 else 220
print("cho run moi (gmrp.db xuat hien sau luc nay)...",flush=True)
db=None
while db is None and time.time()-T_START<120:
    for d in sorted(glob.glob(f"{ROOT}/run/data/runs/*_multi3ue")):
        p=f"{d}/gmrp.db"
        if os.path.exists(p) and os.path.getmtime(p)>=T_START-1: db=p; break
    time.sleep(0.5)
if db is None: sys.exit("khong thay run moi trong 120 s")
print("theo doi",db,flush=True)
rows=[]; t0=time.time()
while time.time()-t0<LIMIT:
    try:
        c=sqlite3.connect(f"file:{db}?mode=ro",uri=True,timeout=0.2)
        r=[c.execute(f"SELECT MAX(tstamp)/1e6, COUNT(*) FROM {t}").fetchone() for t in ("MAC_UE","RLC_bearer","PDCP_bearer")]; c.close()
        w=time.time(); rows.append([w,r[0][0],r[1][0],r[2][0],r[0][1],r[1][1],r[2][1]])
    except Exception as e: pass
    time.sleep(0.5)
out=f"{ROOT}/results/live_probe.csv"
csv.writer(open(out,"w")).writerows([["wall","max_mac","max_rlc","max_pdcp","n_mac","n_rlc","n_pdcp"]]+rows)
a=np.array([x for x in rows if x[1] is not None and x[2] is not None and x[3] is not None],float)
if len(a)==0: sys.exit("khong doc duoc hang nao")
for nm,i in (("MAC",1),("RLC",2),("PDCP",3)):
    lag=a[:,0]-a[:,i]; up=np.diff(a[:,i]); up=up[up>0]
    print(f"{nm}: lag p50={np.percentile(lag,50):.2f}s p95={np.percentile(lag,95):.2f}s max={lag.max():.2f}s | buoc tang tstamp moi lan: median={np.median(up):.2f}s max={up.max():.2f}s | {len(a)} mau")
print("ghi",out)
