#!/bin/bash
# usage: closed_loop_auto.sh   (RIC, gNB, UE1 dang chay, ping thong)
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools; MON=$ROOT/flexric/build/examples/xApp/c/monitor
EXT=192.168.70.135; GNB=$ROOT/run/logs/gnb_latest.log; DUR=${DUR:-20}
D=/tmp/cl_auto_$(date +%H%M%S); mkdir -p $D
tp(){ docker exec oai-ext-dn pkill iperf3 2>/dev/null; docker exec -d oai-ext-dn iperf3 -s -1 -p 5201; sleep 1
  sudo ip netns exec ue1 iperf3 -c $EXT -p 5201 --bind-dev oaitun_ue1 -u -b ${2:-50M} -l 1200 -R -t $1 --connect-timeout 5000 2>&1 | grep -E "receiver|error" | cut -c1-110; }
sudo ip netns exec ue1 ping -c 2 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1 || { echo "UE1 khong ping duoc, dung"; exit 1; }
$T/closed_loop_cap.sh 2 >/dev/null
echo "--- 1. baseline (khong cap)"; tp 8
echo "--- 2. thu DB ngan + phan loai ($DUR s)"
( cd $MON && timeout -s INT $((DUR+10)) ./xapp_gmrp_rate -d "$D/" -n gmrp.db > $D/gmrp.txt 2>&1 ) &
XP=$!; sleep 6; tp $DUR 10M >/dev/null; sleep 2
pkill -INT -f "[x]app_gmrp_rate"; wait $XP 2>/dev/null
OUT=$(python3 $T/classify_db.py $D/gmrp.db $GNB 2>&1); RC=$?; echo "$OUT"
[ $RC -eq 0 ] || { echo "classify_db.py loi rc=$RC, khong gui cap"; exit 1; }
LABEL=$(echo "$OUT" | awk '$1 ~ /^[0-9]+$/ && $3 ~ /^[123]$/' | sort -k2 -n | tail -1 | awk '{print $3}')
[ -n "$LABEL" ] || { echo "khong co nhan hop le (chua_du?), khong gui cap"; exit 1; }
echo "--- 3. nhan UE = $LABEL -> ap dung quy tac"; $T/closed_loop_cap.sh $LABEL
echo "--- 4. do lai sau cap"; tp 8
$T/closed_loop_cap.sh 2 >/dev/null; sleep 2
echo "--- 5. khoi phuc"; sudo ip netns exec ue1 ping -c 2 -W 2 -I oaitun_ue1 $EXT | tail -1
echo "du lieu: $D"
