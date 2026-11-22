#!/usr/bin/env python3
"""Thi nghiem E: do dai cua so vs thoi gian quyet dinh. KHONG dong vao du lieu/mo hinh dong bang.
Dung lai dataset voi --window-s W (file moi dataset_w<W>.csv trong tung run_dir), huan luyen lai RF dung cong thuc
train_save.py (150 cay, random_state=0, fillna 0), danh gia theo don vi voi cong (gate) 5 kbit/s va bo phieu k cua so dau.
Kiem tra tu dong: voi cua so 1,0 s (dataset_v2.csv goc) phai ra 45/50/48/48 (k=1,2,3,10) nhu replay_k.out.
Chay: python3 window_sweep.py            (dung lai: tu bo qua file da co; WLIST="0.25 0.5 1.0" de doi)"""
import os, sys, subprocess, warnings, json
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
from scipy.stats import beta
from sklearn.ensemble import RandomForestClassifier
warnings.filterwarnings("ignore")
ROOT = os.path.expanduser(os.environ.get("THESIS_ROOT", "~/thesis_final_one")); D = f"{ROOT}/run/data"
HARD = f"{D}/batch_20261029_223406/batch_log.tsv"; PERM = f"{D}/batch_20261031_135310/batch_log.tsv"
BD = f"{ROOT}/run/tools/build_dataset.py"; OUT = f"{ROOT}/results/window_sweep"; os.makedirs(OUT, exist_ok=True)
WLIST = [float(x) for x in os.environ.get("WLIST", "0.25 0.5 1.0").split()]
KMAX = 12; GATE_KBPS = 5.0; DT_FILTER = os.environ.get("DT_FILTER", "1") == "1"
NEED = ["run_dir", "cu_ue_id", "phase", "label_manifest", "label_agree", "b_dt_ok", "dl_bytes_per_s", "ul_bytes_per_s"]

def run_dirs(tsv):
    return [l.rstrip("\n").split("\t")[3] for l in list(open(tsv))[1:]
            if len(l.split("\t")) >= 4 and l.split("\t")[2] == "OK"]
def build(args):
    rd, w = args; out = f"{rd}/dataset_w{w}.csv"
    if os.path.exists(out) and os.path.getsize(out) > 0: return rd, w, "skip"
    r = subprocess.run(["python3", BD, "--run-dir", rd, "--out", out, "--report", f"{rd}/report_w{w}.txt", "--window-s", str(w)],
                       capture_output=True, text=True)
    return rd, w, "ok" if r.returncode == 0 and os.path.exists(out) else "FAIL: " + r.stderr[-200:]
def load(rds, design, w):
    out = []
    for rd in rds:
        f = f"{rd}/dataset_v2.csv" if w == "orig" else f"{rd}/dataset_w{w}.csv"
        if w == "orig" and not os.path.exists(f): f = f"{rd}/dataset.csv"
        d = pd.read_csv(f); d["design"] = design; out.append(d)
    return pd.concat(out, ignore_index=True)
def cp(k, n):
    return (beta.ppf(.025, k, n-k+1) if k > 0 else 0.0, beta.ppf(.975, k+1, n-k) if k < n else 1.0)

