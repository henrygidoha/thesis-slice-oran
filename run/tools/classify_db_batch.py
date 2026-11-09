import os,sys,subprocess,re,pandas as pd
T=os.path.expanduser("~/thesis_final_one/run/tools"); tsv=sys.argv[1]
tot=ok=0; bad=[]
for l in list(open(tsv))[1:]:
    r=l.rstrip("\n").split("\t")
    if len(r)<4 or r[2]!="OK": continue
    d=r[3]; truth=pd.read_csv(d+"/dataset.csv").groupby("cu_ue_id").label_manifest.first().to_dict()
    p=subprocess.run([sys.executable,T+"/classify_db.py",d+"/gmrp.db",d+"/gnb.log"],capture_output=True,text=True)
    pred={}
    for ln in p.stdout.splitlines():
        m=re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)$",ln)
        if m: pred[int(m.group(1))]=m.group(3)
    for cid,y in truth.items():
        tot+=1; good=str(pred.get(int(cid)))==str(int(y)); ok+=good
        if not good: bad.append((os.path.basename(d)[:15],int(cid),int(y),pred.get(int(cid))))
    if p.returncode!=0: print("rc",p.returncode,os.path.basename(d)[:15],p.stdout[-200:].replace("\n"," | "))
print(f"acc don vi = {ok}/{tot} = {ok/tot:.3f}"); print("sai (run, cu_ue_id, that, doan):",bad)
