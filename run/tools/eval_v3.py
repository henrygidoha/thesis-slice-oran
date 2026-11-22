#!/usr/bin/env python3
"""Script danh gia thong nhat eval_v3.py theo PREREG_v3 muc 4-5.
- Nhan batch_log.tsv hoac danh sach run_dir.
- Danh gia ca model v1 va model v2 bang CUNG MOT ham danh gia don vi.
- Quy tac don vi: classify_db.py (cong (dl+ul)*8/1e3 > 5 kbps, n>=3 cua so,
  mode(head(10)) cua cac cua so sap theo window_start_utc; hoa lay nhan so nho nhat;
  don vi bo qua/thieu cua so tinh la SAI; mau so = 3 x so run).
- Dau ra day du: don vi dung/tong, dung theo run; recall theo lop; recall theo bin payload
  (Small<=150, Medium 151-350, Large>350); recall URLLC theo cell (payload x huong);
  bootstrap theo run 2000 lan RandomState(0); bang 2x2 dung/sai v1 x v2;
  bootstrap ghep cap theo run; ma tran nham lan tung model. KHONG tinh p-value.
- In sha256 2 model, sha256 script, danh sach run va seed.
"""

import os, sys, glob, json, hashlib, argparse, warnings
import numpy as np
import pandas as pd
import joblib

warnings.filterwarnings("ignore")

ROOT = os.path.expanduser("~/thesis_final_one")
DEFAULT_M1 = f"{ROOT}/models/slice_clf_v1.joblib"
DEFAULT_M2 = f"{ROOT}/models/slice_clf_v2.joblib"
GATE_KBPS = 5.0
CLASS_NAMES = {1: "eMBB (1)", 2: "URLLC (2)", 3: "mMTC (3)"}

def sha256_file(path):
    if not os.path.exists(path):
        return "KHONG_TON_TAI"
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()

def payload_bin(pl):
    if pl is None or pd.isna(pl):
        return "Unknown"
    pl = float(pl)
    if pl <= 150:
        return "Small<=150"
    elif pl <= 350:
        return "Medium151-350"
    else:
        return "Large>350"

def get_ue_meta(r_dir, cid, df_ue):
    pl, dr, rate = None, None, None
    if "meta_pkt_len" in df_ue.columns and pd.notna(df_ue["meta_pkt_len"].iloc[0]):
        try: pl = int(df_ue["meta_pkt_len"].iloc[0])
        except Exception: pass
    if "meta_direction" in df_ue.columns and pd.notna(df_ue["meta_direction"].iloc[0]):
        dr = str(df_ue["meta_direction"].iloc[0])
    if "meta_rate_kbps" in df_ue.columns and pd.notna(df_ue["meta_rate_kbps"].iloc[0]):
        try: rate = int(df_ue["meta_rate_kbps"].iloc[0])
        except Exception: pass

    if pl is None or dr is None or rate is None:
        mf = os.path.join(r_dir, "manifest.json")
        if os.path.exists(mf):
            try:
                with open(mf) as f:
                    m_data = json.load(f)
                if isinstance(m_data, list):
                    for item in m_data:
                        if item.get("cu_ue_id") == cid or item.get("ns") == f"ue{cid}":
                            p = item.get("params", {})
                            if pl is None: pl = p.get("pkt_len")
                            if dr is None: dr = p.get("direction")
                            if rate is None: rate = p.get("rate_kbps")
                            break
            except Exception: pass

    if pl is None or dr is None or rate is None:
        pf = os.path.join(r_dir, "plan.tsv")
        if os.path.exists(pf):
            try:
                with open(pf) as f:
                    for line in f:
                        parts = line.strip().split()
                        if len(parts) >= 7 and parts[0] == str(cid):
                            if rate is None: rate = int(parts[4])
                            if pl is None: pl = int(parts[5])
                            if dr is None: dr = parts[6]
                            break
            except Exception: pass

    return pl, dr, rate

