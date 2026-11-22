#!/bin/bash
# usage: run_batch_v3.sh NUM_RUNS SEED_START [DURATION]
#        run_batch_v3.sh --check-only OUT_DIR [SEED]
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools
MIN_MEM_KB=${MIN_MEM_KB:-4194304}

check_conditions() {
  local phase="$1" cond_file="$2" tsv_file="$3" seed="$4"
  local ts govs uniq_gov gov_summary c_chr c_chm chrome_cnt mem_kb loadavg reasons="" status="OK"
  ts=$(date -Iseconds)
  govs=$(cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null)
  if [ -z "$govs" ]; then
    uniq_gov="UNKNOWN"
    reasons="${reasons}governor_unreadable; "
  else
    uniq_gov=$(echo "$govs" | sort -u | tr '\n' ',' | sed 's/,$//')
    if [ "$uniq_gov" = "performance" ]; then
      gov_summary="tat_ca_performance"
    else
      gov_summary="$uniq_gov"
      reasons="${reasons}governor=$uniq_gov!=performance; "
    fi
  fi
  [ -z "$gov_summary" ] && gov_summary="UNKNOWN"

  c_chr=$(pgrep -ic chrome 2>/dev/null || true); [ -z "$c_chr" ] && c_chr=0
  c_chm=$(pgrep -ic chromium 2>/dev/null || true); [ -z "$c_chm" ] && c_chm=0
  chrome_cnt=$((c_chr + c_chm))
  [ "$chrome_cnt" -eq 0 ] || reasons="${reasons}chrome=$chrome_cnt>0; "

  mem_kb=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)
  [ -n "$mem_kb" ] && [ "$mem_kb" -ge "$MIN_MEM_KB" ] || reasons="${reasons}MemAvailable=${mem_kb:-0}kB<${MIN_MEM_KB}kB; "

  loadavg=$(awk '{print $1"/"$2"/"$3}' /proc/loadavg)
  [ -n "$reasons" ] && status="VI_PHAM"

  if [ -n "$cond_file" ]; then
    {
      echo "=== $phase ($ts) seed=$seed ==="
      echo "governor=$gov_summary"
      echo "chrome=$chrome_cnt (chrome=$c_chr, chromium=$c_chm)"
      echo "MemAvailable_kB=$mem_kb (min=$MIN_MEM_KB)"
      echo "loadavg=$loadavg"
      echo "status=$status${reasons:+ ($reasons)}"
    } >> "$cond_file"
  fi
  if [ -n "$tsv_file" ]; then
    echo -e "${seed}\t${ts}\t${gov_summary}\t${chrome_cnt}\t${mem_kb}\t${loadavg}\t${status}${reasons:+ ($reasons)}" >> "$tsv_file"
  fi
  if [ "$status" != "OK" ]; then
    echo "VI PHAM DIEU KIEN ($phase, seed=$seed): $reasons" >&2
    return 1
  fi
  return 0
}

if [ "${1:-}" = "--check-only" ]; then
  OUTDIR=${2:-/tmp}; SEED=${3:-0}; mkdir -p "$OUTDIR"
  TSV="$OUTDIR/batch_conditions.tsv"
  [ -f "$TSV" ] || echo -e "seed\tthoi_diem\tgovernor\tchrome\tmemavail_kB\tloadavg_1_5_15\tket_qua" > "$TSV"
  check_conditions "START" "$OUTDIR/conditions.txt" "$TSV" "$SEED"
  exit $?
fi

N=${1:?so run}; S0=${2:?seed dau}; DUR=${3:-60}
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
BATCH=$ROOT/run/data/batch_$(date +%Y%m%d_%H%M%S); mkdir -p $BATCH; LOG=$BATCH/batch_log.tsv; echo "PLANSET=${PLANSET:-v1}" > $BATCH/planset.txt
echo -e "run\tseed\tstatus\trun_dir\tdetail" > $LOG
COND_TSV=$BATCH/batch_conditions.tsv
echo -e "seed\tthoi_diem\tgovernor\tchrome\tmemavail_kB\tloadavg_1_5_15\tket_qua" > "$COND_TSV"

