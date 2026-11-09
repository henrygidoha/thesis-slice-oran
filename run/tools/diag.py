import sys,os,numpy as np,pandas as pd,warnings
warnings.filterwarnings("ignore")
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score
rows=[l.rstrip("\n").split("\t") for l in open(sys.argv[1])][1:]
df=pd.concat([pd.read_csv(os.path.join(r[3],"dataset.csv")) for r in rows if r[2]=="OK"],ignore_index=True)
df=df[(df.phase=="traffic")&(df.label_agree.astype(str)!="False")].copy()
y=df.label_manifest.astype(int).values; g=df.run_dir.values
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio"}
cols=[c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples")) and pd.api.types.is_numeric_dtype(df[c])]
def cv(cs,Xdf=None):
    X=(df if Xdf is None else Xdf)[cs].fillna(0.0); a=[]
    for tr,te in GroupKFold(5).split(X,y,g):
        m=RandomForestClassifier(150,random_state=0,n_jobs=-1).fit(X.iloc[tr],y[tr]); a.append(accuracy_score(y[te],m.predict(X.iloc[te])))
    return f"{np.mean(a):.3f}+-{np.std(a):.3f}"
print("Trung vi theo lop (sst1,2,3) cua cac bien trang thai MAC:")
for c in ["phr_mean","bsr_mean","dl_curr_tbs_mean","dl_sched_rb_mean","txbuf_occ_bytes_mean"]:
    print(f"  {c:22s}",[round(float(df.loc[y==k,c].median()),2) for k in (1,2,3)])
print("ti le NaN kich thuoc goi (dl,ul) theo lop:",[ (round(df.loc[y==k,'dl_mean_pkt_size'].isna().mean(),2),round(df.loc[y==k,'ul_mean_pkt_size'].isna().mean(),2)) for k in (1,2,3)])
m=RandomForestClassifier(300,random_state=0,n_jobs=-1).fit(df[cols].fillna(0),y)
print("Top 10 do quan trong:",[(cols[i],round(float(m.feature_importances_[i]),3)) for i in np.argsort(m.feature_importances_)[::-1][:10]])
state=["phr_mean","bsr_mean","bsr_max","dl_curr_tbs_mean","dl_curr_tbs_max","dl_sched_rb_mean","txbuf_occ_bytes_mean","txbuf_occ_bytes_max"]
print("Tat ca:",cv(cols))
print("Bo bien trang thai MAC:",cv([c for c in cols if c not in state]))
d2=df.copy()
for c in ["dl_mean_pkt_size","ul_mean_pkt_size"]: d2[c]=d2[c].fillna(d2[c].median())
print("NaN gói -> trung vi (thay vi 0):",cv(cols,d2))