def eval_unit(model, cols, df_run, cid):
    """Danh gia 1 don vi (cu_ue_id) trong 1 run theo classify_db.py."""
    if df_run is None or len(df_run) == 0:
        return None, 0, False
    
    # Loc label_agree != False neu co
    if "label_agree" in df_run.columns:
        df_valid = df_run[df_run.label_agree.astype(str) != "False"]
    else:
        df_valid = df_run

    # Cong thong luong
    kbps = (df_valid["dl_bytes_per_s"].fillna(0) + df_valid["ul_bytes_per_s"].fillna(0)) * 8 / 1e3
    g = df_valid[kbps > GATE_KBPS]
    
    # Loc cu_ue_id va sap xep theo window_start_utc
    gs = g[g["cu_ue_id"] == cid]
    if len(gs) == 0:
        return None, 0, False
    
    gs = gs.sort_values("window_start_utc")
    n_win = len(gs)
    if n_win < 3:
        return "chua_du", n_win, False

    # Du doan toi da 10 cua so dau
    top10 = gs.head(10)
    X = top10[cols].fillna(0.0).to_numpy(dtype=np.float32)
    preds = model.predict(X)
    
    # Mode (hoa -> nhan so nho nhat nhu pandas mode().iloc[0])
    mode_val = pd.Series(preds).mode().iloc[0]
    return int(mode_val), n_win, True

def run_evaluation(runs_info, m1_pack, m2_pack):
    """
    runs_info: list of dict(seed, run_dir, batch)
    """
    m1, cols1 = m1_pack["model"], m1_pack["cols"]
    m2, cols2 = m2_pack["model"], m2_pack["cols"]
    
    records = []
    
    for r_idx, r_info in enumerate(runs_info):
        seed = r_info["seed"]
        r_dir = r_info["run_dir"]
        batch = r_info["batch"]
        
        # Load dataset
        f_csv = os.path.join(r_dir, "dataset_v2.csv")
        if not os.path.exists(f_csv):
            f_csv = os.path.join(r_dir, "dataset.csv")
        
        df_run = None
        truth_map = {}
        if os.path.exists(f_csv):
            df_run = pd.read_csv(f_csv)
            if "label_manifest" in df_run.columns:
                truth_map = df_run.groupby("cu_ue_id").label_manifest.first().to_dict()

        # Gia dinh moi run co dung 3 UE (cu_ue_id: 1, 2, 3 hoac tu truth_map)
        target_cids = sorted(truth_map.keys()) if truth_map else [1, 2, 3]
        if len(target_cids) < 3:
            # dam bao du 3 UE cho mau so
            for c in [1, 2, 3]:
                if c not in target_cids: target_cids.append(c)
            target_cids = sorted(target_cids[:3])

        for cid in target_cids:
            y_true = int(truth_map.get(cid, 0))
            df_ue = df_run[df_run.cu_ue_id == cid] if df_run is not None else pd.DataFrame()
            pl, dr, rate = get_ue_meta(r_dir, cid, df_ue)
            
            p1, n1, valid1 = eval_unit(m1, cols1, df_run, cid)
            p2, n2, valid2 = eval_unit(m2, cols2, df_run, cid)
            
            ok1 = (p1 == y_true) if (valid1 and y_true > 0) else False
            ok2 = (p2 == y_true) if (valid2 and y_true > 0) else False
            
            records.append({
                "run_idx": r_idx,
                "seed": seed,
                "batch": batch,
                "run_dir": r_dir,
                "run_base": os.path.basename(r_dir),
                "cu_ue_id": cid,
                "unit": f"{os.path.basename(r_dir)}_{cid}",
                "y_true": y_true,
                "pred_v1": p1,
                "n_win_v1": n1,
                "ok_v1": ok1,
                "pred_v2": p2,
                "n_win_v2": n2,
                "ok_v2": ok2,
                "payload": pl,
                "direction": dr,
                "rate_kbps": rate,
                "bin": payload_bin(pl)
            })

    return pd.DataFrame(records)