cleanup(){
  sudo pkill -INT -f "[n]r-uesoftmodem"; sleep 6; sudo pkill -9 -f "[n]r-uesoftmodem"
  sudo pkill -INT -f "[n]r-softmodem"; pkill -INT -f "[n]earRT-RIC"; sleep 4
  sudo pkill -9 -f "[n]r-softmodem"; pkill -9 -f "[n]earRT-RIC"
}
trap 'cleanup; kill $KEEP 2>/dev/null' EXIT
for ns in 1 2 3; do sudo ip netns list | grep -qw ue$ns || { echo "thieu namespace ue$ns"; exit 1; }; done
FAILS=0; RUNDIR=""
fail(){ echo -e "$i\t$SEED\tFAIL\t${RUNDIR:-none}\t$1" | tee -a $LOG; docker logs --since 4m oai-smf > $BATCH/fail_${i}_smf.log 2>&1; docker logs --since 4m oai-upf > $BATCH/fail_${i}_upf.log 2>&1; FAILS=$((FAILS+1))
  if [ -n "$RUNDIR" ] && [ -d "$RUNDIR" ]; then mkdir -p $ROOT/run/data/runs_bad; mv "$RUNDIR" $ROOT/run/data/runs_bad/; fi; }

for i in $(seq 1 $N); do
  SEED=$((S0+i-1)); RUNDIR=""; echo "===== RUN $i/$N seed=$SEED $(date +%T) ====="
  COND_TMP="$BATCH/cond_${i}_seed${SEED}.txt"; : > "$COND_TMP"
  check_conditions "START" "$COND_TMP" "$COND_TSV" "$SEED" || { echo "DUNG BATCH vi vi pham dieu kien o run $i (seed=$SEED)"; exit 2; }
  cleanup
  $T/restart_core.sh > $BATCH/core_$i.log 2>&1 || { fail "core khong san sang (PFCP)"; [ $FAILS -ge 3 ] && break; continue; }
  nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > $BATCH/ric_$i.log 2>&1 &
  sleep 4
  nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
  ok=0; for k in $(seq 1 60); do grep -q "E2 SETUP-REQUEST" $BATCH/ric_$i.log && { ok=1; break; }; sleep 1; done
  [ $ok = 1 ] || { fail "gNB khong ket noi E2"; [ $FAILS -ge 3 ] && break; continue; }
  sleep 5
  ok=1
  PLAN=$(python3 $T/perm_specs_v3.py $SEED ${PERM:-0}); echo "$PLAN" > $BATCH/perm_$i.txt
  while read -r pn psst pimsi pprof; do
    $T/start_ue_ns.sh $pn $psst $pimsi >> $BATCH/ue_start_$i.log 2>&1 </dev/null || { ok=0; break; }
  done <<< "$PLAN"
  [ $ok = 1 ] && [ "$(pgrep -c -x nr-uesoftmodem)" -eq 6 ] || { fail "UE khong len hoac sai so tien trinh ($(pgrep -c -x nr-uesoftmodem))"; [ $FAILS -ge 3 ] && break; continue; }
  OUT=$($T/capture_multi_v3.sh $DUR $(echo "$PLAN" | awk '{printf "%s:%s:%s:%s ",$1,$2,$3,$4}') --seed $SEED 2>&1)
  echo "$OUT" > $BATCH/capture_$i.log
  RUNDIR=$(echo "$OUT" | grep -o "^RUN=.*" | tail -1 | cut -d= -f2)
  [ -d "$RUNDIR" ] || { RUNDIR=""; fail "capture khong tao thu muc run"; [ $FAILS -ge 3 ] && break; continue; }
  cp "$COND_TMP" "$RUNDIR/conditions.txt"
  python3 $T/build_dataset.py --run-dir $RUNDIR --out $RUNDIR/dataset.csv --report $RUNDIR/report.txt >/dev/null 2>&1
  LA=$(grep -m1 "label_agree" $RUNDIR/report.txt 2>/dev/null)
  TR=$(echo "$LA" | sed -n 's/.*True = \([0-9]*\).*/\1/p'); FA=$(echo "$LA" | sed -n 's/.*False = \([0-9]*\).*/\1/p')
  BAD_TRAFFIC=$(grep -L -E "iperf Done|ping statistics" $RUNDIR/traffic_[0-9]*.txt 2>/dev/null | wc -l)
  check_conditions "END" "$RUNDIR/conditions.txt" "" "$SEED" || true
  if [ "${FA:-1}" = 0 ] && [ "${TR:-0}" -ge 150 ] && [ "$BAD_TRAFFIC" = 0 ]; then
    [ "$SEED" = 9000 ] && ST="SMOKE" || ST="OK"
    echo -e "$i\t$SEED\t$ST\t$RUNDIR\ttrue=$TR false=$FA" | tee -a $LOG; FAILS=0
  else
    fail "label_agree true=${TR:-?} false=${FA:-?}, traffic loi=$BAD_TRAFFIC"; [ $FAILS -ge 3 ] && break
  fi
done
echo "===== XONG ====="; column -t -s $'\t' $LOG; echo "LOG=$LOG"
