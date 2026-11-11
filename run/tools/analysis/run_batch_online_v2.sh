#!/bin/bash
# Master runner for Online Evaluation v2 (18 runs: 12 Stratum A + 6 Stratum B)
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools; A=$ROOT/run/tools/analysis
DUR=${DUR:-60}

# Verify sudo privileges and set unlimited RT time limit
echo "256806" | sudo -S -v || exit 1
echo "256806" | sudo -S prlimit --rttime=unlimited:unlimited --pid=$$ 2>/dev/null
ulimit -R unlimited 2>/dev/null
( while true; do echo "256806" | sudo -S -v 2>/dev/null; sleep 40; done ) & KEEP=$!

cleanup(){
  sudo pkill -INT -f "[n]r-uesoftmodem"; sleep 6; sudo pkill -9 -f "[n]r-uesoftmodem" 2>/dev/null
  sudo pkill -INT -f "[n]r-softmodem"; pkill -INT -f "[n]earRT-RIC"; sleep 4
  sudo pkill -9 -f "[n]r-softmodem" 2>/dev/null; pkill -9 -f "[n]earRT-RIC" 2>/dev/null
}
trap 'cleanup; kill $KEEP 2>/dev/null' EXIT

for ns in 1 2 3; do
  sudo ip netns list | grep -qw ue$ns || { echo "Loi: Thieu namespace ue$ns"; exit 1; }
done

TS_BATCH=$(date +%Y%m%d_%H%M%S)
BATCH=$ROOT/run/data/batch_${TS_BATCH}_online_v2
mkdir -p "$BATCH"
mkdir -p "$ROOT/results/online_v2"
LOG=$BATCH/batch_log.tsv
EVAL_LOG=$BATCH/online_vs_offline_eval.tsv
echo -e "run_idx\tseed\tstratum\tstatus\trun_dir\tduration_s\tdetail" > $LOG
echo -e "run_idx\tseed\tstratum\tcu_ue_id\ty_true\ty_online\ty_offline\tmatch\tstatus\trate_kbps\tpkt_len\tdirection" > $EVAL_LOG

echo "KHOI TAO BATCH ONLINE V2: $BATCH"

SEEDS_A=(900 901 902 903 904 905 906 907 908 909 910 911)
SEEDS_B=(912 913 914 915 916 917)
BACKUP_SEEDS=(918 919 920)
BACKUP_PTR=0

ALL_SEEDS=("${SEEDS_A[@]}" "${SEEDS_B[@]}")
ALL_STRATA=("A" "A" "A" "A" "A" "A" "A" "A" "A" "A" "A" "A" "B" "B" "B" "B" "B" "B")

RUN_IDX=1
SUCC_COUNT=0

