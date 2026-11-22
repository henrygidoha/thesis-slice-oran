#!/usr/bin/env python3
"""Huan luyen model v2 theo docs/PREREG_v3.md muc 4 (ban sua ERRATUM 2026-11-18).
- Train = 30 run cu (batch_20261029_223406, seed 500-529) + 24 run moi (seed 4000-4023, batch_20261118_08*, bo smoke 9000).
- File moi run: dataset_v2.csv neu co, khong thi dataset.csv (nhu tie_count.py / train_save.py).
- Bo loc dong TRAIN = train_save.py (cach v1 duoc train): phase==traffic & label_agree!=False & b_dt_ok==True.
- 33 cot theo pack["cols"] cua v1, fillna(0.0), float32; RF(n_estimators=150, random_state=0, n_jobs=-1 nhu v1), con lai mac dinh.
- GroupKFold(5) theo run_dir CHI de bao cao. Don vi theo classify_db.py (tren dong label_agree!=False cua run giu lai):
  cong (dl+ul bytes/s)*8/1e3 > 5, sap window_start_utc, n>=3 -> mode(head(10)) (hoa -> nhan nho nhat), n<3 -> SAI.
usage: train_v2.py [--out PATH]   (mac dinh models/slice_clf_v2.joblib; KHONG ghi de v1)
"""
import os, sys, glob, io, hashlib, datetime, warnings, numpy as np, pandas as pd, joblib, sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
warnings.filterwarnings("ignore")

ROOT = os.path.expanduser("~/thesis_final_one"); D = f"{ROOT}/run/data"
V1 = f"{ROOT}/models/slice_clf_v1.joblib"; V1_SHA = "890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0"
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else f"{ROOT}/models/slice_clf_v2.joblib"
GATE = 5.0
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

if sklearn.__version__ != "1.9.0": sys.exit(f"DUNG: sklearn {sklearn.__version__} != 1.9.0")
if os.path.abspath(OUT) == os.path.abspath(V1): sys.exit("DUNG: khong duoc ghi de v1")
if sha(V1) != V1_SHA: sys.exit("DUNG: sha256 v1 da doi")
V1P = joblib.load(V1); cols = list(V1P["cols"]); assert len(cols) == 33

# ---- danh sach run ----
def ok_rows(batch, src):
    out = []
    for l in list(open(f"{D}/{batch}/batch_log.tsv"))[1:]:
        r = l.rstrip("\n").split("\t")
        if len(r) >= 4 and r[2] == "OK": out.append((int(r[1]), r[3], batch, src))
    return out
runs = ok_rows("batch_20261029_223406", "old")
for p in sorted(glob.glob(f"{D}/batch_20261118_08*/batch_log.tsv")):
    b = os.path.basename(os.path.dirname(p))
    if "9000" in [l.split("\t")[1] for l in list(open(p))[1:]]: continue
    runs += ok_rows(b, "new")
old = sorted(s for s, _, _, x in runs if x == "old"); new = sorted(s for s, _, _, x in runs if x == "new")
if old != list(range(500, 530)) or new != list(range(4000, 4024)): sys.exit(f"DUNG: seed train sai old={old} new={new}")
if any(5000 <= s <= 5023 or s == 9000 for s, *_ in runs): sys.exit("DUNG: seed test/smoke trong train")
run_list_sha = hashlib.sha256(("\n".join(d for _, d, _, _ in runs) + "\n").encode()).hexdigest()

frames = []
for s, d, b, x in runs:
    f = f"{d}/dataset_v2.csv"
    if not os.path.exists(f): f = f"{d}/dataset.csv"
    t = pd.read_csv(f)
    miss = {"phase", "b_dt_ok", "label_agree", "label_manifest"} - set(t.columns)
    if miss: sys.exit(f"DUNG: {f} thieu cot {miss}")
    t["seed"] = s; t["src"] = x; t["run_dir"] = d; t["file_used"] = os.path.basename(f); frames.append(t)
