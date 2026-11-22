#!/usr/bin/env python3
"""Offline Analysis Suite for Thesis

Implements:
- Part 1: Confusion matrix, per-run accuracy and Clopper-Pearson 95% CIs on 18 perm runs.
- Part 2: Baseline classifiers (rule-based, kNN, SVM-RBF, MLP, Logistic Regression, RF) + Feature ablation.
- Part 3: Accuracy vs number of windows (k = 1..10) with tie-breaking rules.
- Figures and CSV outputs.
"""
import os, sys, math, json, warnings
import numpy as np
import pandas as pd
import joblib
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

warnings.filterwarnings("ignore")

ROOT = "/home/henry/thesis_final_one"
DATA_DIR = os.path.join(ROOT, "run/data")
RES_DIR = os.path.join(ROOT, "results/offline_analysis")
FIG_DIR = os.path.join(ROOT, "figures")
os.makedirs(RES_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)

MODEL_PATH = os.path.join(ROOT, "models/slice_clf_v1.joblib")
TRAIN_TSV = os.path.join(DATA_DIR, "batch_20261029_223406/batch_log.tsv")
TEST_TSV = os.path.join(DATA_DIR, "batch_20261031_135310/batch_log.tsv")
GATE_KBPS = 5.0
RANDOM_STATE = 0

def clopper_pearson(k, n, alpha=0.05):
    """Clopper-Pearson exact binomial confidence interval."""
    if n == 0:
        return 0.0, 0.0
    low = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2, k, n - k + 1))
    high = 1.0 if k == n else float(stats.beta.ppf(1 - alpha / 2, k + 1, n - k))
    return low, high

print("Loading dataset batches...")
def load_batch(tsv_path, design_name):
    dfs = []
    for line in open(tsv_path).readlines()[1:]:
        p = line.strip().split("\t")
        if len(p) >= 4 and p[2] == "OK":
            rdir = p[3]
            f = os.path.join(rdir, "dataset_v2.csv")
            if not os.path.exists(f):
                f = os.path.join(rdir, "dataset.csv")
            d = pd.read_csv(f)
            d["run_dir"] = os.path.basename(rdir)
            d["design"] = design_name
            dfs.append(d)
    return pd.concat(dfs, ignore_index=True)

train_raw = load_batch(TRAIN_TSV, "hard")
test_raw = load_batch(TEST_TSV, "perm")

pack = joblib.load(MODEL_PATH)
model_v1 = pack["model"]
base_cols = pack["cols"]

print(f"Train runs: {train_raw['run_dir'].nunique()} | Test runs: {test_raw['run_dir'].nunique()}")

# Online decision rule helper
def apply_online_decision_rule(df_in, model, feature_cols, k_windows=10, scaler=None):
    kbps = (df_in["dl_bytes_per_s"].fillna(0) + df_in["ul_bytes_per_s"].fillna(0)) * 8 / 1e3
    g = df_in[kbps > GATE_KBPS].copy()
    if len(g) > 0:
        X = g[feature_cols].fillna(0.0)
        if scaler is not None:
            X = scaler.transform(X)
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X)
            classes = model.classes_
            g["pred"] = classes[np.argmax(probs, axis=1)]
            for i, c in enumerate(classes):
                g[f"prob_{c}"] = probs[:, i]
        else:
            g["pred"] = model.predict(X)
    
    results = []
    for (rdir, cid), grp in df_in.groupby(["run_dir", "cu_ue_id"]):
        y_true = int(grp["label_manifest"].iloc[0])
        gs = g[(g["run_dir"] == rdir) & (g["cu_ue_id"] == cid)].sort_values("window_start_utc")
        n_pass = len(gs)
        
        # Count votes
        votes = {1: 0, 2: 0, 3: 0}
        if n_pass >= 3:
            sub = gs.head(k_windows)
            vc = sub["pred"].value_counts().to_dict()
            for c in [1, 2, 3]:
                votes[c] = vc.get(c, 0)
            
            # Tie breaking with mean probability if available
            max_votes = max(votes.values())
            candidates = [c for c, v in votes.items() if v == max_votes]
            if len(candidates) == 1:
                pred = candidates[0]
            else:
                # Tie break using probability
                best_c = candidates[0]
                best_prob = -1.0
                for c in candidates:
                    col_p = f"prob_{c}"
                    p_mean = sub[col_p].mean() if col_p in sub.columns else 0.0
                    if p_mean > best_prob:
                        best_prob = p_mean
                        best_c = c
                pred = best_c
            skipped = False
        else:
            pred = -1
            skipped = True
            
        results.append({
            "run_dir": rdir,
            "cu_ue_id": cid,
            "y_true": y_true,
            "y_pred": pred,
            "n_pass": n_pass,
            "vote_1": votes[1],
            "vote_2": votes[2],
            "vote_3": votes[3],
            "skipped": skipped,
            "correct": (pred == y_true)
        })
    return pd.DataFrame(results)

