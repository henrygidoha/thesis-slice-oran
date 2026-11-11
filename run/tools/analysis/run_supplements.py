#!/usr/bin/env python3
import os, sys, warnings, json
import numpy as np
import pandas as pd
import joblib
from scipy import stats
from sklearn.preprocessing import StandardScaler
from sklearn.neighbors import KNeighborsClassifier
from sklearn.svm import SVC
from sklearn.neural_network import MLPClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier

warnings.filterwarnings("ignore")

ROOT = "/home/henry/thesis_final_one"
TOOLS = os.path.join(ROOT, "run/tools")
sys.path.insert(0, TOOLS)
import build_dataset as bd

DATA_DIR = os.path.join(ROOT, "run/data")
RES_DIR = os.path.join(ROOT, "results/offline_analysis")
TRAIN_TSV = os.path.join(DATA_DIR, "batch_20261029_223406/batch_log.tsv")
TEST_TSV = os.path.join(DATA_DIR, "batch_20261031_135310/batch_log.tsv")
MODEL_PATH = os.path.join(ROOT, "models/slice_clf_v1.joblib")
GATE_KBPS = 5.0
RANDOM_STATE = 0

pack = joblib.load(MODEL_PATH)
model_v1 = pack["model"]
base_cols = pack["cols"]

# ------------------------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------------------------
def load_batch(tsv_path, design_name):
    dfs = []
    for line in open(tsv_path).readlines()[1:]:
        p = line.strip().split("\t")
        if len(p) >= 4 and p[2] == "OK":
            rdir = p[3]
            f = os.path.join(rdir, "dataset_v2.csv")
            if not os.path.exists(f): f = os.path.join(rdir, "dataset.csv")
            d = pd.read_csv(f)
            d["run_dir"] = os.path.basename(rdir)
            d["design"] = design_name
            dfs.append(d)
    return pd.concat(dfs, ignore_index=True)

df_train_raw = load_batch(TRAIN_TSV, "hard")
df_test_raw = load_batch(TEST_TSV, "perm")

train_clean = df_train_raw[(df_train_raw.phase == "traffic") & (df_train_raw.label_agree.astype(str) != "False") & (df_train_raw.b_dt_ok.astype(str) == "True")].copy()
y_train = train_clean["label_manifest"].astype(int)

# Decision rule function
def apply_decision(df_in, m, cols, scaler=None, k_windows=10):
    kbps = (df_in["dl_bytes_per_s"].fillna(0) + df_in["ul_bytes_per_s"].fillna(0)) * 8 / 1e3
    g = df_in[kbps > GATE_KBPS].copy()
    if len(g) > 0:
        X = g[cols].fillna(0.0)
        if scaler is not None:
            X = scaler.transform(X)
        if hasattr(m, "predict_proba"):
            probs = m.predict_proba(X)
            classes = m.classes_
            g["pred"] = classes[np.argmax(probs, axis=1)]
            for i, c in enumerate(classes):
                g[f"prob_{c}"] = probs[:, i]
        else:
            g["pred"] = m.predict(X)
            
    res = {}
    for (rdir, cid), grp in df_in.groupby(["run_dir", "cu_ue_id"]):
        y_true = int(grp["label_manifest"].iloc[0])
        gs = g[(g["run_dir"] == rdir) & (g["cu_ue_id"] == cid)].sort_values("window_start_utc")
        n_pass = len(gs)
        if n_pass >= 3:
            sub = gs.head(k_windows)
            vc = sub["pred"].value_counts().to_dict()
            votes = {c: vc.get(c, 0) for c in [1, 2, 3]}
            max_v = max(votes.values())
            cands = [c for c, v in votes.items() if v == max_v]
            if len(cands) == 1:
                pred = cands[0]
            else:
                best_c, best_p = cands[0], -1.0
                for c in cands:
                    p_mean = sub[f"prob_{c}"].mean() if f"prob_{c}" in sub.columns else 0.0
                    if p_mean > best_p:
                        best_p = p_mean
                        best_c = c
                pred = best_c
        else:
            pred = -1
        res[(rdir, cid)] = {"y_true": y_true, "y_pred": pred, "correct": (pred == y_true)}
    return res

