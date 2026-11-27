#!/usr/bin/env python3
"""Evidence for the model choice, on the 30 TRAINING runs only (test set not used).
Part A: repeated 5-fold CV grouped by run, different run splits each repeat -> mean/sd of unit accuracy
        and the paired difference to the Random Forest.
Part B: inference cost per window and size of the saved model.
Usage: cp stability_and_cost.py ~/thesis_final_one/run/tools/analysis/ ; REPEATS=5 python3 run/tools/analysis/stability_and_cost.py
(Part A takes several minutes: it trains 8 models x 5 folds x REPEATS.)
"""
import os, time, numpy as np, joblib, warnings
warnings.filterwarnings("ignore")
SRC = "/home/henry/thesis_final_one/run/tools/analysis/run_offline_analysis.py"
src = open(SRC).read()
head = src.split("# Run 2.1 Baselines")[0]
head = head.replace('RES_DIR = os.path.join(ROOT, "results/offline_analysis")', 'RES_DIR = "/tmp/off_res"')
head = head.replace('FIG_DIR = os.path.join(ROOT, "figures")', 'FIG_DIR = "/tmp/off_fig"')
ns = {"__name__": "__main__"}
exec(compile(head, SRC, "exec"), ns)

from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, HistGradientBoostingClassifier
from xgboost import XGBClassifier

class XGBW:
    def __init__(self):
        self.m = XGBClassifier(random_state=0, n_jobs=-1, eval_metric="mlogloss"); self.classes_ = np.array([1, 2, 3])
    def fit(self, X, y): self.m.fit(X, np.asarray(y) - 1); return self
    def predict(self, X): return self.m.predict(X) + 1
    def predict_proba(self, X): return self.m.predict_proba(X)

R = 0
cands = {
    "k-NN (k=5)":           (lambda: KNeighborsClassifier(n_neighbors=5), True),
    "SVM (RBF)":            (lambda: SVC(kernel="rbf", C=1.0, probability=True, random_state=R), True),
    "MLP (64, 32)":         (lambda: MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=300, random_state=R), True),
    "Logistic regression":  (lambda: LogisticRegression(max_iter=500, random_state=R), True),
    "Random Forest (150)":  (lambda: RandomForestClassifier(n_estimators=150, n_jobs=-1, random_state=R), False),
    "Gradient Boosting":    (lambda: GradientBoostingClassifier(random_state=R), False),
    "HistGradientBoosting": (lambda: HistGradientBoostingClassifier(random_state=R), False),
    "XGBoost":              (lambda: XGBW(), False),
}
train_raw, train_clean, y_train, cols = ns["train_raw"], ns["train_clean"], ns["y_train"], ns["base_cols"]
decide = ns["apply_online_decision_rule"]
REP = int(os.environ.get("REPEATS", "5"))
runs = np.array(sorted(train_raw["run_dir"].unique()))
rng = np.random.RandomState(0)

def fit_model(mk, scale, mask):
    X = train_clean.loc[mask, cols].fillna(0.0); y = y_train[mask]
    sc = StandardScaler() if scale else None
    if sc is not None: X = sc.fit_transform(X)
    return mk().fit(X, y), sc

acc = {n: [] for n in cands}
for rep in range(REP):
    groups = np.array_split(rng.permutation(runs), 5)
    for name, (mk, scale) in cands.items():
        ok = []
        for g in groups:
            te = set(g)
            clf, sc = fit_model(mk, scale, ~train_clean["run_dir"].isin(te))
            r = decide(train_raw[train_raw["run_dir"].isin(te)], clf, cols, k_windows=10, scaler=sc)
            ok.append(r["correct"].values.astype(bool))
        acc[name].append(np.concatenate(ok).mean())
    print(f"repeat {rep+1}/{REP} done", flush=True)

rf = np.array(acc["Random Forest (150)"])
print("\nPART A  unit accuracy over %d repeated CV (90 units each)" % REP)
print("%-22s %-8s %-8s %-18s" % ("model", "mean", "sd", "mean diff to RF (sd)"))
for n, a in acc.items():
    a = np.array(a); d = a - rf
    print("%-22s %.3f    %.3f    %+.3f (%.3f)" % (n, a.mean(), a.std(ddof=1) if REP > 1 else 0, d.mean(), d.std(ddof=1) if REP > 1 else 0))

print("\nPART B  inference cost per window and saved model size (trained on all 30 runs)")
Xs = train_clean[cols].fillna(0.0).iloc[:2000]
print("%-22s %-14s %-10s" % ("model", "us/window", "size (MB)"))
allmask = np.ones(len(train_clean), bool)
for name, (mk, scale) in cands.items():
    clf, sc = fit_model(mk, scale, allmask)
    Z = sc.transform(Xs) if sc is not None else Xs
    clf.predict(Z[:50]); t = time.perf_counter(); clf.predict(Z); dt = (time.perf_counter() - t) / len(Z) * 1e6
    joblib.dump(clf, "/tmp/_m.joblib"); sz = os.path.getsize("/tmp/_m.joblib") / 1e6
    print("%-22s %-14.1f %-10.2f" % (name, dt, sz))
print("\nPython/scikit-learn timings; only the ordering is meaningful. Not the C export (0.66 us).")