def bootstrap_ci(df, n_boot=2000, seed=0):
    rng = np.random.RandomState(seed)
    run_indices = df["run_idx"].unique()
    n_runs = len(run_indices)
    
    # Map run_idx to records
    run_groups = {idx: g for idx, g in df.groupby("run_idx")}
    
    acc1_list = []
    acc2_list = []
    diff_list = []
    
    for _ in range(n_boot):
        sampled_runs = rng.choice(run_indices, size=n_runs, replace=True)
        sub_dfs = [run_groups[r] for r in sampled_runs]
        boot_df = pd.concat(sub_dfs, ignore_index=True)
        
        n_units = len(boot_df)
        k1 = boot_df["ok_v1"].sum()
        k2 = boot_df["ok_v2"].sum()
        
        a1 = k1 / n_units if n_units > 0 else 0.0
        a2 = k2 / n_units if n_units > 0 else 0.0
        
        acc1_list.append(a1)
        acc2_list.append(a2)
        diff_list.append(a2 - a1)
        
    ci1 = (np.percentile(acc1_list, 2.5), np.percentile(acc1_list, 97.5))
    ci2 = (np.percentile(acc2_list, 2.5), np.percentile(acc2_list, 97.5))
    ci_diff = (np.percentile(diff_list, 2.5), np.percentile(diff_list, 97.5))
    
    return ci1, ci2, ci_diff

