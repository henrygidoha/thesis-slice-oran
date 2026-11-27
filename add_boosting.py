#!/usr/bin/env python3
"""Post hoc baselines: Gradient Boosting, HistGradientBoosting, XGBoost.

Uses the exact pipeline of run_offline_analysis.py: same 30 training runs, same row
filter, same 33 features, same 54 test units, same unit decision rule (gate, >=3 windows,
vote over 10 windows). Default parameters, no tuning. Nothing is written into the
thesis folders (figures and CSV of the original script go to /tmp).
Usage: cp add_boosting.py ~/thesis_final_one/run/tools/analysis/ && python3 add_boosting.py
"""
import numpy as np, warnings
from scipy import stats
warnings.filterwarnings("ignore")

SRC = "/home/henry/thesis_final_one/run/tools/analysis/run_offline_analysis.py"
src = open(SRC).read()
marker = "# Run 2.1 Baselines"
assert marker in src, "marker not found in run_offline_analysis.py"
head = src.split(marker)[0]
# keep the original outputs untouched
head = head.replace('RES_DIR = os.path.join(ROOT, "results/offline_analysis")', 'RES_DIR = "/tmp/off_res"')
head = head.replace('FIG_DIR = os.path.join(ROOT, "figures")', 'FIG_DIR = "/tmp/off_fig"')
ns = {"__name__": "__main__"}
exec(compile(head, SRC, "exec"), ns)

from sklearn.ensemble import GradientBoostingClassifier, HistGradientBoostingClassifier
from xgboost import XGBClassifier

class XGBW:
    """XGBoost needs labels 0..2; the thesis uses 1..3."""
    def __init__(self):
        self.m = XGBClassifier(random_state=0, n_jobs=-1, eval_metric="mlogloss")
        self.classes_ = np.array([1, 2, 3])
    def fit(self, X, y):
        self.m.fit(X, np.asarray(y) - 1); return self
    def predict(self, X):
        return self.m.predict(X) + 1
    def predict_proba(self, X):
        return self.m.predict_proba(X)

train_clean, y_train, base_cols = ns["train_clean"], ns["y_train"], ns["base_cols"]
decide, test_raw, model_v1 = ns["apply_online_decision_rule"], ns["test_raw"], ns["model_v1"]
X_tr = train_clean[base_cols].fillna(0.0)

ref = decide(test_raw, model_v1, base_cols, k_windows=10, scaler=None)
ref_ok = ref["correct"].values.astype(bool)
print(f"Random Forest (reference): {ref_ok.sum()}/{len(ref_ok)}  (EXPECT 48/54)")

new = {
    "Gradient Boosting (sklearn, defaults)": GradientBoostingClassifier(random_state=0),
    "HistGradientBoosting (sklearn, defaults)": HistGradientBoostingClassifier(random_state=0),
    "XGBoost (defaults)": XGBW(),
}
print("\n%-42s %-8s %-16s %-6s %s" % ("model", "correct", "95% CI (%)", "p", "b/c"))
for name, clf in new.items():
    clf.fit(X_tr, y_train)
    r = decide(test_raw, clf, base_cols, k_windows=10, scaler=None)
    ok = r["correct"].values.astype(bool)
    assert len(ok) == len(ref_ok), "different unit sets"
    k, n = int(ok.sum()), len(ok)
    lo, hi = ns["clopper_pearson"](k, n)
    b = int((ref_ok & ~ok).sum())   # RF right, model wrong
    c = int((~ref_ok & ok).sum())   # RF wrong, model right
    p = 1.0 if b + c == 0 else stats.binomtest(min(b, c), b + c, 0.5).pvalue
    print("%-42s %d/%d    %4.1f--%4.1f        %.3f  %d/%d" % (name, k, n, lo*100, hi*100, p, b, c))
print("\nPost hoc: added after the main comparison; the Random Forest stays the reported model.")
