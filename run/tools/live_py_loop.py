#!/usr/bin/env python3
"""Run real-time xApp prediction loop against a live run using python xApp SQLite DB.

Usage: live_py_loop.py SEED
Writes:
  - /tmp/livepy_<SEED>/ (scratch)
  - ~/thesis_final_one/results/live_py_<SEED>_xapp.out
  - ~/thesis_final_one/results/live_py_<SEED>.csv
"""
import csv, glob, json, os, shutil, sqlite3, subprocess, sys, time
import pandas as pd, joblib

ROOT = os.path.expanduser("~/thesis_final_one")
TOOLS = os.path.join(ROOT, "run/tools")
sys.path.insert(0, TOOLS)
import build_dataset as bd  # noqa: E402

GATE_KBPS = 5.0
MODEL_PATH = os.path.join(ROOT, "models/slice_clf_v1.joblib")
GNB_LATEST = os.path.join(ROOT, "run/logs/gnb_latest.log")
RESULTS_DIR = os.path.join(ROOT, "results")
RUNS_GLOB = os.path.join(ROOT, "run/data/runs/*_multi3ue")
WAIT_RUN_S = 300
PERIOD_S = 2.0
STALL_S = 20.0
MAX_S = 400.0

if len(sys.argv) < 2:
    print("Usage: live_py_loop.py SEED")
    sys.exit(1)

SEED = sys.argv[1]
T0 = time.time()

# Ensure results directory exists and initialize CSV
os.makedirs(RESULTS_DIR, exist_ok=True)
csv_path = os.path.join(RESULTS_DIR, f"live_py_{SEED}.csv")
xapp_out_path = os.path.join(RESULTS_DIR, f"live_py_{SEED}_xapp.out")

fields = ["wall", "tmax", "build_s", "khop_RNTI", "du_phong_tg", "du_phong_cuoi",
          "cu_ue_id", "n", "du_doan", "rc"]
fcsv = open(csv_path, "w", newline="")
wr = csv.DictWriter(fcsv, fieldnames=fields)
wr.writeheader()
fcsv.flush()

# 1. Wait up to 300 s for new run directory
def find_run():
    for d in sorted(glob.glob(RUNS_GLOB), reverse=True):
        g = os.path.join(d, "gmrp.db")
        p = os.path.join(d, "plan.tsv")
        if os.path.isfile(g) and os.path.isfile(p):
            if os.path.getmtime(g) >= T0 - 1.0:
                return d
    return None

run_dir = None
while time.time() - T0 < WAIT_RUN_S:
    run_dir = find_run()
    if run_dir:
        break
    time.sleep(1.0)

if not run_dir:
    print("khong thay run moi")
    fcsv.close()
    sys.exit(1)

print(f"RUN: {run_dir}")
sys.stdout.flush()

# 2. Launch Python xApp
xapp_cwd = os.path.join(ROOT, "flexric/build_py/examples/xApp/python3")
xapp_env = os.environ.copy()
xapp_env["LD_PRELOAD"] = os.path.join(ROOT, "flexric/build_py/libasn1_nr_rrc.so")
xapp_env["GLIBC_TUNABLES"] = "glibc.rtld.execstack=2"
xapp_env["PYTHONPATH"] = xapp_cwd

xapp_out_file = open(xapp_out_path, "w")
cmd_xapp = ["timeout", "-s", "INT", "-k", "15", "75", "python3", os.path.join(TOOLS, "py_probe.py")]
proc_xapp = subprocess.Popen(cmd_xapp, cwd=xapp_cwd, env=xapp_env, stdout=xapp_out_file, stderr=subprocess.STDOUT)

# Wait 8 s then locate newest /tmp/xapp_db_* (excluding -wal / -shm) with mtime >= T0
time.sleep(8.0)