def print_report(df, m1_sha, m2_sha, script_sha, label="DANH GIA"):
    n_units = len(df)
    n_runs = df["run_idx"].nunique()
    
    k1 = int(df["ok_v1"].sum())
    k2 = int(df["ok_v2"].sum())
    
    ci1, ci2, ci_diff = bootstrap_ci(df, n_boot=2000, seed=0)
    
    print(f"================================================================================")
    print(f"EVALUATION REPORT: {label}")
    print(f"================================================================================")
    print(f"Script sha256 : {script_sha}")
    print(f"Model v1 sha  : {m1_sha}")
    print(f"Model v2 sha  : {m2_sha}")
    print(f"So run danh gia: {n_runs} | So don vi (3 x run): {n_units}")
    print(f"Danh sach seed : {sorted(df['seed'].unique())}")
    print(f"--------------------------------------------------------------------------------")
    print(f"1. KET QUA TONG THE (Accuracy don vi & Bootstrap theo run 2000 lan, RS(0)):")
    print(f"   Model v1: {k1}/{n_units} = {k1/n_units*100:.2f}% | 95% CI: [{ci1[0]*100:.2f}%, {ci1[1]*100:.2f}%]")
    print(f"   Model v2: {k2}/{n_units} = {k2/n_units*100:.2f}% | 95% CI: [{ci2[0]*100:.2f}%, {ci2[1]*100:.2f}%]")
    print(f"   Chenh lech (v2 - v1): {k2 - k1:+d} don vi ({ (k2 - k1)/n_units*100:+.2f}% )")
    print(f"   95% CI chenh lech ghep cap: [{ci_diff[0]*100:+.2f}%, {ci_diff[1]*100:+.2f}%]")
    print(f"--------------------------------------------------------------------------------")
    print(f"2. BANG PHAN BO DUNG THEO RUN (so run dat x/3 don vi dung):")
    runs1 = df.groupby("run_idx")["ok_v1"].sum()
    runs2 = df.groupby("run_idx")["ok_v2"].sum()
    print("   Dung/run | v1 (so run) | v2 (so run)")
    for sc in [3, 2, 1, 0]:
        c1 = (runs1 == sc).sum()
        c2 = (runs2 == sc).sum()
        print(f"      {sc}/3   |     {c1:2d}      |     {c2:2d}")
    print(f"--------------------------------------------------------------------------------")
    print(f"3. RECALL THEO LOP:")
    print(f"   Lop          | Mau |  v1 Dung  (Recall) |  v2 Dung  (Recall)")
    for y in [1, 2, 3]:
        sub = df[df.y_true == y]
        ny = len(sub)
        sub_k1 = int(sub["ok_v1"].sum())
        sub_k2 = int(sub["ok_v2"].sum())
        r1 = (sub_k1 / ny * 100) if ny > 0 else 0.0
        r2 = (sub_k2 / ny * 100) if ny > 0 else 0.0
        print(f"   {CLASS_NAMES.get(y, str(y)):<12} | {ny:3d} |   {sub_k1:2d}/{ny:2d}  ({r1:5.1f}%) |   {sub_k2:2d}/{ny:2d}  ({r2:5.1f}%)")
    print(f"--------------------------------------------------------------------------------")
    print(f"4. RECALL THEO BIN PAYLOAD (Small<=150, Medium 151-350, Large>350):")
    print(f"   Bin payload   | Mau |  v1 Dung  (Recall) |  v2 Dung  (Recall)")
    for b_name in ["Small<=150", "Medium151-350", "Large>350"]:
        sub = df[df.bin == b_name]
        nb = len(sub)
        if nb > 0:
            sub_k1 = int(sub["ok_v1"].sum())
            sub_k2 = int(sub["ok_v2"].sum())
            r1 = (sub_k1 / nb * 100)
            r2 = (sub_k2 / nb * 100)
            print(f"   {b_name:<13} | {nb:3d} |   {sub_k1:2d}/{nb:2d}  ({r1:5.1f}%) |   {sub_k2:2d}/{nb:2d}  ({r2:5.1f}%)")
    print(f"--------------------------------------------------------------------------------")
    print(f"5. RECALL URLLC (Lop 2) THEO CELL (Payload x Huong):")
    u_df = df[df.y_true == 2]
    if len(u_df) > 0:
        cells = u_df.groupby(["payload", "direction"]).size().reset_index().rename(columns={0: "count"})
        print(f"   Payload | Huong | Mau | v1 Dung (Recall) | v2 Dung (Recall)")
        for _, crow in cells.iterrows():
            pl_v, dr_v, cnt_v = crow["payload"], crow["direction"], crow["count"]
            sub_cell = u_df[(u_df.payload == pl_v) & (u_df.direction == dr_v)]
            ck1 = int(sub_cell["ok_v1"].sum())
            ck2 = int(sub_cell["ok_v2"].sum())
            cr1 = ck1 / cnt_v * 100
            cr2 = ck2 / cnt_v * 100
            print(f"     {pl_v:4}B | {dr_v:<5} | {cnt_v:3d} |   {ck1:2d}/{cnt_v:2d} ({cr1:5.1f}%) |   {ck2:2d}/{cnt_v:2d} ({cr2:5.1f}%)")
    else:
        print("   (Khong co don vi URLLC)")
    print(f"--------------------------------------------------------------------------------")
    print(f"6. BANG 2x2 SO SANH GHEP CAP (v1 vs v2):")
    # v1 rows: Dung / Sai; v2 cols: Dung / Sai
    both_ok = int(((df.ok_v1 == True) & (df.ok_v2 == True)).sum())
    v1_only = int(((df.ok_v1 == True) & (df.ok_v2 == False)).sum())
    v2_only = int(((df.ok_v1 == False) & (df.ok_v2 == True)).sum())
    both_bad = int(((df.ok_v1 == False) & (df.ok_v2 == False)).sum())
    print("                | v2 Dung | v2 Sai | Tong")
    print(f"      v1 Dung   |   {both_ok:3d}   |   {v1_only:3d}  |  {both_ok+v1_only:3d}")
    print(f"      v1 Sai    |   {v2_only:3d}   |   {both_bad:3d}  |  {v2_only+both_bad:3d}")
    print(f"      Tong      |   {both_ok+v2_only:3d}   |   {v1_only+both_bad:3d}  |  {n_units:3d}")
    print(f"--------------------------------------------------------------------------------")
    print(f"7. MA TRAN NHAM LAN:")
    print("   Model v1 (Hang = That, Cot = Doan):")
    cm1 = pd.crosstab(df.y_true, df.pred_v1.fillna("chua_du").astype(str), rownames=["True"], colnames=["Pred"])
    print(cm1.to_string())
    print("\n   Model v2 (Hang = That, Cot = Doan):")
    cm2 = pd.crosstab(df.y_true, df.pred_v2.fillna("chua_du").astype(str), rownames=["True"], colnames=["Pred"])
    print(cm2.to_string())
    print(f"--------------------------------------------------------------------------------")
    if ((~df.ok_v1) | (~df.ok_v2)).sum() > 0:
        print(f"8. CHI TIET DON VI CO LOI (it nhat 1 model sai):")
        err_df = df[(~df.ok_v1) | (~df.ok_v2)][["seed", "run_base", "cu_ue_id", "y_true", "pred_v1", "ok_v1", "pred_v2", "ok_v2", "payload", "direction"]]
        print(err_df.to_string(index=False))
    else:
        print(f"8. KHONG CO DON VI SAI.")
    print(f"================================================================================\n")

