import os, sys, pandas as pd, joblib, warnings
warnings.filterwarnings("ignore")
ROOT=os.path.expanduser("~/thesis_final_one"); THR=5.0
PERM=sys.argv[1]
M=joblib.load(f"{ROOT}/models/slice_clf_v1.joblib"); rf,cols=M["model"],M["cols"]
out=[]
for l in list(open(PERM))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    f=os.path.join(r[3],"dataset_v2.csv")
    if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
    out.append(pd.read_csv(f))
d=pd.concat(out,ignore_index=True); d=d[d.label_agree.astype(str)!="False"].reset_index(drop=True)
d["y"]=d.label_manifest.astype(int); d["unit"]=d.run_dir.astype(str)+"_"+d.cu_ue_id.astype(str)
d["kbps"]=(d.dl_bytes_per_s.fillna(0)+d.ul_bytes_per_s.fillna(0))*8/1e3
d["pred"]=rf.predict(d[cols].fillna(0.0))
g=d[d.kbps>THR].sort_values(["unit","window_start_utc"]).groupby("unit").head(10)
ties=0; wrong=0
for u,s in g.groupby("unit"):
    vc=s.pred.value_counts(); top=vc[vc==vc.max()]
    if len(top)>1:
        ties+=1; y=s.y.iloc[0]; wrong+=int(sorted(top.index)[0]!=y)
        print("HOA",u,vc.to_dict(),"nhan that",y,"chon",sorted(top.index)[0])
print("don vi:",g.unit.nunique(),"| hoa phieu:",ties,"| hoa phieu dan toi sai:",wrong)