# ------------------------------------------------------------------------------
# PART 1: CONFUSION MATRIX & PER-RUN ACCURACY
# ------------------------------------------------------------------------------
print("\n--- Part 1: Evaluating slice_clf_v1 on 18 perm runs ---")
p1_df = apply_online_decision_rule(test_raw, model_v1, base_cols, k_windows=10)
p1_df.to_csv(os.path.join(RES_DIR, "perm18_predictions.csv"), index=False)

# Confusion Matrix
from sklearn.metrics import confusion_matrix
cm = confusion_matrix(p1_df["y_true"], p1_df["y_pred"], labels=[1, 2, 3])
cm_norm = cm.astype(float) / cm.sum(axis=1)[:, np.newaxis]

print("Confusion Matrix (Counts):")
print(cm)
print("Confusion Matrix (Normalized by row):")
print(np.round(cm_norm, 4))

# Accuracy per class and overall
classes_str = ["eMBB (1)", "URLLC (2)", "mMTC (3)"]
acc_summary = []
for c_idx, c_name in enumerate(classes_str, start=1):
    sub = p1_df[p1_df["y_true"] == c_idx]
    k_c = sub["correct"].sum()
    n_c = len(sub)
    lo, hi = clopper_pearson(k_c, n_c)
    acc_summary.append({
        "Lớp": c_name,
        "k": k_c,
        "n": n_c,
        "Accuracy": k_c / n_c,
        "CI_95_Low": lo,
        "CI_95_High": hi
    })

k_tot = p1_df["correct"].sum()
n_tot = len(p1_df)
lo_tot, hi_tot = clopper_pearson(k_tot, n_tot)
acc_summary.append({
    "Lớp": "Tổng cộng",
    "k": k_tot,
    "n": n_tot,
    "Accuracy": k_tot / n_tot,
    "CI_95_Low": lo_tot,
    "CI_95_High": hi_tot
})
df_acc_classes = pd.DataFrame(acc_summary)
print("\nAccuracy per class and overall:")
print(df_acc_classes)

# Per-run accuracy
per_run = p1_df.groupby("run_dir").agg(
    k=("correct", "sum"),
    n=("correct", "count")
).reset_index()
per_run["accuracy"] = per_run["k"] / per_run["n"]
per_run["ci_low"] = [clopper_pearson(r.k, r.n)[0] for _, r in per_run.iterrows()]
per_run["ci_high"] = [clopper_pearson(r.k, r.n)[1] for _, r in per_run.iterrows()]
per_run.to_csv(os.path.join(RES_DIR, "per_run_accuracy.csv"), index=False)
print("\nPer-run accuracy (head):")
print(per_run.head())

# Plot 1: Confusion Matrix
fig, ax = plt.subplots(figsize=(6, 5))
im = ax.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
ax.figure.colorbar(im, ax=ax)
ax.set(xticks=np.arange(cm.shape[1]),
       yticks=np.arange(cm.shape[0]),
       xticklabels=["eMBB", "URLLC", "mMTC"],
       yticklabels=["eMBB", "URLLC", "mMTC"],
       title="Confusion matrix (18 permuted test runs, 54 units)",
       ylabel="True label",
       xlabel="Predicted label")