A = pd.concat(frames, ignore_index=True)
A["unit"] = A.run_dir.astype(str) + "_" + A.cu_ue_id.astype(str)
la_ok = A.label_agree.astype(str) != "False"
trainmask = (A.phase == "traffic") & la_ok & (A.b_dt_ok.astype(str) == "True")
TR = A[trainmask].reset_index(drop=True); TR["y"] = TR.label_manifest.astype(int)
EV = A[la_ok].reset_index(drop=True)  # dong dung cho danh gia don vi (nhu tie_count.py)

def X(df): return df[cols].fillna(0.0).to_numpy(dtype=np.float32)
def new_rf(): return RandomForestClassifier(n_estimators=150, random_state=0, n_jobs=-1)

print(f"=== train_v2.py  {datetime.datetime.now().astimezone().isoformat(timespec='seconds')} ===")
print(f"sklearn {sklearn.__version__} | v1 sha256 {V1_SHA} (kiem OK) | out {OUT}")
print(f"run: {len(runs)} (30 cu seed 500-529, 24 moi seed 4000-4023) | sha256 danh sach run_dir = {run_list_sha}")
print("file dung:", A.groupby(["src", "file_used"]).run_dir.nunique().to_dict())
print("\n--- So hang ---")
print(f"tat ca dong: tong {len(A)} | cu {int((A.src=='old').sum())} | moi {int((A.src=='new').sum())}")
print(f"bo loc TRAIN (train_save.py): tong {len(TR)} | cu {int((TR.src=='old').sum())} | moi {int((TR.src=='new').sum())}")
print(f"[doi chieu, KHONG train] bo loc tie_count.py: tong {int(la_ok.sum())} | cu {int((la_ok&(A.src=='old')).sum())} | moi {int((la_ok&(A.src=='new')).sum())}")

# ---- kiem tai tao v1 ----
O = TR[TR.src == "old"]
rf_chk = new_rf().fit(X(O), O.y)
same = len(rf_chk.estimators_) == len(V1P["model"].estimators_) and all(
    np.array_equal(a.tree_.feature, b.tree_.feature) and np.array_equal(a.tree_.threshold, b.tree_.threshold)
    and np.array_equal(a.tree_.children_left, b.tree_.children_left) and np.allclose(a.tree_.value, b.tree_.value)
    for a, b in zip(rf_chk.estimators_, V1P["model"].estimators_))
print(f"\n--- Kiem tai tao v1 (30 run cu, bo loc train, float32) --- 150 cay trung v1: {same}")
if not same: sys.exit("DUNG: khong tai tao duoc v1")

# ---- mo ta tap train ----
print("\n--- Tap train v2: cua so (sau bo loc train) theo lop x nguon ---")
print(pd.crosstab(TR.y, TR.src, margins=True).to_string())
U = A.groupby("unit").agg(src=("src", "first"), y=("label_manifest", "first"), pl=("meta_pkt_len", "first"),
                         dr=("meta_direction", "first"), rate=("meta_rate_kbps", "first")).reset_index()
print("\n--- Don vi (run x UE) theo lop x nguon ---")
print(pd.crosstab(U.y, U.src, margins=True).to_string())
uw = TR.groupby("unit").size()
Uu = U[U.y == 2].copy(); Uu["n_win"] = Uu.unit.map(uw).fillna(0).astype(int)
print("\n--- URLLC run moi (300 kbps) theo cell payload x huong: so don vi / so cua so train ---")
nu = Uu[Uu.src == "new"]
print(nu.groupby(["pl", "dr"]).agg(don_vi=("unit", "size"), cua_so=("n_win", "sum"), rate=("rate", lambda s: sorted(set(s)))).to_string())
ou = Uu[Uu.src == "old"].copy()
ou["bin"] = pd.cut(ou.pl.astype(float), [0, 150, 350, 1e9], labels=["Small<=150", "Medium151-350", "Large>350"])
print("\n--- URLLC run cu (PLANSET=v2, ngau nhien) theo bin payload x huong: so don vi / so cua so train ---")
print(ou.groupby(["bin", "dr"], observed=True).agg(don_vi=("unit", "size"), cua_so=("n_win", "sum")).to_string())
print("URLLC run cu payload <=150 B:", sorted(zip(ou[ou.pl <= 150].rate, ou[ou.pl <= 150].pl, ou[ou.pl <= 150].dr)))

