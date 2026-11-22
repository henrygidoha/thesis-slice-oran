import os, joblib, numpy as np, matplotlib.pyplot as plt
R=os.path.expanduser("~/thesis_final_one")
pk=joblib.load(R+"/models/slice_clf_v1.joblib"); m,cols=pk["model"],pk["cols"]
imp=m.feature_importances_; ix=np.argsort(imp)[::-1][:10]
fig,ax=plt.subplots(figsize=(6.4,3.8))
ax.barh([cols[i] for i in ix][::-1],imp[ix][::-1],color="#C44E52")
ax.set_xlabel("Impurity-based feature importance (frozen slice_clf_v1)")
plt.tight_layout(); plt.savefig(R+"/figures/feature_importance_frozen.png",dpi=200)
print({cols[i]:round(float(imp[i]),3) for i in ix})
