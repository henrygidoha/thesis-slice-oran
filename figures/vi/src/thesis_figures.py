# %% setup
import os, warnings, numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix
warnings.filterwarnings("ignore"); rng=np.random.RandomState(0)
ROOT=os.path.expanduser("~/thesis_final_one"); D=f"{ROOT}/run/data"; FIG=f"{ROOT}/figures"; RES=f"{ROOT}/results"
HARD=f"{D}/batch_20261029_223406/batch_log.tsv"      # 30 run gan cung (train)
PERM=f"{D}/batch_20261031_135310/batch_log.tsv"      # 18 run hoan vi deu (test)
NAME={1:"eMBB (SST 1)",2:"URLLC (SST 2)",3:"mMTC (SST 3)"}
def load(tsv,design):
    out=[]
    for l in list(open(tsv))[1:]:
        r=l.rstrip("\n").split("\t")
        if len(r)<4 or r[2]!="OK": continue
        f=os.path.join(r[3],"dataset_v2.csv")
        if not os.path.exists(f): f=os.path.join(r[3],"dataset.csv")
        d=pd.read_csv(f); d["design"]=design; out.append(d)
    return pd.concat(out,ignore_index=True)
raw=pd.concat([load(HARD,"hard"),load(PERM,"perm")],ignore_index=True)
df=raw[(raw.phase=="traffic")&(raw.label_agree.astype(str)!="False")&(raw.b_dt_ok.astype(str)=="True")].reset_index(drop=True)
df["y"]=df.label_manifest.astype(int); df["unit"]=df.run_dir.astype(str)+"_"+df.cu_ue_id.astype(str)
H=df[df.design=="hard"].reset_index(drop=True); P=df[df.design=="perm"].reset_index(drop=True)
def save(n): plt.tight_layout(); plt.savefig(f"{FIG}/{n}.png",dpi=200); plt.savefig(f"{FIG}/{n}.pdf"); plt.show()
print("hang",len(raw),"->",len(df),"| run",df.groupby("design").run_dir.nunique().to_dict())
print("phai la: hard 30 run, perm 18 run, 54 don vi perm")

# %% Hinh 1: phan bo traffic theo lop
tb=df.dl_bytes_per_s.fillna(0)+df.ul_bytes_per_s.fillna(0); tp=df.dl_pkt_per_s.fillna(0)+df.ul_pkt_per_s.fillna(0)
m=(tp>0)&(tb>0)
fig,ax=plt.subplots(figsize=(6,4.5))
for k in (1,2,3):
    s=(m&(df.y==k)).values; ax.scatter((tb/tp)[s],(tb*8/1e3)[s],s=6,alpha=.35,label=NAME[k])
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Kích thước gói trung bình (byte)"); ax.set_ylabel("Tốc độ tổng (kbit/s)"); ax.legend(markerscale=3)
save("hinh_4_1_phan_bo_traffic")

# %% Hinh 2: mot run mau theo thoi gian
d0=raw[(raw.design=="perm")&(raw.run_dir==raw[raw.design=="perm"].run_dir.iloc[0])]
fig,ax=plt.subplots(figsize=(7,3.5))
for k in (1,2,3):
    s=d0[d0.label_manifest==k]; t=s.window_start_utc-d0.window_start_utc.min()
    ax.plot(t,(s.dl_bytes_per_s.fillna(0)+s.ul_bytes_per_s.fillna(0))*8/1e3,label=NAME[k])
ax.set_yscale("symlog"); ax.set_xlabel("Thời gian (s)"); ax.set_ylabel("Tốc độ (kbit/s)"); ax.legend()
save("hinh_4_2_run_mau")