# ---- GroupKFold(5) chi bao cao ----
def unit_eval(model, ev_rows, units):
    g = ev_rows[((ev_rows.dl_bytes_per_s.fillna(0) + ev_rows.ul_bytes_per_s.fillna(0)) * 8 / 1e3) > GATE].copy()
    if len(g): g["pred"] = model.predict(X(g))
    ok = 0
    for u in units:
        s = g[g.unit == u].sort_values("window_start_utc")
        y = int(A.loc[A.unit == u, "label_manifest"].iloc[0])
        if len(s) >= 3 and int(s.pred.head(10).mode().iloc[0]) == y: ok += 1
    return ok
print("\n--- GroupKFold(5) theo run_dir (CHI bao cao do on dinh, khong dung de chon) ---")
print("fold\trun(cu/moi)\tcua_so_test\tacc_cua_so\tdon_vi_dung/tong")
gk = GroupKFold(n_splits=5); tw = tu = nw = nu_ = 0
for k, (tri, tei) in enumerate(gk.split(TR, TR.y, groups=TR.run_dir)):
    m = new_rf().fit(X(TR.iloc[tri]), TR.y.iloc[tri])
    te = TR.iloc[tei]; test_runs = set(te.run_dir)
    aw = float((m.predict(X(te)) == te.y.values).mean())
    units = sorted(A[A.run_dir.isin(test_runs)].unit.unique())
    ok = unit_eval(m, EV[EV.run_dir.isin(test_runs)], units)
    no = sum(1 for r in test_runs if r in set(O.run_dir)); 
    print(f"{k}\t{len(test_runs)}({no}/{len(test_runs)-no})\t{len(te)}\t{aw:.4f}\t{ok}/{len(units)}")
    tw += int((m.predict(X(te)) == te.y.values).sum()); nw += len(te); tu += ok; nu_ += len(units)
print(f"tong\t{TR.run_dir.nunique()}\t{nw}\t{tw/nw:.4f}\t{tu}/{nu_}")

# ---- model cuoi ----
rf = new_rf().fit(X(TR), TR.y)
assert list(rf.classes_) == [1, 2, 3]
buf = io.BytesIO(); joblib.dump(rf, buf); model_sha = hashlib.sha256(buf.getvalue()).hexdigest()
pack = {"model": rf, "cols": cols, "fill": 0.0,
        "train": "batch_20261029_223406 (30 run, seed 500-529) + batch_20261118_081754/082718 (24 run, seed 4000-4023)",
        "sklearn": sklearn.__version__,
        "meta": {"train_seeds": sorted(s for s, *_ in runs), "run_dirs": [d for _, d, _, _ in runs],
                 "run_list_sha256": run_list_sha, "row_filter": "phase==traffic & label_agree!=False & b_dt_ok==True",
                 "n_rows": int(len(TR)), "sklearn": sklearn.__version__, "model_pickle_sha256": model_sha,
                 "created": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
                 "prereg": "docs/PREREG_v3.md muc 4"}}
assert set(V1P.keys()) <= set(pack.keys())
joblib.dump(pack, OUT)
if sha(V1) != V1_SHA: sys.exit("DUNG: sha256 v1 doi sau khi train")
print(f"\n--- Model v2 ---\nluu {OUT}\nsha256 file = {sha(OUT)}\nsha256 pickle model (khong gom meta/thoi diem) = {model_sha}")
print(f"pack keys = {list(pack.keys())} | v1 sha256 sau = {sha(V1)}")