candidates = []
for p in glob.glob("/tmp/xapp_db_*"):
    if p.endswith("-wal") or p.endswith("-shm"):
        continue
    try:
        mt = os.path.getmtime(p)
        if mt >= T0:
            candidates.append((mt, p))
    except OSError:
        pass

if not candidates:
    print("khong thay DB xapp")
    fcsv.close()
    xapp_out_file.close()
    sys.exit(1)

candidates.sort(reverse=True)
dbx = candidates[0][1]
print(f"DBX: {dbx}")
sys.stdout.flush()

# Load classification model
pack = joblib.load(MODEL_PATH)
model, cols = pack["model"], pack["cols"]
model.n_jobs = 1

tmp_live = f"/tmp/livepy_{SEED}"
os.makedirs(tmp_live, exist_ok=True)

# 3. Main loop
loop_start = time.time()
last_tmax = None
last_inc = loop_start
n_loop_err = 0
n_fallback_rounds = 0
max_build_s = None

# Track per-UE statistics: first wall with n>0, first wall with valid pred, last pred
ue_track = {}

while True:
    it0 = time.time()
    wall = it0
    if it0 - loop_start >= MAX_S:
        print("Dung: sau 400 s")
        break

    rc_round = 0
    tmax = None
    t_build = None
    cnt = [0, 0, 0]
    round_rows = []

    try:
        # Clear scratch directory contents
        for f in os.listdir(tmp_live):
            p = os.path.join(tmp_live, f)
            if os.path.isdir(p) and not os.path.islink(p):
                shutil.rmtree(p)
            else:
                os.remove(p)

        # sqlite3 .backup to /tmp/livepy_<SEED>/gmrp.db
        dst_db_path = os.path.join(tmp_live, "gmrp.db")
        src_conn = sqlite3.connect(f"file:{dbx}?mode=ro", uri=True)
        dst_conn = sqlite3.connect(dst_db_path)
        src_conn.backup(dst_conn)
        src_conn.close()

        # Query tmax and mac samples
        tmax = min(dst_conn.execute(f"SELECT MAX(tstamp)/1e6 FROM {t}").fetchone()[0]
                   for t in ("MAC_UE", "RLC_bearer", "PDCP_bearer"))
        mac = dst_conn.execute("SELECT tstamp/1e6, rnti FROM MAC_UE").fetchall()
        dst_conn.close()

        # Copy gnb_latest.log to gnb.log
        shutil.copyfile(GNB_LATEST, os.path.join(tmp_live, "gnb.log"))

        # Synthetic manifest ONLY from gnb.log
        iv = bd.parse_gnb_log(os.path.join(tmp_live, "gnb.log"))
        cu_ue_first = {}
        for item in sorted(iv, key=lambda x: x["t_start"]):
            cid = item["cu_ue_id"]
            if cid not in cu_ue_first:
                cu_ue_first[cid] = item["t_start"]

        manifest = []
        for n_idx, (cid, t_start) in enumerate(cu_ue_first.items(), start=1):
            manifest.append({
                "ns": f"ue{n_idx}",
                "imsi": "",
                "sst": 0,
                "profile": "unknown",
                "ue_ip": "",
                "ue_start_ts": int(t_start),
                "capture_start": 0,
                "capture_stop": 9999999999,
                "traffic_start": 0,
                "traffic_stop": 9999999999,
                "params": {"rate_kbps": "", "pkt_len": "", "direction": ""},
                "seed": 0
            })
        with open(os.path.join(tmp_live, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2)

        # Check MAC_UE mapping branches
        for ts, rnti in mac:
            if any(i["rnti_dec"] == rnti and i["t_start"] <= ts <= i["t_end"] + 1.0 for i in iv):
                cnt[0] += 1
            elif any(i["t_start"] <= ts <= i["t_end"] + 1.0 for i in iv):
                cnt[1] += 1
            else:
                cnt[2] += 1

        # Run build_dataset.py with nice -n 19
        out_csv = os.path.join(tmp_live, "dataset_live.csv")
        t_b0 = time.monotonic()
        r = subprocess.run(
            ["nice", "-n", "19", sys.executable, os.path.join(TOOLS, "build_dataset.py"),
             "--run-dir", tmp_live, "--out", out_csv, "--report", os.path.join(tmp_live, "report.txt")],
            stdout=subprocess.DEVNULL
        )
        t_build = time.monotonic() - t_b0
        if r.returncode != 0:
            rc_round = r.returncode
            raise RuntimeError(f"build_dataset.py failed with rc={r.returncode}")

        if max_build_s is None or t_build > max_build_s:
            max_build_s = t_build

        # Filter completed windows: window_start_utc + 1.0 <= tmax - 1.0
        df = pd.read_csv(out_csv)
        if tmax is not None:
            df = df[df["window_start_utc"] + 1.0 <= tmax - 1.0].copy()

        # Gate filtering
        kbps = (df["dl_bytes_per_s"] + df["ul_bytes_per_s"]).fillna(0) * 8 / 1e3
        g = df[kbps > GATE_KBPS].copy()

        if len(g):
            g["pred"] = model.predict(g[cols].fillna(0.0))

        for cid in sorted(cu_ue_first.keys()):
            gs = g[g["cu_ue_id"] == cid].sort_values("window_start_utc") if len(g) else g
            n_pass = len(gs)
            if n_pass >= 3:
                pred = gs["pred"].head(10).mode().iloc[0]
            else:
                pred = "chua_du"
            round_rows.append({"cu_ue_id": cid, "n": n_pass, "du_doan": pred})

    except Exception as e:
        rc_round = 1 if rc_round == 0 else rc_round
        n_loop_err += 1

    if (cnt[1] + cnt[2]) > 0:
        n_fallback_rounds += 1

    # Write to CSV
    b_val = f"{t_build:.2f}" if t_build is not None else ""
    t_val = f"{tmax:.2f}" if tmax is not None else ""
    if round_rows:
        for r_row in round_rows:
            cid = r_row["cu_ue_id"]
            n_p = r_row["n"]
            pred = r_row["du_doan"]
            wr.writerow({
                "wall": f"{wall:.3f}",
                "tmax": t_val,
                "build_s": b_val,
                "khop_RNTI": cnt[0],
                "du_phong_tg": cnt[1],
                "du_phong_cuoi": cnt[2],
                "cu_ue_id": cid,
                "n": n_p,
                "du_doan": pred,
                "rc": rc_round
            })
            # Track latency & predictions
            u = ue_track.setdefault(cid, {"first_n_wall": None, "first_pred_wall": None, "last_pred": None})
            if n_p > 0 and u["first_n_wall"] is None:
                u["first_n_wall"] = wall
            if pred != "chua_du" and u["first_pred_wall"] is None:
                u["first_pred_wall"] = wall
            u["last_pred"] = pred
    else:
        wr.writerow({
            "wall": f"{wall:.3f}",
            "tmax": t_val,
            "build_s": b_val,
            "khop_RNTI": cnt[0],
            "du_phong_tg": cnt[1],
            "du_phong_cuoi": cnt[2],
            "cu_ue_id": "",
            "n": "",
            "du_doan": "",
            "rc": rc_round
        })
    fcsv.flush()

    # 1 line summary per loop
    summary_ue = " ".join(f"{r['cu_ue_id']}:{r['n']}/{r['du_doan']}" for r in round_rows)
    print(f"[loop] wall={wall:.1f} rc={rc_round} tmax={t_val} build_s={b_val} {summary_ue}")
    sys.stdout.flush()

    # Stall check: tmax not increased for 20 s
    if tmax is not None:
        if last_tmax is None or tmax > last_tmax:
            last_tmax = tmax
            last_inc = wall
    if wall - last_inc >= STALL_S:
        print("Dung: tmax khong tang 20 s lien tiep")
        break

    time.sleep(max(0.0, PERIOD_S - (time.time() - it0)))

fcsv.close()

# Close xApp subprocess output file
xapp_out_file.close()

# 5. Post-loop: Copy DBX and sidecars into RUN/py_db/
py_db_dir = os.path.join(run_dir, "py_db")
os.makedirs(py_db_dir, exist_ok=True)
dbx_name = os.path.basename(dbx)
dbx_dir = os.path.dirname(dbx)
if os.path.exists(dbx):
    shutil.copy2(dbx, os.path.join(py_db_dir, dbx_name))
for ext in ("-wal", "-shm"):
    side_file = os.path.join(dbx_dir, dbx_name + ext)
    if os.path.exists(side_file):
        shutil.copy2(side_file, os.path.join(py_db_dir, dbx_name + ext))

# Wait up to 120 s for run_batch to finish (RUN/dataset.csv exists)
print("Doi RUN/dataset.csv toi da 120 s...")
dataset_run_path = os.path.join(run_dir, "dataset.csv")
t_wait_start = time.time()
while time.time() - t_wait_start < 120.0:
    if os.path.isfile(dataset_run_path):
        break
    time.sleep(2.0)

# Offline evaluation & final summary table
if os.path.isfile(dataset_run_path):
    df_off = pd.read_csv(dataset_run_path)
    # Compute offline prediction per UE: gate > 5.0, sorted by window_start_utc, first 10, mode
    kbps_off = (df_off["dl_bytes_per_s"] + df_off["ul_bytes_per_s"]).fillna(0) * 8 / 1e3
    g_off = df_off[kbps_off > GATE_KBPS].copy()
    if len(g_off):
        g_off["pred"] = model.predict(g_off[cols].fillna(0.0))

    offline_preds = {}
    truth_labels = {}
    for cid in df_off["cu_ue_id"].unique():
        sub_all = df_off[df_off["cu_ue_id"] == cid]
        truth_labels[cid] = sub_all["label_manifest"].iloc[0]
        sub_g = g_off[g_off["cu_ue_id"] == cid].sort_values("window_start_utc") if len(g_off) else g_off
        if len(sub_g) >= 3:
            offline_preds[cid] = sub_g["pred"].head(10).mode().iloc[0]
        else:
            offline_preds[cid] = "chua_du"

    all_uids = sorted(set(list(ue_track.keys()) + list(truth_labels.keys())), key=lambda x: int(x) if str(x).isdigit() else str(x))
    print("\n=== BANG TONG KET CUOI CUNG ===")
    print(f"{'cu_ue_id':>8} {'nhan_that':>9} {'du_doan_live':>13} {'du_doan_off':>12} {'dong_y':>8} {'dung/sai':>8} {'tre_s':>8}")
    for cid in all_uids:
        truth = truth_labels.get(cid, "N/A")
        u = ue_track.get(cid, {"first_n_wall": None, "first_pred_wall": None, "last_pred": "N/A"})
        pred_live = u["last_pred"] if u["last_pred"] is not None else "N/A"
        pred_off = offline_preds.get(cid, "N/A")
        dong_y = "co" if pred_live == pred_off else "khong"
        dung_sai = "dung" if pred_live == truth else "sai"
        if u["first_pred_wall"] and u["first_n_wall"]:
            tre_s = f"{u['first_pred_wall'] - u['first_n_wall']:.1f}"
        else:
            tre_s = "-"
        print(f"{cid:>8} {str(truth):>9} {str(pred_live):>13} {str(pred_off):>12} {dong_y:>8} {dung_sai:>8} {tre_s:>8}")
else:
    print("Khong tim thay RUN/dataset.csv sau 120 s")

# 6. Final metrics
print("\n=== THONG SO BO SUNG ===")
print(f"so vong loi: {n_loop_err}")
print(f"so vong co du_phong_tg+du_phong_cuoi > 0: {n_fallback_rounds}")
print(f"build_s lon nhat: {max_build_s}")