thresh = cm.max() / 2.
for i in range(cm.shape[0]):
    for j in range(cm.shape[1]):
        ax.text(j, i, f"{cm[i, j]}\n({cm_norm[i, j]*100:.1f}%)",
                ha="center", va="center",
                color="white" if cm[i, j] > thresh else "black")
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "confusion_matrix_perm18.png"), dpi=200)
plt.close(fig)

# Plot 2: Per-run Accuracy with CI
fig, ax = plt.subplots(figsize=(10, 4.5))
x_idx = np.arange(len(per_run))
y_err = [per_run["accuracy"] - per_run["ci_low"], per_run["ci_high"] - per_run["accuracy"]]
ax.errorbar(x_idx, per_run["accuracy"], yerr=y_err, fmt='o', color='#1f77b4', ecolor='#aec7e8', elinewidth=2, capsize=4, label="Per-run accuracy (95% CI)")
ax.axhline(k_tot / n_tot, color='r', linestyle='--', label=f"Pooled accuracy: {k_tot/n_tot:.3f} (48/54)")
ax.set_xticks(x_idx)
ax.set_xticklabels([f"R{i+1}" for i in range(len(per_run))], rotation=0)
ax.set_ylabel("Accuracy (3 UEs per run)")
ax.set_xlabel("Test run index")
ax.set_ylim(-0.05, 1.15)
ax.set_title("Per-run accuracy on the 18 permuted test runs")
ax.grid(True, linestyle=':', alpha=0.6)
ax.legend(loc="lower left")
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "per_run_accuracy_ci.png"), dpi=200)
plt.close(fig)

# ------------------------------------------------------------------------------
# PART 2: BASELINES + FEATURE ABLATION
# ------------------------------------------------------------------------------
print("\n--- Part 2: Baselines & Ablation Studies ---")
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

# Prepare train and test data for model fitting
train_clean = train_raw[(train_raw.phase == "traffic") & (train_raw.label_agree.astype(str) != "False") & (train_raw.b_dt_ok.astype(str) == "True")].copy()
y_train = train_clean["label_manifest"].astype(int)

# 2.1 a) Rule-based classifier derived from train set only
# Analyze training distributions of dl_bytes_per_s, ul_bytes_per_s, dl_mean_pkt_size, ul_mean_pkt_size
train_clean["tot_bps"] = (train_clean["dl_bytes_per_s"].fillna(0) + train_clean["ul_bytes_per_s"].fillna(0))
train_clean["tot_pkts"] = (train_clean["dl_pkt_per_s"].fillna(0) + train_clean["ul_pkt_per_s"].fillna(0))
train_clean["mean_pkt"] = np.where(train_clean["tot_pkts"] > 0, train_clean["tot_bps"] / train_clean["tot_pkts"], 0.0)

print("Training profile distributions for rule deduction:")
for sst in [1, 2, 3]:
    sub = train_clean[train_clean["label_manifest"] == sst]
    print(f"SST {sst}: tot_kbps median={sub['tot_bps'].median()*8/1e3:.1f}, mean_pkt median={sub['mean_pkt'].median():.1f}")

# Dedicated simple Rule Classifier
class SimpleRuleClassifier:
    def __init__(self, embb_kbps=2000.0, urllc_mean_pkt=220.0):
        self.embb_kbps = embb_kbps
        self.urllc_mean_pkt = urllc_mean_pkt
        self.classes_ = np.array([1, 2, 3])
    def fit(self, X, y):
        return self
    def predict(self, X):
        # Expect X to be DataFrame with dl_bytes_per_s, ul_bytes_per_s, dl_mean_pkt_size, ul_mean_pkt_size
        preds = []
        for idx, row in X.iterrows():
            tot_kbps = (row.get("dl_bytes_per_s", 0) + row.get("ul_bytes_per_s", 0)) * 8 / 1e3
            d_sz = row.get("dl_mean_pkt_size", 0) or 0
            u_sz = row.get("ul_mean_pkt_size", 0) or 0
            sz = max(d_sz, u_sz)
            if tot_kbps >= self.embb_kbps:
                preds.append(1) # eMBB
            elif sz >= self.urllc_mean_pkt:
                preds.append(2) # URLLC
            else:
                preds.append(3) # mMTC
        return np.array(preds)

