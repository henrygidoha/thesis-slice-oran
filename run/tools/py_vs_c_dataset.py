#!/usr/bin/env python3
import os, sys, glob, shutil, sqlite3, subprocess, warnings, numpy as np, pandas as pd, joblib
warnings.filterwarnings("ignore")
R=os.path.abspath(sys.argv[1]); name=os.path.basename(R); tmp=f"/tmp/pyrun_{name}"
shutil.rmtree(tmp,ignore_errors=True); os.makedirs(tmp+"/src")
for f in glob.glob(R+"/py_db/xapp_db_*"): shutil.copy(f,tmp+"/src/")
dbf=[x for x in sorted(glob.glob(tmp+"/src/xapp_db_*")) if not x.endswith(("-wal","-shm"))][0]
s=sqlite3.connect(dbf); d=sqlite3.connect(tmp+"/gmrp.db"); s.backup(d); s.close(); d.close()
for n in ("kpm_sst1.db","kpm_sst2.db","kpm_sst3.db"):
    for e in ("","-shm","-wal"):
        if os.path.exists(f"{R}/{n}{e}"): os.symlink(f"{R}/{n}{e}",f"{tmp}/{n}{e}")
shutil.copy(R+"/gnb.log",tmp+"/gnb.log"); shutil.copy(R+"/manifest.json",tmp+"/manifest.json")
T=os.path.expanduser("~/thesis_final_one/run/tools")
r=subprocess.run(["nice","-n","19",sys.executable,T+"/build_dataset.py","--run-dir",tmp,"--out",tmp+"/dataset_py.csv","--report",tmp+"/report.txt"],stdout=subprocess.DEVNULL)
if r.returncode: sys.exit(f"build_dataset FAILED rc={r.returncode}")
M=joblib.load(os.path.expanduser("~/thesis_final_one/models/slice_clf_v1.joblib")); model,cols=M["model"],M["cols"]; model.n_jobs=1
a=pd.read_csv(R+"/dataset.csv"); b=pd.read_csv(tmp+"/dataset_py.csv")
ok=lambda x:(x.phase=="traffic")&(x.b_dt_ok.astype(str)=="True")
m=a[ok(a)].merge(b[ok(b)],on=["cu_ue_id","window_start_utc"],suffixes=("_c","_p"))
print("hang traffic C:",int(ok(a).sum()),"Py:",int(ok(b).sum()),"| ghep duoc (dt_ok o ca hai):",len(m))
Xc=m[[c+"_c" for c in cols]].set_axis(cols,axis=1).fillna(0.0); Xp=m[[c+"_p" for c in cols]].set_axis(cols,axis=1).fillna(0.0)
m["pc"]=model.predict(Xc); m["pp"]=model.predict(Xp)
print(f"dong y du doan theo cua so: {(m.pc==m.pp).mean():.3f}  ({int((m.pc!=m.pp).sum())} cua so khac)")
for ue,g in m.groupby("cu_ue_id"): print(f"UE{ue}: nhan_that={g.label_manifest_c.iloc[0]} vote_C={g.pc.mode()[0]} vote_Py={g.pp.mode()[0]} n={len(g)}")
rel=[]
for c in cols:
    x,y=m[c+"_c"].astype(float),m[c+"_p"].astype(float); w=(x.abs()+y.abs())>0
    if w.sum(): rel.append((c,float((x[w]-y[w]).abs().div(np.maximum(x[w].abs(),y[w].abs())).median()),int(w.sum())))
rel.sort(key=lambda t:-t[1]); print("8 cot lech tuong doi (trung vi) lon nhat:")
for c,v,n in rel[:8]: print(f"  {c}: {v:.3f} ({n} cua so)")