def parse_runs(inputs):
    runs_info = []
    for inp in inputs:
        if os.path.isfile(inp) and inp.endswith(".tsv"):
            batch_name = os.path.basename(os.path.dirname(inp))
            with open(inp) as f:
                header = f.readline().strip().split("\t")
                for line in f:
                    parts = line.strip().split("\t")
                    if len(parts) >= 4 and parts[2] == "OK":
                        try:
                            s = int(parts[1])
                            r_dir = parts[3]
                            runs_info.append({"seed": s, "run_dir": r_dir, "batch": batch_name})
                        except Exception: pass
        elif os.path.isdir(inp):
            r_dir = os.path.abspath(inp)
            batch_name = os.path.basename(os.path.dirname(os.path.dirname(r_dir)))
            # tim seed
            s = 0
            mf = os.path.join(r_dir, "manifest.json")
            if os.path.exists(mf):
                try:
                    with open(mf) as f:
                        m_d = json.load(f)
                    if isinstance(m_d, list) and len(m_d) > 0:
                        s = int(m_d[0].get("seed", 0))
                except Exception: pass
            runs_info.append({"seed": s, "run_dir": r_dir, "batch": batch_name})
        else:
            print(f"Bo qua dau vao khong hop le: {inp}")
    return runs_info

def main():
    parser = argparse.ArgumentParser(description="Danh gia mo hinh RF tren du lieu RAN/E2.")
    parser.add_argument("inputs", nargs="+", help="Tep batch_log.tsv hoac danh sach thu muc run_dir")
    parser.add_argument("--model1", default=DEFAULT_M1, help="Duong dan model v1")
    parser.add_argument("--model2", default=DEFAULT_M2, help="Duong dan model v2")
    parser.add_argument("--out", default=None, help="Duong dan file csv ghi chi tiet ket qua")
    parser.add_argument("--tag", default="EVAL", help="Nhan mo ta dot danh gia")
    args = parser.parse_args()

    script_sha = sha256_file(__file__)
    m1_sha = sha256_file(args.model1)
    m2_sha = sha256_file(args.model2)

    if not os.path.exists(args.model1):
        sys.exit(f"LOI: Model 1 khong ton tai: {args.model1}")
    if not os.path.exists(args.model2):
        sys.exit(f"LOI: Model 2 khong ton tai: {args.model2}")

    m1_pack = joblib.load(args.model1)
    m2_pack = joblib.load(args.model2)

    runs_info = parse_runs(args.inputs)
    if not runs_info:
        sys.exit("LOI: Khong tim thay run hop le nao tu dau vao.")

    df_res = run_evaluation(runs_info, m1_pack, m2_pack)
    print_report(df_res, m1_sha, m2_sha, script_sha, label=args.tag)

    if args.out:
        df_res.to_csv(args.out, index=False)
        print(f"Da ghi ket qua chi tiet ra: {args.out}")

if __name__ == "__main__":
    main()