rule_clf = SimpleRuleClassifier(embb_kbps=2000.0, urllc_mean_pkt=220.0)

# Models dictionary
models_to_run = {
    "Luat nguong don gian (Rule-based)": (rule_clf, False),
    "k-Nearest Neighbors (k=5)": (KNeighborsClassifier(n_neighbors=5), True),
    "SVM (RBF Kernel, C=1.0)": (SVC(kernel="rbf", C=1.0, probability=True, random_state=RANDOM_STATE), True),
    "MLP nho (hidden=64,32)": (MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=300, random_state=RANDOM_STATE), True),
    "Logistic Regression (L2)": (LogisticRegression(max_iter=500, random_state=RANDOM_STATE), True),
    "Random Forest (150 trees, slice_clf_v1)": (model_v1, False)
}

ablation_results = []

def eval_model_on_features(m, scaler, cols, name_desc, category="Baseline"):
    # Window-level accuracy on traffic windows
    test_clean = test_raw[(test_raw.phase == "traffic") & (test_raw.label_agree.astype(str) != "False") & (test_raw.b_dt_ok.astype(str) == "True")].copy()
    X_test_win = test_clean[cols].fillna(0.0)
    if scaler is not None:
        X_test_win = scaler.transform(X_test_win)
    p_win = m.predict(X_test_win)
    acc_win = (p_win == test_clean["label_manifest"].astype(int)).mean()
    
    # Unit-level accuracy using standard online rule
    res_unit = apply_online_decision_rule(test_raw, m, cols, k_windows=10, scaler=scaler)
    k = res_unit["correct"].sum()
    n = len(res_unit)
    lo, hi = clopper_pearson(k, n)
    acc_u = k / n
    print(f"[{category}] {name_desc:<45}: Acc Unit = {acc_u:.4f} ({k}/{n}) [{lo:.3f}, {hi:.3f}] | Acc Win = {acc_win:.4f}")
    return {
        "Danh mục": category,
        "Cấu hình": name_desc,
        "Số đặc trưng": len(cols),
        "Acc Cửa sổ": acc_win,
        "Acc Đơn vị": acc_u,
        "k": k,
        "n": n,
        "CI_95_Low": lo,
        "CI_95_High": hi
    }

# Run 2.1 Baselines
for m_name, (clf, need_scale) in models_to_run.items():
    if m_name == "Random Forest (150 trees, slice_clf_v1)":
        scaler = None
        fitted_m = clf
    elif m_name.startswith("Luat"):
        scaler = None
        fitted_m = clf
    else:
        scaler = StandardScaler() if need_scale else None
        X_tr = train_clean[base_cols].fillna(0.0)
        if scaler is not None:
            X_tr = scaler.fit_transform(X_tr)
        fitted_m = clf.fit(X_tr, y_train)
    ablation_results.append(eval_model_on_features(fitted_m, scaler, base_cols, m_name, "Baseline"))

# 2.2 Feature Ablations using Random Forest (150 trees)
# Define feature subsets
# 1. Bỏ nhóm "hướng":
dir_cols = [c for c in base_cols if any(c.startswith(k) for k in ["dl_", "ul_", "d_dl_", "d_ul_", "d_txsdu", "d_rxsdu", "d_txpdu", "d_rxpdu"])]
no_dir_cols = [c for c in base_cols if c not in dir_cols]

# 2. Không phân hướng tổng hợp:
# Add aggregated non-directional features
train_clean_agg = train_clean.copy()
test_raw_agg = test_raw.copy()

for df in [train_clean_agg, test_raw_agg]:
    df["tot_bytes_per_s"] = df["dl_bytes_per_s"].fillna(0) + df["ul_bytes_per_s"].fillna(0)
    df["tot_pkt_per_s"] = df["dl_pkt_per_s"].fillna(0) + df["ul_pkt_per_s"].fillna(0)
    df["tot_mean_pkt_size"] = np.where(df["tot_pkt_per_s"] > 0, df["tot_bytes_per_s"] / df["tot_pkt_per_s"], 0.0)

