#!/bin/bash
ROOT=$HOME/thesis_final_one; MON=$ROOT/flexric/build/examples/xApp/c/monitor; SL=$ROOT/flexric/build/examples/xApp/c/slice
T=$ROOT/run/tools; EXT=192.168.70.135; GNB=$ROOT/run/logs/gnb_latest.log; DUR=${DUR:-20}; FLOOR=${FLOOR:-15}
D=/tmp/cl3_$(date +%H%M%S); mkdir -p $D
send(){ ( cd $SL && env "$@" ./xapp_slice_cap >/dev/null 2>&1 ); sleep 2; }
meas(){ # $1=thoi gian
  docker exec oai-ext-dn pkill iperf3 2>/dev/null
  for n in 1 2 3; do docker exec -d oai-ext-dn iperf3 -s -1 -p 520$n; done; sleep 1
  P=()
  sudo ip netns exec ue1 iperf3 -c $EXT -p 5201 --bind-dev oaitun_ue1 -u -b ${R1:-50M} -l ${L1:-1200} -R -t $1 > $D/t1.txt 2>&1 & P+=($!)
  sudo ip netns exec ue2 iperf3 -c $EXT -p 5202 --bind-dev oaitun_ue1 -u -b ${R2:-700K} -l ${L2:-150} --bidir -t $1 > $D/t2.txt 2>&1 & P+=($!)
  sudo ip netns exec ue3 iperf3 -c $EXT -p 5203 --bind-dev oaitun_ue1 -u -b ${R3:-60K} -l ${L3:-100} -t $1 > $D/t3.txt 2>&1 & P+=($!)
  wait "${P[@]}"; for n in 1 2 3; do cp $D/t$n.txt $D/${PH:-X}_t$n.txt; done
}
show(){ for n in 1 2 3; do echo -n "  ue$n: "; grep receiver $D/t$n.txt | cut -c1-95 | tr '\n' ' '; echo; done
  grep SLICE_ENFORCE $GNB | tail -3 | cut -c1-120; }
for n in 1 2 3; do sudo ip netns exec ue$n ping -c 2 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1 || { echo "ue$n khong ping duoc, dung"; exit 1; }; done
send CAP1=100 CAP2=100 CAP3=100
PH=A; echo "--- A. baseline (khong cap)"; meas 8; show
PH=B; echo "--- B. doi chung: cap slice1=$FLOOR% CHUA ASSOC"; send CAP1=$FLOOR CAP2=100 CAP3=100; meas 8; show
send CAP1=100 CAP2=100 CAP3=100
echo "--- C. thu DB ($DUR s) + phan loai 3 UE"
( cd $MON && timeout -s INT $((DUR+12)) ./xapp_gmrp_rate -d "$D/" -n gmrp.db > $D/gmrp.txt 2>&1 ) & XP=$!
sleep 6; PH=C; meas $DUR; pkill -INT -f "[x]app_gmrp_rate"; wait $XP 2>/dev/null
OUT=$(python3 $T/classify_db.py $D/gmrp.db $GNB 2>&1); RC=$?; echo "$OUT"; echo "$OUT" > $D/classify.txt
[ $RC -eq 0 ] || { echo "classify_db.py loi rc=$RC"; exit 1; }
python3 - > $D/rnti.txt <<'PY'
import pandas as pd
d=pd.read_csv("/tmp/cls_gmrp.db/dataset_cls.csv")
for c,g in d.groupby("cu_ue_id"): print(int(c), int(g.rnti_dec.dropna().mode().iloc[0]))
PY
echo "--- D. ASSOC theo nhan + cap slice1=$FLOOR%"
echo "$OUT" | awk '$1 ~ /^[0-9]+$/ && $3 ~ /^[123]$/ {print $1, $3}' | while read cu lab; do
  r=$(awk -v c=$cu '$1==c{print $2}' $D/rnti.txt); [ -n "$r" ] || continue
  echo "  cu_ue_id=$cu nhan=$lab rnti=$r"; send CAP1=$FLOOR CAP2=100 CAP3=100 ASSOC_RNTI=$r ASSOC_SLICE=$lab
done
grep CLOSEDLOOP-SLICE $GNB | grep ASSOC | tail -3 | cut -c1-140
PH=D; meas 8; show
send CAP1=100 CAP2=100 CAP3=100
echo "--- E. khoi phuc"; for n in 1 2 3; do sudo ip netns exec ue$n ping -c 2 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1 && echo "ue$n song" || echo "ue$n CHET"; done
mkdir -p $ROOT/results/${OUTSUB:-cl3_runs}; cp -r $D $ROOT/results/${OUTSUB:-cl3_runs}/; cp $GNB $ROOT/results/${OUTSUB:-cl3_runs}/$(basename $D)/gnb.log
echo "R1=${R1:-50M}/${L1:-1200} R2=${R2:-700K}/${L2:-150} R3=${R3:-60K}/${L3:-100}" > $ROOT/results/${OUTSUB:-cl3_runs}/$(basename $D)/load.txt
echo "du lieu: $D"