for idx in $(seq 0 17); do
  SEED=${ALL_SEEDS[$idx]}
  STRATUM=${ALL_STRATA[$idx]}
  
  while true; do
    echo "================================================================================"
    echo "RUN $RUN_IDX/18 | Stratum $STRATUM | Seed $SEED | $(date +%T)"
    
    # Check execution conditions
    pkill chrome 2>/dev/null
    sleep 1
    GOV=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)
    CHR=$(pgrep -c chrome 2>/dev/null); CHR=${CHR:-0}
    echo "governor=$GOV chrome=$CHR"
    echo "RAM kha_dung=$(free -m | awk 'NR==2{print $7}') MB, load=$(cut -d' ' -f1 /proc/loadavg)"
    
    if [ "$GOV" != "performance" ] || [ "$CHR" -ne 0 ]; then
      echo "DIEU KIEN KHONG DAT: governor=$GOV (can performance), chrome=$CHR (can 0) -> DUNG VA BAO!"
      exit 1
    fi
    
    T_START=$(date +%s)
    cleanup
    
    # 1. Restart Core
    if ! $T/restart_core.sh > $BATCH/core_${RUN_IDX}_s${SEED}.log 2>&1; then
      echo -e "$RUN_IDX\t$SEED\t$STRATUM\tFAIL_INFRA\tnone\t0\tcore khong san sang (PFCP)" | tee -a $LOG
      if [ $BACKUP_PTR -lt ${#BACKUP_SEEDS[@]} ]; then
        SEED=${BACKUP_SEEDS[$BACKUP_PTR]}
        BACKUP_PTR=$((BACKUP_PTR+1))
        echo "Dung seed du phong $SEED cho run $RUN_IDX..."
        continue
      else
        echo "Het seed du phong, dung!"
        exit 1
      fi
    fi
    
    # 2. Start RIC
    nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > $BATCH/ric_${RUN_IDX}_s${SEED}.log 2>&1 &
    sleep 4
    
    # 3. Start gNB
    nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
    
    OK_E2=0
    for k in $(seq 1 60); do
      if grep -q "E2 SETUP-REQUEST" $BATCH/ric_${RUN_IDX}_s${SEED}.log 2>/dev/null; then
        OK_E2=1
        break
      fi
      sleep 1
    done
    
    if [ $OK_E2 -ne 1 ]; then
      echo -e "$RUN_IDX\t$SEED\t$STRATUM\tFAIL_INFRA\tnone\t0\tgNB khong ket noi E2" | tee -a $LOG
      if [ $BACKUP_PTR -lt ${#BACKUP_SEEDS[@]} ]; then
        SEED=${BACKUP_SEEDS[$BACKUP_PTR]}
        BACKUP_PTR=$((BACKUP_PTR+1))
        echo "Dung seed du phong $SEED cho run $RUN_IDX..."
        continue
      else
        echo "Het seed du phong, dung!"
        exit 1
      fi
    fi
    sleep 5
    
    # 4. Generate permutation plan
    PLAN=$(python3 $T/perm_specs.py $SEED 1)
    echo "$PLAN" > $BATCH/perm_${RUN_IDX}_s${SEED}.txt
    
    # 5. Start UEs
    OK_UE=1
    while read -r pn psst pimsi pprof; do
      $T/start_ue_ns.sh $pn $psst $pimsi >> $BATCH/ue_start_${RUN_IDX}_s${SEED}.log 2>&1 </dev/null || { OK_UE=0; break; }
    done <<< "$PLAN"
    
    UE_PROC=$(pgrep -c -x nr-uesoftmodem 2>/dev/null); UE_PROC=${UE_PROC:-0}
    if [ $OK_UE -ne 1 ] || [ "$UE_PROC" -ne 6 ]; then
      echo -e "$RUN_IDX\t$SEED\t$STRATUM\tFAIL_INFRA\tnone\t0\tUE khong len (proc=$UE_PROC)" | tee -a $LOG
      if [ $BACKUP_PTR -lt ${#BACKUP_SEEDS[@]} ]; then
        SEED=${BACKUP_SEEDS[$BACKUP_PTR]}
        BACKUP_PTR=$((BACKUP_PTR+1))
        echo "Dung seed du phong $SEED cho run $RUN_IDX..."
        continue
      else
        echo "Het seed du phong, dung!"
        exit 1
      fi
    fi
    
    # 6. Capture traffic with proper Stratum generator
    if [ "$STRATUM" = "B" ]; then
      P_SET="v2_strataB"
    else
      P_SET="v2"
    fi
    
    OUT=$(PLANSET=$P_SET $A/capture_multi_v2.sh $DUR $(echo "$PLAN" | awk '{printf "%s:%s:%s:%s ",$1,$2,$3,$4}') --seed $SEED 2>&1)
    echo "$OUT" > $BATCH/capture_${RUN_IDX}_s${SEED}.log
    RUNDIR=$(echo "$OUT" | grep -o "^RUN=.*" | tail -1 | cut -d= -f2)
    
    if [ ! -d "$RUNDIR" ]; then
      echo -e "$RUN_IDX\t$SEED\t$STRATUM\tFAIL_INFRA\tnone\t0\tcapture khong tao thu muc run" | tee -a $LOG
      if [ $BACKUP_PTR -lt ${#BACKUP_SEEDS[@]} ]; then
        SEED=${BACKUP_SEEDS[$BACKUP_PTR]}
        BACKUP_PTR=$((BACKUP_PTR+1))
        echo "Dung seed du phong $SEED cho run $RUN_IDX..."
        continue
      else
        echo "Het seed du phong, dung!"
        exit 1
      fi
    fi
    
    # 7. Build dataset for offline evaluation & label_agree validation
    python3 $T/build_dataset.py --run-dir "$RUNDIR" --out "$RUNDIR/dataset.csv" --report "$RUNDIR/report.txt" >/dev/null 2>&1
    
    # Check traffic quality
    BAD_TRAFFIC=$(grep -L -E "iperf Done|ping statistics" $RUNDIR/traffic_[0-9]*.txt 2>/dev/null | wc -l)
    if [ "$BAD_TRAFFIC" -gt 0 ]; then
      echo -e "$RUN_IDX\t$SEED\t$STRATUM\tFAIL_INFRA\t$RUNDIR\t0\ttraffic loi=$BAD_TRAFFIC" | tee -a $LOG
      mkdir -p $ROOT/run/data/runs_bad
      mv "$RUNDIR" $ROOT/run/data/runs_bad/
      if [ $BACKUP_PTR -lt ${#BACKUP_SEEDS[@]} ]; then
        SEED=${BACKUP_SEEDS[$BACKUP_PTR]}
        BACKUP_PTR=$((BACKUP_PTR+1))
        echo "Dung seed du phong $SEED cho run $RUN_IDX..."
        continue
      else
        echo "Het seed du phong, dung!"
        exit 1
      fi
    fi
    
    # 8. Run online inference directly on gmrp.db + gnb.log
    python3 $T/classify_db.py "$RUNDIR/gmrp.db" "$RUNDIR/gnb.log" > "$RUNDIR/online_classify.txt" 2>&1
    
    # 9. Run comparison script between online and offline
    python3 - "$RUNDIR" "$RUN_IDX" "$SEED" "$STRATUM" "$EVAL_LOG" <<'PY'
import sys, os, json
import pandas as pd
import numpy as np
import joblib

rundir, run_idx, seed, stratum, eval_log = sys.argv[1:6]

# Read manifest for true labels and traffic params
manifest = json.load(open(os.path.join(rundir, "manifest.json")))
manifest_map = {}
prof_map = {"embb": 1, "urllc": 2, "mmtc": 3}
for m in manifest:
    # cu_ue_id is 1-indexed in order of ns (ue1->1, ue2->2, ue3->3)
    cu = int(m["ns"].replace("ue", ""))
    manifest_map[cu] = {
        "y_true": prof_map[m["profile"]],
        "rate": m["params"]["rate_kbps"],
        "pkt_len": m["params"]["pkt_len"],
        "dir": m["params"]["direction"]
    }

# Read online predictions
online_preds = {}
for line in open(os.path.join(rundir, "online_classify.txt")):
    parts = line.split()
    if len(parts) >= 3 and parts[0].isdigit() and parts[2].isdigit():
        online_preds[int(parts[0])] = int(parts[2])

# Compute offline predictions
model = joblib.load("models/slice_clf_v1.joblib")
features = model.feature_names_in_
dataset_path = os.path.join(rundir, "dataset.csv")
df = pd.read_csv(dataset_path)

# Apply online decision rule on offline dataset
GATE_KBPS = 5.0
offline_preds = {}
for cu in [1, 2, 3]:
    sub = df[df["cu_ue_id"] == cu].copy()
    sub = sub[(sub.phase == "traffic") & (sub.label_agree.astype(str) != "False") & (sub.b_dt_ok.astype(str) == "True")].copy()
    sub.sort_values(by="window_start_utc", inplace=True)
    bps = (sub["dl_bytes_per_s"].fillna(0) + sub["ul_bytes_per_s"].fillna(0)) * 8 / 1e3
    valid_sub = sub[bps >= GATE_KBPS]
    
    if len(valid_sub) < 3:
        offline_preds[cu] = 0 # Skipped
    else:
        top10 = valid_sub.head(10)
        X = top10[features].fillna(0.0)
        preds = model.predict(X)
        votes = pd.Series(preds).value_counts()
        offline_preds[cu] = int(votes.index[0])

# Append to eval_log
with open(eval_log, "a") as f:
    for cu in [1, 2, 3]:
        y_t = manifest_map[cu]["y_true"]
        y_on = online_preds.get(cu, 0)
        y_off = offline_preds.get(cu, 0)
        match = (y_on == y_off)
        corr_on = (y_on == y_t)
        f.write(f"{run_idx}\t{seed}\t{stratum}\t{cu}\t{y_t}\t{y_on}\t{y_off}\t{match}\t{corr_on}\t{manifest_map[cu]['rate']}\t{manifest_map[cu]['pkt_len']}\t{manifest_map[cu]['dir']}\n")

PY

    T_END=$(date +%s)
    DUR_TOTAL=$((T_END - T_START))
    echo -e "$RUN_IDX\t$SEED\t$STRATUM\tOK\t$RUNDIR\t$DUR_TOTAL\tThanh cong" | tee -a $LOG
    
    if [ "$RUN_IDX" -eq 1 ]; then
      echo "THOI_GIAN_THAT_RUN_1=$DUR_TOTAL" > $BATCH/run1_time.txt
      echo "=== [THONG BAO THOI GIAN THAT RUN 1]: $DUR_TOTAL giay (~$((DUR_TOTAL/60)) phut $((DUR_TOTAL%60)) giay) ==="
    fi
    
    SUCC_COUNT=$((SUCC_COUNT+1))
    RUN_IDX=$((RUN_IDX+1))
    break
  done
done

echo "================================================================================"
echo "HOAN THANH BATCH ONLINE V2: $SUCC_COUNT/18 run thanh cong."
echo "Log: $LOG"
echo "Eval log: $EVAL_LOG"