agg_non_dir = ["tot_bytes_per_s", "tot_pkt_per_s", "tot_mean_pkt_size", "phr_mean", "bsr_mean", "bsr_max", "txbuf_occ_bytes_mean", "txbuf_occ_bytes_max"]

# 3. Chỉ kích thước gói vs Chỉ tốc độ:
pkt_sz_cols = ["dl_mean_pkt_size", "ul_mean_pkt_size"]
speed_cols = ["dl_bytes_per_s", "ul_bytes_per_s", "dl_pkt_per_s", "ul_pkt_per_s"]

# 4. Bỏ lần lượt từng nhóm:
harq_cols = ["d_dl_harq_round0", "d_ul_harq_round0"]
prb_tbs_cols = ["d_dl_aggr_tbs", "d_ul_aggr_tbs", "d_dl_aggr_prb", "d_ul_aggr_prb", "dl_curr_tbs_mean", "dl_curr_tbs_max", "dl_sched_rb_mean"]
bsr_phr_cols = ["phr_mean", "bsr_mean", "bsr_max"]
rlc_cols = ["d_txsdu_bytes", "d_rxsdu_bytes", "d_txsdu_pkts", "d_rxsdu_pkts", "d_txpdu_bytes_rlc", "d_rxpdu_bytes_rlc", "d_txpdu_retx_pkts", "txbuf_occ_bytes_mean", "txbuf_occ_bytes_max"]
pdcp_cols = ["d_txpdu_bytes_pdcp", "d_rxpdu_bytes_pdcp", "d_txpdu_pkts_pdcp", "d_rxpdu_pkts_pdcp", "dl_bytes_per_s", "ul_bytes_per_s", "dl_pkt_per_s", "ul_pkt_per_s", "dl_mean_pkt_size", "ul_mean_pkt_size"]

ablation_configs = [
    ("Bo nhom huong (tat ca dl_/ul_/tx/rx)", no_dir_cols, train_clean, test_raw),
    ("Chi giu dac trung tong hop khong phan huong", agg_non_dir, train_clean_agg, test_raw_agg),
    ("Chi dac trung kich thuoc goi (mean pkt size)", pkt_sz_cols, train_clean, test_raw),
    ("Chi dac trung toc do (bytes/s, pkt/s)", speed_cols, train_clean, test_raw),
    ("Bo nhom HARQ (dl/ul harq_round0)", [c for c in base_cols if c not in harq_cols], train_clean, test_raw),
    ("Bo nhom PRB/TBS (MAC resource/tbs)", [c for c in base_cols if c not in prb_tbs_cols], train_clean, test_raw),
    ("Bo nhom BSR/PHR (buffer & power)", [c for c in base_cols if c not in bsr_phr_cols], train_clean, test_raw),
    ("Bo nhom RLC (SDU/PDU/retx/txbuf)", [c for c in base_cols if c not in rlc_cols], train_clean, test_raw),
    ("Bo nhom PDCP (throughput/rate/pkt_sz)", [c for c in base_cols if c not in pdcp_cols], train_clean, test_raw),
]

for desc, cols_sub, tr_df, te_df in ablation_configs:
    rf_sub = RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1)
    rf_sub.fit(tr_df[cols_sub].fillna(0.0), y_train)
    # evaluate
    # Custom eval call
    test_clean = te_df[(te_df.phase == "traffic") & (te_df.label_agree.astype(str) != "False") & (te_df.b_dt_ok.astype(str) == "True")].copy()
    p_win = rf_sub.predict(test_clean[cols_sub].fillna(0.0))
    acc_win = (p_win == test_clean["label_manifest"].astype(int)).mean()
    
    res_unit = apply_online_decision_rule(te_df, rf_sub, cols_sub, k_windows=10, scaler=None)
    k = res_unit["correct"].sum()
    n = len(res_unit)
    lo, hi = clopper_pearson(k, n)
    acc_u = k / n
    print(f"[Ablation] {desc:<45}: Acc Unit = {acc_u:.4f} ({k}/{n}) [{lo:.3f}, {hi:.3f}] | Acc Win = {acc_win:.4f}")
    ablation_results.append({
        "Danh mục": "Ablation",
        "Cấu hình": desc,
        "Số đặc trưng": len(cols_sub),
        "Acc Cửa sổ": acc_win,
        "Acc Đơn vị": acc_u,
        "k": k,
        "n": n,
        "CI_95_Low": lo,
        "CI_95_High": hi
    })

