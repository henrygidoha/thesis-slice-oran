#!/usr/bin/env python3
"""Model selection by cross-validation grouped by run, on the 30 TRAINING runs only.

Same row filter, 33 features and unit decision rule as run_offline_analysis.py.
Every candidate gets default parameters (no tuning) and the same 5 folds.
The test set is not touched. Nothing is written into the thesis folders.
Usage: cp cv_model_selection.py ~/thesis_final_one/run/tools/analysis/ && python3 run/tools/analysis/cv_model_selection.py
"""
import numpy as np, warnings
from scipy import stats
warnings.filterwarnings("ignore")

SRC = "/home/henry/thesis_final_one/run/tools/analysis/run_offline_analysis.py"
src = open(SRC).read()
head = src.split("# Run 2.1 Baselines")[0]
head = head.replace('RES_DIR = os.path.join(ROOT, "results/offline_analysis")', 'RES_DIR = "/tmp/off_res"')
head = head.replace('FIG_DIR = os.path.join(ROOT, "figures")', 'FIG_DIR = "/tmp/off_fig"')
ns = {"__name__": "__main__"}
exec(compile(head, SRC, "exec"), ns)

from sklearn.model_selection import GroupKFold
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
cands = {  # name: (factory, needs scaling)
    "Threshold rule":            (lambda: ns["rule_clf"], False),
    "k-NN (k=5)":                (lambda: KNeighborsClassifier(n_neighbors=5), True),
    "SVM (RBF)":                 (lambda: SVC(kernel="rbf", C=1.0, probability=True, random_state=R), True),
    "MLP (64, 32)":              (lambda: MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=300, random_state=R), True),
    "Logistic regression":       (lambda: LogisticRegression(max_iter=500, random_state=R), True),
    "Random Forest (150)":       (lambda: RandomForestClassifier(n_estimators=150, n_jobs=-1, random_state=R), False),
    "Gradient Boosting":         (lambda: GradientBoostingClassifier(random_state=R), False),
    "HistGradientBoosting":      (lambda: HistGradientBoostingClassifier(random_state=R), False),
    "XGBoost":                   (lambda: XGBW(), False),
}

train_raw, train_clean, y_train, cols = ns["train_raw"], ns["train_clean"], ns["y_train"], ns["base_cols"]
decide = ns["apply_online_decision_rule"]
runs = train_clean["run_dir"].values
folds = list(GroupKFold(5).split(train_clean, y_train, runs))

res = {}
for name, (mk, scale) in cands.items():
    oks = []
    for tr, te in folds:
        te_runs = set(train_clean.iloc[te]["run_dir"])
        X = train_clean.iloc[tr][cols].fillna(0.0); y = y_train.iloc[tr]
        sc = StandardScaler() if scale else None
        if sc is not None: X = sc.fit_transform(X)
        clf = mk().fit(X, y)
        r = decide(train_raw[train_raw["run_dir"].isin(te_runs)], clf, cols, k_windows=10, scaler=sc)
        oks.append(r["correct"].values.astype(bool))
    res[name] = np.concatenate(oks)
    print(f"done {name}", flush=True)

ref = res["Random Forest (150)"]
print("\n%-24s %-8s %-8s %-14s %-6s %s" % ("model", "correct", "acc", "95% CI (%)", "p", "b/c vs RF"))
for name, ok in res.items():
    assert len(ok) == len(ref)
    k, n = int(ok.sum()), len(ok)
    lo, hi = ns["clopper_pearson"](k, n)
    b = int((ref & ~ok).sum()); c = int((~ref & ok).sum())
    p = 1.0 if b + c == 0 else stats.binomtest(min(b, c), b + c, 0.5).pvalue
    print("%-24s %d/%d   %.3f   %4.1f--%4.1f     %.3f  %d/%d" % (name, k, n, k / n, lo * 100, hi * 100, p, b, c))
print("\nUnits are the %d training units; the 5 folds are grouped by run." % len(ref))
