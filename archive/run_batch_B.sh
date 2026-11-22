#!/bin/bash
# usage: run_batch.sh NUM_RUNS SEED_START [DURATION]
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools
N=${1:?so run}; S0=${2:?seed dau}; DUR=${3:-60}
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
BATCH=$ROOT/run/data/batch_$(date +%Y%m%d_%H%M%S); mkdir -p $BATCH; LOG=$BATCH/batch_log.tsv; echo "PLANSET=${PLANSET:-v1}" > $BATCH/planset.txt
echo -e "run\tseed\tstatus\trun_dir\tdetail" > $LOG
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
  cleanup
  $T/restart_core.sh > $BATCH/core_$i.log 2>&1 || { fail "core khong san sang (PFCP)"; [ $FAILS -ge 3 ] && break; continue; }
  nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > $BATCH/ric_$i.log 2>&1 &
  sleep 4
  nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
  ok=0; for k in $(seq 1 60); do grep -q "E2 SETUP-REQUEST" $BATCH/ric_$i.log && { ok=1; break; }; sleep 1; done
  [ $ok = 1 ] || { fail "gNB khong ket noi E2"; [ $FAILS -ge 3 ] && break; continue; }
  sleep 5
  ok=1
  PLAN=$(python3 $T/perm_specs_B.py $SEED ${PERM:-0}); echo "$PLAN" > $BATCH/perm_$i.txt
  while read -r pn psst pimsi pprof; do
    $T/start_ue_ns.sh $pn $psst $pimsi >> $BATCH/ue_start_$i.log 2>&1 </dev/null || { ok=0; break; }
  done <<< "$PLAN"
  [ $ok = 1 ] && [ "$(pgrep -c -x nr-uesoftmodem)" -eq 6 ] || { fail "UE khong len hoac sai so tien trinh ($(pgrep -c -x nr-uesoftmodem))"; [ $FAILS -ge 3 ] && break; continue; }
  OUT=$($T/capture_multi_B.sh $DUR $(echo "$PLAN" | awk '{printf "%s:%s:%s:%s ",$1,$2,$3,$4}') --seed $SEED 2>&1)
  echo "$OUT" > $BATCH/capture_$i.log
  RUNDIR=$(echo "$OUT" | grep -o "^RUN=.*" | tail -1 | cut -d= -f2)
  [ -d "$RUNDIR" ] || { RUNDIR=""; fail "capture khong tao thu muc run"; [ $FAILS -ge 3 ] && break; continue; }
  python3 $T/build_dataset.py --run-dir $RUNDIR --out $RUNDIR/dataset.csv --report $RUNDIR/report.txt >/dev/null 2>&1
  LA=$(grep -m1 "label_agree" $RUNDIR/report.txt 2>/dev/null)
  TR=$(echo "$LA" | sed -n 's/.*True = \([0-9]*\).*/\1/p'); FA=$(echo "$LA" | sed -n 's/.*False = \([0-9]*\).*/\1/p')
  BAD_TRAFFIC=$(grep -L -E "iperf Done|ping statistics" $RUNDIR/traffic_[0-9]*.txt 2>/dev/null | wc -l)
  if [ "${FA:-1}" = 0 ] && [ "${TR:-0}" -ge 150 ] && [ "$BAD_TRAFFIC" = 0 ]; then
    echo -e "$i\t$SEED\tOK\t$RUNDIR\ttrue=$TR false=$FA" | tee -a $LOG; FAILS=0
  else
    fail "label_agree true=${TR:-?} false=${FA:-?}, traffic loi=$BAD_TRAFFIC"; [ $FAILS -ge 3 ] && break
  fi
done
echo "===== XONG ====="; column -t -s $'\t' $LOG; echo "LOG=$LOG"