df_ablation = pd.DataFrame(ablation_results)
df_ablation.to_csv(os.path.join(RES_DIR, "baseline_ablation.csv"), index=False)

# Plot Part 2: Baseline and Ablation
fig, ax = plt.subplots(figsize=(10, 6))
y_pos = np.arange(len(df_ablation))
y_err = [df_ablation["Acc Đơn vị"] - df_ablation["CI_95_Low"], df_ablation["CI_95_High"] - df_ablation["Acc Đơn vị"]]
colors = ['#2ca02c' if d == 'Baseline' else '#1f77b4' for d in df_ablation['Danh mục']]
ax.barh(y_pos, df_ablation["Acc Đơn vị"], xerr=y_err, align='center', color=colors, alpha=0.8, capsize=3)
ax.set_yticks(y_pos)
ax.set_yticklabels(df_ablation["Cấu hình"])
ax.invert_yaxis()
ax.set_xlabel("Unit accuracy (95% CI)")
ax.set_xlim(0, 1.05)
ax.axvline(0.8889, color='red', linestyle='--', label="slice_clf_v1 (88.9%)")
ax.grid(True, linestyle=':', alpha=0.6)
ax.set_title("Baselines and feature ablations (54 test units)")
from matplotlib.patches import Patch; h,l=ax.get_legend_handles_labels(); ax.legend(h+[Patch(color="#2ca02c",alpha=.8),Patch(color="#1f77b4",alpha=.8)],l+["Baselines","Feature ablations"],loc="upper center",bbox_to_anchor=(0.5,-0.12),ncol=3,frameon=False)
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "baseline_ablation.png"), dpi=200)
plt.close(fig)

# ------------------------------------------------------------------------------
# PART 3: ACCURACY VS NUMBER OF WINDOWS
# ------------------------------------------------------------------------------
print("\n--- Part 3: Accuracy vs Number of Windows (k = 1..10) ---")
k_rows = []
for k in range(1, 11):
    res_k = apply_online_decision_rule(test_raw, model_v1, base_cols, k_windows=k)
    k_correct = res_k["correct"].sum()
    n_total = len(res_k)
    n_decided = (~res_k["skipped"]).sum()
    lo, hi = clopper_pearson(k_correct, n_total)
    acc = k_correct / n_total
    k_rows.append({
        "k": k,
        "Đơn vị quyết định": n_decided,
        "Đơn vị đúng": k_correct,
        "Tổng đơn vị": n_total,
        "Accuracy": acc,
        "CI_95_Low": lo,
        "CI_95_High": hi,
        "Độ trễ tối thiểu (s)": float(k)
    })

df_k = pd.DataFrame(k_rows)
df_k.to_csv(os.path.join(RES_DIR, "accuracy_vs_windows.csv"), index=False)
print(df_k.to_string(index=False))

# Plot Part 3: Accuracy vs k windows
fig, ax = plt.subplots(figsize=(7, 4.5))
y_err_k = [df_k["Accuracy"] - df_k["CI_95_Low"], df_k["CI_95_High"] - df_k["Accuracy"]]
ax.errorbar(df_k["k"], df_k["Accuracy"], yerr=y_err_k, fmt='-o', color='#d62728', ecolor='#ff9896', elinewidth=2, capsize=4, label="Unit accuracy (95% CI)")
ax.set_xticks(df_k["k"])
ax.set_xlabel("Number of observed windows (k)")
ax.set_ylabel("Unit accuracy")
ax.set_ylim(0.5, 1.02)
ax.set_title("Classification accuracy vs. number of observed windows k")
ax.grid(True, linestyle=':', alpha=0.6)
ax.axhline(0.8889, color='black', linestyle=':', label="Accuracy at k = 10 (88.9%)")
ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(os.path.join(FIG_DIR, "accuracy_vs_windows.png"), dpi=200)
plt.close(fig)

print("\nOffline Analysis Script Completed Successfully!")