print("================================================================================")
print("A1. DANH SACH DAC TRUNG BO NHOM HUONG VA TONG HOP KHONG PHAN HUONG")
print("================================================================================")
dir_cols = [c for c in base_cols if any(c.startswith(k) for k in ["dl_", "ul_", "d_dl_", "d_ul_", "d_txsdu", "d_rxsdu", "d_txpdu", "d_rxpdu"])]
no_dir_cols = [c for c in base_cols if c not in dir_cols]
print(f"1. Cac dac trung nguyen ban bo nhom huong (tong = {len(no_dir_cols)}):")
for i, c in enumerate(no_dir_cols, 1):
    print(f"   {i}. {c}")

# Non-directional aggregated
for df in [train_clean, df_test_raw]:
    df["tot_bytes_per_s"] = df["dl_bytes_per_s"].fillna(0) + df["ul_bytes_per_s"].fillna(0)
    df["tot_pkt_per_s"] = df["dl_pkt_per_s"].fillna(0) + df["ul_pkt_per_s"].fillna(0)
    df["tot_mean_pkt_size"] = np.where(df["tot_pkt_per_s"] > 0, df["tot_bytes_per_s"] / df["tot_pkt_per_s"], 0.0)

agg_non_dir = ["tot_bytes_per_s", "tot_pkt_per_s", "tot_mean_pkt_size", "phr_mean", "bsr_mean", "bsr_max", "txbuf_occ_bytes_mean", "txbuf_occ_bytes_max"]
print(f"\n2. Cac dac trung tong hop khong phan huong (tong = {len(agg_non_dir)}):")
for i, c in enumerate(agg_non_dir, 1):
    print(f"   {i}. {c}")

print("\n================================================================================")
print("A2. BANG CHEO HUONG TRUYEN (meta_direction) x LOP (TRAIN 30 RUN vs TEST 18 RUN)")
print("================================================================================")
def cross_tab(tsv_path, name):
    rows = []
    for line in open(tsv_path).readlines()[1:]:
        p = line.strip().split("\t")
        if len(p) >= 4 and p[2] == "OK":
            f = os.path.join(p[3], "dataset_v2.csv")
            if not os.path.exists(f): f = os.path.join(p[3], "dataset.csv")
            df = pd.read_csv(f)
            for cid, grp in df.groupby("cu_ue_id"):
                rows.append({
                    "profile": grp["profile"].iloc[0],
                    "direction": grp["meta_direction"].iloc[0]
                })
    ct = pd.crosstab(pd.DataFrame(rows)["direction"], pd.DataFrame(rows)["profile"], margins=True)
    print(f"--- {name} (tong don vi = {len(rows)}) ---")
    print(ct)
    return ct

cross_tab(TRAIN_TSV, "TRAIN BATCH 223406 (30 run hard)")
cross_tab(TEST_TSV, "TEST BATCH 135310 (18 run perm)")

print("\n================================================================================")
print("A4. KIEM DINH MCNEMAR CHINH XAC & BANG 6 DON VI RF SAI")
print("================================================================================")
# Build models
class SimpleRuleClassifier:
    def __init__(self, embb_kbps=2000.0, urllc_mean_pkt=220.0):
        self.embb_kbps = embb_kbps
        self.urllc_mean_pkt = urllc_mean_pkt
        self.classes_ = np.array([1, 2, 3])
    def fit(self, X, y): return self
    def predict(self, X):
        preds = []
        for idx, row in X.iterrows():
            tot_kbps = (row.get("dl_bytes_per_s", 0) + row.get("ul_bytes_per_s", 0)) * 8 / 1e3
            sz = max(row.get("dl_mean_pkt_size", 0) or 0, row.get("ul_mean_pkt_size", 0) or 0)
            if tot_kbps >= self.embb_kbps: preds.append(1)
            elif sz >= self.urllc_mean_pkt: preds.append(2)
            else: preds.append(3)
        return np.array(preds)

rule_clf = SimpleRuleClassifier()