# %% dac trung va ham danh gia (train gan cung -> test hoan vi)
ex={"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio","design","y","unit"}
isnum=lambda c: pd.api.types.is_numeric_dtype(df[c])
base=[c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples","b_")) and isnum(c)]
bur=[c for c in df.columns if c.startswith("b_") and c!="b_dt_ok" and isnum(c)]
rate=[c for c in ("dl_bytes_per_s","ul_bytes_per_s","dl_pkt_per_s","ul_pkt_per_s") if c in base]
size=[c for c in ("dl_mean_pkt_size","ul_mean_pkt_size") if c in base]
mac=[c for c in ("d_dl_aggr_tbs","d_ul_aggr_tbs","d_dl_aggr_sdus","d_ul_aggr_sdus","d_dl_aggr_prb","d_ul_aggr_prb","d_dl_harq_round0","d_ul_harq_round0","phr_mean","bsr_mean","bsr_max","dl_curr_tbs_mean","dl_curr_tbs_max","dl_sched_rb_mean") if c in base]
RF=lambda: RandomForestClassifier(n_estimators=150,random_state=0,n_jobs=-1)
def fit_pred(tr,te,cols): return RF().fit(tr[cols].fillna(0.0),tr.y).predict(te[cols].fillna(0.0))
def units(d,p): return pd.DataFrame({"run":d.run_dir.values,"u":d.unit.values,"ok":(p==d.y.values)}).groupby(["run","u"]).ok.mean().reset_index()
def ci(u,B=2000):
    runs=u.run.unique(); g={r:u.ok[u.run==r].values for r in runs}
    s=[np.concatenate([g[r] for r in rng.choice(runs,len(runs))]).mean() for _ in range(B)]
    return u.ok.mean(),np.percentile(s,2.5),np.percentile(s,97.5)
sets={"Toàn bộ (base)":base,"base + burst":base+bur,"Chỉ tốc độ":rate,"Chỉ kích thước gói":size,"Chỉ MAC":mac}
res={}; preds={}
for k,v in sets.items():
    p=fit_pred(H,P,v); preds[k]=p; res[k]=ci(units(P,p))
tab=pd.DataFrame(res,index=["acc_don_vi","ci_lo","ci_hi"]).T.round(3)
tab["n_don_vi"]=P.unit.nunique(); tab["n_run"]=P.run_dir.nunique()
os.makedirs(RES,exist_ok=True); tab.to_csv(f"{RES}/hinh_4_3_du_lieu.csv"); print(tab)
print("doi chieu: base phai = 0.889 [0.815,0.963] theo results/final_eval_perm18only.out")

# %% Hinh 3: do chinh xac theo bo dac trung
ks=list(res); a=np.array([res[k][0] for k in ks]); lo=np.array([res[k][1] for k in ks]); hi=np.array([res[k][2] for k in ks])
fig,ax=plt.subplots(figsize=(7,3.8))
ax.bar(ks,a,yerr=[a-lo,hi-a],capsize=4,color="#4C72B0")
ax.axhline(1/3,ls="--",c="gray"); ax.set_ylabel("Độ chính xác (train gắn cứng → test hoán vị)"); ax.set_ylim(0,1); plt.xticks(rotation=20,ha="right")
save("hinh_4_3_do_chinh_xac")

# %% Hinh 4: ma tran nham lan (train gan cung -> test hoan vi)
p=preds["Toàn bộ (base)"]; L=["eMBB","URLLC","mMTC"]
fig,axs=plt.subplots(1,2,figsize=(9,3.8))
for ax,(t,mk) in zip(axs,(("Tất cả",np.ones(len(P),bool)),("Chỉ hướng UL",(P.meta_direction=="ul").values))):
    cm=confusion_matrix(P.y.values[mk],p[mk],labels=[1,2,3]); sns.heatmap(cm/cm.sum(1,keepdims=True),annot=cm,fmt="d",cmap="Blues",ax=ax,xticklabels=L,yticklabels=L,cbar=False,vmin=0,vmax=1)
    ax.set_title(t); ax.set_xlabel("Dự đoán"); ax.set_ylabel("Thật")
save("hinh_4_4_nham_lan")
print("doi chieu: o 'Tat ca' phai la [[917,54,0],[108,809,54],[0,110,861]]")

# %% Hinh 5: do chinh xac theo huong traffic
dirs=["dl","ul","bidir"]; acc=[]; cnt=[]
for d in dirs:
    mk=(P.meta_direction==d).values; cnt.append(int(mk.sum()))
    acc.append(float((P.y.values[mk]==p[mk]).mean()) if mk.sum() else np.nan)
pd.DataFrame({"huong":dirs,"so_hang":cnt,"acc_hang":np.round(acc,3)}).to_csv(f"{RES}/hinh_4_5_du_lieu.csv",index=False)
fig,ax=plt.subplots(figsize=(4.5,3.5)); ax.bar(["DL","UL","Hai chiều"],np.nan_to_num(acc),color="#55A868"); ax.set_ylim(0,1); ax.set_ylabel("Độ chính xác (theo hàng)")
for i,v in enumerate(acc): ax.text(i,(0 if np.isnan(v) else v)+.01,"n/a" if np.isnan(v) else f"{v:.2f}",ha="center")
save("hinh_4_5_theo_huong")

# %% Hinh 6: do quan trong dac trung (RF train tren tap gan cung)
cols=base+bur; imp=RF().fit(H[cols].fillna(0),H.y).feature_importances_; ix=np.argsort(imp)[::-1][:10]
pd.DataFrame({"dac_trung":[cols[i] for i in ix],"do_quan_trong":imp[ix].round(4)}).to_csv(f"{RES}/hinh_4_6_du_lieu.csv",index=False)
fig,ax=plt.subplots(figsize=(6,3.8)); ax.barh([cols[i] for i in ix][::-1],imp[ix][::-1],color="#C44E52"); ax.set_xlabel("Độ quan trọng (RF)")
save("hinh_4_6_quan_trong")
