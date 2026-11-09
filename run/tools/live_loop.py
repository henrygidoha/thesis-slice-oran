#!/usr/bin/env python3
"""Repeatedly run live_once.py on a fresh multi3ue run and log per-UE results.

Usage: live_loop.py
Writes: /tmp/live_<run>/ (via live_once.py) and ~/thesis_final_one/results/live_loop.csv
"""
import csv, glob, os, re, subprocess, sys, time

HOME = os.path.expanduser("~/thesis_final_one")
LIVE_ONCE = os.path.join(HOME, "run/tools/live_once.py")
GNB_LOG = os.path.join(HOME, "run/logs/gnb_latest.log")
RUNS_GLOB = os.path.join(HOME, "run/data/runs/*_multi3ue")
OUT_CSV = os.path.join(HOME, "results/live_loop.csv")
WAIT_RUN_S = 300
PERIOD_S = 2.0
STALL_S = 20.0
MAX_S = 400.0
FIELDS = ["wall", "run", "tmax", "build_s", "khop_RNTI", "du_phong_tg", "du_phong_cuoi",
          "cu_ue_id", "n", "du_doan", "nhan_that", "ket_qua", "rc"]

T_START = time.time()

# CSV with header (overwritten each invocation)
os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
fcsv = open(OUT_CSV, "w", newline="")
wr = csv.DictWriter(fcsv, fieldnames=FIELDS)
wr.writeheader()
fcsv.flush()


# 1. wait for a new run
def find_run():
    for d in sorted(glob.glob(RUNS_GLOB), reverse=True):
        g = os.path.join(d, "gmrp.db")
        if (os.path.isfile(g) and os.path.getmtime(g) >= T_START - 1
                and os.path.isfile(os.path.join(d, "plan.tsv"))
                and os.path.isfile(os.path.join(d, "ue_ready.txt"))):
            return d
    return None


run = None
while time.time() - T_START < WAIT_RUN_S:
    run = find_run()
    if run:
        break
    time.sleep(1.0)
if not run:
    print("khong thay run moi")
    fcsv.close()
    sys.exit(1)
run_name = os.path.basename(run)
print(f"run: {run}")
sys.stdout.flush()


def parse(out):
    res = {"tmax": None, "build_s": None, "map": (None, None, None), "rows": []}
    in_table = False
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("tmax:"):
            try:
                res["tmax"] = float(s.split(":", 1)[1])
            except ValueError:
                pass
        elif s.startswith("build_dataset time"):
            try:
                res["build_s"] = float(s.split(":", 1)[1])
            except ValueError:
                pass
        elif s.startswith("MAC_UE mapping"):
            nums = re.findall(r"-?\d+", s.split(":", 1)[1])
            if len(nums) >= 3:
                res["map"] = tuple(int(x) for x in nums[:3])
        elif s.startswith("cu_ue_id"):
            in_table = True
        elif in_table:
            p = s.split()
            if len(p) == 5:
                res["rows"].append(dict(zip(["cu_ue_id", "n", "du_doan", "nhan_that", "ket_qua"], p)))
            else:
                in_table = False
    return res


# 2-3. loop
loop_start = time.time()
last_tmax, last_inc = None, loop_start
n_iter = n_err = n_fallback = 0
max_build = None
ue = {}  # cu_ue_id -> dict(first_n_wall, first_pred_wall, last_pred, truth, last_res)

while True:
    it0 = time.time()
    if it0 - loop_start >= MAX_S:
        print("stop: dat 400 s")
        break
    n_iter += 1
    rc, out = None, ""
    try:
        p = subprocess.run(["nice", "-n", "19", sys.executable, LIVE_ONCE, run, GNB_LOG],
                           capture_output=True, text=True, timeout=120)
        rc, out = p.returncode, p.stdout
    except Exception as e:  # noqa: BLE001
        out = ""
        rc = f"EXC:{type(e).__name__}"
    r = parse(out)
    err = (rc not in (0, 2)) or r["tmax"] is None
    if err:
        n_err += 1
    wall = time.time()
    k, f1, f2 = r["map"]
    if (f1 or 0) + (f2 or 0) > 0:
        n_fallback += 1
    if r["build_s"] is not None:
        max_build = r["build_s"] if max_build is None else max(max_build, r["build_s"])
    base = dict(wall=f"{wall:.3f}", run=run_name, tmax=r["tmax"], build_s=r["build_s"],
                khop_RNTI=k, du_phong_tg=f1, du_phong_cuoi=f2, rc=rc)
    if r["rows"]:
        for row in r["rows"]:
            wr.writerow({**base, **row})
            u = ue.setdefault(row["cu_ue_id"], dict(first_n_wall=None, first_pred_wall=None,
                                                    last_pred=None, truth=None, last_res=None))
            try:
                n = int(row["n"])
            except ValueError:
                n = 0
            if n > 0 and u["first_n_wall"] is None:
                u["first_n_wall"] = wall
            if row["du_doan"] != "chua_du" and u["first_pred_wall"] is None:
                u["first_pred_wall"] = wall
            u["last_pred"], u["truth"], u["last_res"] = row["du_doan"], row["nhan_that"], row["ket_qua"]
    else:
        wr.writerow({**base, "cu_ue_id": "", "n": "", "du_doan": "", "nhan_that": "", "ket_qua": ""})
    fcsv.flush()
    print(f"[{n_iter}] rc={rc} tmax={r['tmax']} build_s={r['build_s']} map={r['map']} "
          + " ".join(f"{x['cu_ue_id']}:{x['n']}/{x['du_doan']}" for x in r["rows"]))
    sys.stdout.flush()

    # 4. stall check
    if r["tmax"] is not None and (last_tmax is None or r["tmax"] > last_tmax):
        last_tmax, last_inc = r["tmax"], wall
    if wall - last_inc >= STALL_S:
        print("stop: tmax khong tang 20 s")
        break
    time.sleep(max(0.0, PERIOD_S - (time.time() - it0)))

fcsv.close()

# summary
print("=== TONG KET ===")
print(f"run: {run_name}")
print(f"{'cu_ue_id':>8} {'wall_n>0':>15} {'wall_du_doan':>15} {'tre_s':>7} {'du_doan_cuoi':>12} {'nhan_that':>9} {'ket_qua':>8}")
for cid in sorted(ue, key=lambda x: int(x) if x.isdigit() else x):
    u = ue[cid]
    fn = f"{u['first_n_wall']:.3f}" if u["first_n_wall"] else "-"
    fp = f"{u['first_pred_wall']:.3f}" if u["first_pred_wall"] else "-"
    lat = (f"{u['first_pred_wall'] - u['first_n_wall']:.1f}"
           if u["first_pred_wall"] and u["first_n_wall"] else "-")
    print(f"{cid:>8} {fn:>15} {fp:>15} {lat:>7} {str(u['last_pred']):>12} {str(u['truth']):>9} {str(u['last_res']):>8}")
print(f"so lan lap: {n_iter}")
print(f"so lan lap loi: {n_err}")
print(f"so lan lap co du_phong_tg+du_phong_cuoi > 0: {n_fallback}")
print(f"build_s lon nhat: {max_build}")
print(f"csv: {OUT_CSV}")