# Fit models
models_dict = {
    "Luat nguong don gian": (rule_clf, None, ["dl_bytes_per_s","ul_bytes_per_s","dl_mean_pkt_size","ul_mean_pkt_size"], df_test_raw),
    "kNN (k=5)": (KNeighborsClassifier(n_neighbors=5).fit(StandardScaler().fit_transform(train_clean[base_cols].fillna(0.0)), y_train), StandardScaler().fit(train_clean[base_cols].fillna(0.0)), base_cols, df_test_raw),
    "SVM (RBF)": (SVC(kernel="rbf", C=1.0, probability=True, random_state=RANDOM_STATE).fit(StandardScaler().fit_transform(train_clean[base_cols].fillna(0.0)), y_train), StandardScaler().fit(train_clean[base_cols].fillna(0.0)), base_cols, df_test_raw),
    "MLP (64,32)": (MLPClassifier(hidden_layer_sizes=(64,32), max_iter=300, random_state=RANDOM_STATE).fit(StandardScaler().fit_transform(train_clean[base_cols].fillna(0.0)), y_train), StandardScaler().fit(train_clean[base_cols].fillna(0.0)), base_cols, df_test_raw),
    "Logistic Regression": (LogisticRegression(max_iter=500, random_state=RANDOM_STATE).fit(StandardScaler().fit_transform(train_clean[base_cols].fillna(0.0)), y_train), StandardScaler().fit(train_clean[base_cols].fillna(0.0)), base_cols, df_test_raw),
    "Bo nhom huong": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[no_dir_cols].fillna(0.0), y_train), None, no_dir_cols, df_test_raw),
    "Tong hop khong huong": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[agg_non_dir].fillna(0.0), y_train), None, agg_non_dir, df_test_raw),
    "Chi kich thuoc goi": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[["dl_mean_pkt_size","ul_mean_pkt_size"]].fillna(0.0), y_train), None, ["dl_mean_pkt_size","ul_mean_pkt_size"], df_test_raw),
    "Chi toc do": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[["dl_bytes_per_s","ul_bytes_per_s","dl_pkt_per_s","ul_pkt_per_s"]].fillna(0.0), y_train), None, ["dl_bytes_per_s","ul_bytes_per_s","dl_pkt_per_s","ul_pkt_per_s"], df_test_raw),
    "Bo HARQ": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[[c for c in base_cols if c not in ["d_dl_harq_round0","d_ul_harq_round0"]]].fillna(0.0), y_train), None, [c for c in base_cols if c not in ["d_dl_harq_round0","d_ul_harq_round0"]], df_test_raw),
    "Bo PRB/TBS": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[[c for c in base_cols if not any(k in c for k in ["prb","tbs","sched_rb"])]].fillna(0.0), y_train), None, [c for c in base_cols if not any(k in c for k in ["prb","tbs","sched_rb"])], df_test_raw),
    "Bo BSR/PHR": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[[c for c in base_cols if not any(k in c for k in ["bsr","phr"])]].fillna(0.0), y_train), None, [c for c in base_cols if not any(k in c for k in ["bsr","phr"])], df_test_raw),
    "Bo RLC": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[[c for c in base_cols if not any(k in c for k in ["txsdu","rxsdu","txpdu_bytes_rlc","rxpdu_bytes_rlc","txpdu_retx","txbuf"])]].fillna(0.0), y_train), None, [c for c in base_cols if not any(k in c for k in ["txsdu","rxsdu","txpdu_bytes_rlc","rxpdu_bytes_rlc","txpdu_retx","txbuf"])], df_test_raw),
    "Bo PDCP": (RandomForestClassifier(n_estimators=150, random_state=RANDOM_STATE, n_jobs=-1).fit(train_clean[[c for c in base_cols if not any(k in c for k in ["pdcp","bytes_per_s","pkt_per_s","pkt_size"])]].fillna(0.0), y_train), None, [c for c in base_cols if not any(k in c for k in ["pdcp","bytes_per_s","pkt_per_s","pkt_size"])], df_test_raw),
}

# RF slice_clf_v1
preds_rf = apply_decision(df_test_raw, model_v1, base_cols)

mcnemar_rows = []
model_preds_dict = {"RF (slice_clf_v1)": preds_rf}