def evaluate(w, H_rds, P_rds):
    raw = pd.concat([load(H_rds, "hard", w), load(P_rds, "perm", w)], ignore_index=True)
    miss = [c for c in NEED if c not in raw.columns]
    if miss: sys.exit(f"THIEU COT {miss} trong dataset (w={w}); kiem tra build_dataset.py hien tai")
    n0 = len(raw)
    df = raw[((raw.phase == "traffic") | (raw.design == "perm")) & (raw.label_agree.astype(str) != "False")]
    n1 = len(df)
    if DT_FILTER: df = df[(df.design == "perm") | (df.b_dt_ok.astype(str) == "True")]
    df = df.reset_index(drop=True)
    info = dict(w=w, rows=n0, traffic_agree=n1, after_dt=len(df))
    df["y"] = df.label_manifest.astype(int); df["unit"] = df.run_dir.astype(str) + "_" + df.cu_ue_id.astype(str)
    ex = {"run_dir","window_start_utc","cu_ue_id","rnti_dec","amf_ue_ngap_id","profile","phase","dl_ul_ratio","design","y","unit"}
    base = [c for c in df.columns if c not in ex and not c.startswith(("label_","meta_","n_samples","b_")) and pd.api.types.is_numeric_dtype(df[c])]
    H = df[df.design == "hard"].reset_index(drop=True); P = df[df.design == "perm"].sort_values(["unit", "window_start_utc"]).reset_index(drop=True)
    rf = RandomForestClassifier(n_estimators=150, random_state=0, n_jobs=-1).fit(H[base].fillna(0.0), H.y)
    proba = rf.predict_proba(P[base].fillna(0.0)); cls = rf.classes_
    P = P.assign(pred=cls[proba.argmax(1)]); info.update(train_windows=len(H), test_windows=len(P), n_feat=len(base),
                                                   test_units=P.unit.nunique(), train_units=H.unit.nunique())
    info["window_acc"] = float(np.mean(P.pred.values == P.y.values))
    kbps = (P.dl_bytes_per_s.fillna(0) + P.ul_bytes_per_s.fillna(0)) * 8 / 1000.0
    P = P.assign(keep=kbps > GATE_KBPS); rows = []
    units = P.unit.unique(); n = len(units)
    for k in range(1, KMAX + 1):
        ok = 0
        for u in units:
            g = P[(P.unit == u) & P.keep]
            if len(g) < k: continue                      # khong du cua so -> khong co nhan -> tinh la sai
            idx = g.index[:k]
            votes = np.zeros(len(cls)); 
            for i in idx: votes[list(cls).index(P.pred[i])] += 1
            votes += 1e-6 * proba[idx].sum(0)            # hoa phieu: lay tong xac suat
            ok += int(cls[votes.argmax()] == g.y.iloc[0])
        lo, hi = cp(ok, n)
        rows.append(dict(w=w, k=k, T=(1.0 if w == "orig" else float(w)) * k, correct=ok, n=n, acc=ok/n, lo=lo, hi=hi))
    return pd.DataFrame(rows), info

if __name__ == "__main__":
    H_rds, P_rds = run_dirs(HARD), run_dirs(PERM)
    print(f"train {len(H_rds)} run, test {len(P_rds)} run; cua so: {WLIST}; loc b_dt_ok={DT_FILTER}")
    jobs = [(rd, w) for w in WLIST for rd in H_rds + P_rds]
    with ProcessPoolExecutor(4) as ex:
        for rd, w, st in ex.map(build, jobs):
            if st != "skip": print(f"  build w={w} {os.path.basename(rd)} {st}")
            if st.startswith("FAIL"): sys.exit("build_dataset.py loi, dung. Xem thong bao tren.")
    res, infos = [], []
    for w in ["orig"] + WLIST:
        r, i = evaluate(w, H_rds, P_rds); res.append(r); infos.append(i)
        print(f"w={w}: {i}")
    R = pd.concat(res, ignore_index=True); R.to_csv(f"{OUT}/window_sweep.csv", index=False)
    json.dump(infos, open(f"{OUT}/window_sweep_info.json", "w"), indent=1)
    o = R[R.w == "orig"].set_index("k").correct
    exp = {1: 45, 3: 48, 10: 48}; bad = {k: (int(o[k]), v) for k, v in exp.items() if int(o[k]) != v}
    print("\nKIEM TRA (cua so 1,0 s goc, k=1,2,3,10 ky vong 45/50/48/48):", "DAT" if not bad else f"LECH {bad} -> KHONG tin so cua cac cua so khac, gui toi dau ra nay")
    print(R.pivot(index="k", columns="w", values="correct").to_string())
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    for w, mk in zip(WLIST, "osd"):
        s = R[R.w == w]; lab = "w = 1.0 s (frozen data)" if w == "orig" else f"w = {w} s"
        ax.plot(s["T"], s.acc, marker=mk, ms=4, label=lab, ls="--" if w == "orig" else "-")
    ax.axvline(1.0, color="gray", ls=":"); ax.text(1.02, 0.52, "near-RT upper bound (1 s)", fontsize=7, rotation=90, va="bottom")
    ax.set_xlabel("Observation time T = k $\\times$ w (s)"); ax.set_ylabel("Unit accuracy (54 permuted-run units)")
    ax.set_ylim(0.5, 1.0); ax.grid(alpha=.3); ax.legend(fontsize=8, loc="lower right"); plt.tight_layout()
    plt.savefig(f"{OUT}/window_sweep.png", dpi=200); plt.savefig(f"{OUT}/window_sweep.pdf")
    print(f"\nDa luu: {OUT}/window_sweep.csv, .png, .pdf, window_sweep_info.json")