for m_name, (m_obj, scl, cols_m, te_df) in models_dict.items():
    p_dict = apply_decision(te_df, m_obj, cols_m, scaler=scl)
    model_preds_dict[m_name] = p_dict
    
    # Calculate discordant pairs between RF and this model
    b = 0 # RF correct, m wrong
    c = 0 # RF wrong, m correct
    for u, res_rf in preds_rf.items():
        ok_rf = res_rf["correct"]
        ok_m = p_dict[u]["correct"]
        if ok_rf and not ok_m: b += 1
        elif not ok_rf and ok_m: c += 1
    n_disc = b + c
    if n_disc == 0:
        p_val = 1.0
    else:
        # exact two-sided binomial test
        p_val = float(stats.binomtest(b, n_disc, 0.5).pvalue)
    
    acc_m = sum(v["correct"] for v in p_dict.values()) / len(p_dict)
    mcnemar_rows.append({
        "Mô hình": m_name,
        "Đúng": sum(v["correct"] for v in p_dict.values()),
        "Sai": len(p_dict) - sum(v["correct"] for v in p_dict.values()),
        "b (RF đúng, M sai)": b,
        "c (RF sai, M đúng)": c,
        "Cặp bất đồng (b+c)": n_disc,
        "p-value McNemar": p_val
    })

df_mcnemar = pd.DataFrame(mcnemar_rows)
print(df_mcnemar.to_string(index=False))

# Table of 6 RF wrong units
rf_wrong_units = [u for u, v in preds_rf.items() if not v["correct"]]
print(f"\n--- BANG DU DOAN TAI 6 DON VI RF SAI (tong = {len(rf_wrong_units)}) ---")
wrong_table_rows = []
for u in sorted(rf_wrong_units):
    rdir, cid = u
    y_true = preds_rf[u]["y_true"]
    row_data = {"Unit": f"{rdir}_{cid}", "True": y_true}
    for m_name, p_dict in model_preds_dict.items():
        pred = p_dict[u]["y_pred"]
        status = f"{pred} (v)" if pred == y_true else f"{pred} (x)"
        row_data[m_name] = status
    wrong_table_rows.append(row_data)

df_wrong = pd.DataFrame(wrong_table_rows)
print(df_wrong.to_string(index=False))

print("\n================================================================================")
print("A5. CHI TIET TUNG UE TRONG 3 FILE CL10 N=10 VA 4 FILE CL10 N=6")
print("================================================================================")
# Compute train distribution of URLLC and mMTC
urllc_train = train_clean[train_clean["label_manifest"] == 2]
mmtc_train = train_clean[train_clean["label_manifest"] == 3]

urllc_tr_rate = (urllc_train["dl_bytes_per_s"].fillna(0) + urllc_train["ul_bytes_per_s"].fillna(0)) * 8 / 1e3
mmtc_tr_rate = (mmtc_train["dl_bytes_per_s"].fillna(0) + mmtc_train["ul_bytes_per_s"].fillna(0)) * 8 / 1e3

urllc_tr_pkt = np.maximum(urllc_train["dl_mean_pkt_size"].fillna(0), urllc_train["ul_mean_pkt_size"].fillna(0))
mmtc_tr_pkt = np.maximum(mmtc_train["dl_mean_pkt_size"].fillna(0), mmtc_train["ul_mean_pkt_size"].fillna(0))

cl_runs = [
    ("cl10_N10_154744", "results/cl10_runs/154744", 10),
    ("cl10_N10_175038", "results/cl10_runs/175038", 10),
    ("cl10_N10_175903", "results/cl10_runs/175903", 10),
    ("cl10_N6_151446",  "results/cl10_runs/151446", 6),
    ("cl10_N6_171514",  "results/cl10_runs/171514", 6),
    ("cl10_N6_173520",  "results/cl10_runs/173520", 6),
    ("cl10_N6_174113",  "results/cl10_runs/174113", 6),
]

CLS_PATTERN = ["embb", "urllc", "mmtc"] * 4
SST_MAP = {"embb": 1, "urllc": 2, "mmtc": 3}

cl_detail_rows = []

for tag, rpath, n_ue in cl_runs:
    abs_rpath = os.path.join(ROOT, rpath)
    # process with synthetic manifest as in classify_db.py
    iv = bd.parse_gnb_log(os.path.join(abs_rpath, "gnb.log"))
    cu_ue_first = {}
    for item in sorted(iv, key=lambda x: x["t_start"]):
        cid = item["cu_ue_id"]
        if cid not in cu_ue_first:
            cu_ue_first[cid] = item["t_start"]
            
    mani = []
    for n_idx, (cid, t_start) in enumerate(cu_ue_first.items(), start=1):
        mani.append({
            "ns": f"ue{n_idx}", "imsi": "", "sst": 0, "profile": "unknown", "ue_ip": "",
            "ue_start_ts": int(t_start), "capture_start": 0, "capture_stop": 9999999999,
            "traffic_start": 0, "traffic_stop": 9999999999,
            "params": {"rate_kbps": "", "pkt_len": "", "direction": ""}, "seed": 0
        })
    tmp_dir = f"/tmp/supp_{tag}"
    os.makedirs(tmp_dir, exist_ok=True)
    json.dump(mani, open(os.path.join(tmp_dir, "manifest.json"), "w"))
    os.system(f"cp {abs_rpath}/gnb.log {tmp_dir}/gnb.log")
    os.system(f"cp {abs_rpath}/gmrp.db {tmp_dir}/gmrp.db")
    
    rows, stats_run = bd.process_run(tmp_dir)
    os.system(f"rm -rf {tmp_dir}")
    df_run = pd.DataFrame(rows)
    
    kbps = (df_run["dl_bytes_per_s"].fillna(0) + df_run["ul_bytes_per_s"].fillna(0)) * 8 / 1e3
    g = df_run[kbps > GATE_KBPS].copy()
    g["pred"] = model_v1.predict(g[base_cols].fillna(0.0))
    
    print(f"\n--- {tag} ({n_ue} UEs) ---")
    for cid in range(1, n_ue + 1):
        true_cls = CLS_PATTERN[cid - 1]
        y_true = SST_MAP[true_cls]
        gs = g[g["cu_ue_id"] == cid].sort_values("window_start_utc")
        n_pass = len(gs)
        if n_pass >= 3:
            sub = gs.head(10)
            vc = sub["pred"].value_counts().to_dict()
            v1, v2, v3 = vc.get(1, 0), vc.get(2, 0), vc.get(3, 0)
            pred = sub["pred"].mode().iloc[0]
            
            # Median measured rate and pkt size
            meas_rate = (gs["dl_bytes_per_s"].fillna(0) + gs["ul_bytes_per_s"].fillna(0)).median() * 8 / 1e3
            meas_pkt = np.maximum(gs["dl_mean_pkt_size"].fillna(0), gs["ul_mean_pkt_size"].fillna(0)).median()
            
            pct_u_rate = float(stats.percentileofscore(urllc_tr_rate, meas_rate))
            pct_m_rate = float(stats.percentileofscore(mmtc_tr_rate, meas_rate))
            pct_u_pkt = float(stats.percentileofscore(urllc_tr_pkt, meas_pkt))
            pct_m_pkt = float(stats.percentileofscore(mmtc_tr_pkt, meas_pkt))
        else:
            v1, v2, v3 = 0, 0, 0
            pred = -1
            meas_rate, meas_pkt = 0.0, 0.0
            pct_u_rate, pct_m_rate, pct_u_pkt, pct_m_pkt = 0.0, 0.0, 0.0, 0.0
            
        status = "DUNG" if pred == y_true else "SAI"
        print(f"  UE{cid:>2} ({true_cls:>5}, that={y_true}): phieu [1:{v1:>2}, 2:{v2:>2}, 3:{v3:>2}] -> doan={pred} ({status}) | rate={meas_rate:>7.1f}k (pct_u:{pct_u_rate:>4.1f}%, pct_m:{pct_m_rate:>4.1f}%) | pkt={meas_pkt:>5.1f}B (pct_u:{pct_u_pkt:>4.1f}%, pct_m:{pct_m_pkt:>4.1f}%)")
        cl_detail_rows.append({
            "run": tag, "ue": cid, "class": true_cls, "y_true": y_true,
            "v1": v1, "v2": v2, "v3": v3, "pred": pred, "status": status,
            "rate_kbps": round(meas_rate, 1), "pct_urllc_rate": round(pct_u_rate, 1), "pct_mmtc_rate": round(pct_m_rate, 1),
            "pkt_bytes": round(meas_pkt, 1), "pct_urllc_pkt": round(pct_u_pkt, 1), "pct_mmtc_pkt": round(pct_m_pkt, 1)
        })

df_cl_details = pd.DataFrame(cl_detail_rows)
df_cl_details.to_csv(os.path.join(RES_DIR, "cl10_cl6_ue_details.csv"), index=False)

print("\nDone analysis scripts!")
