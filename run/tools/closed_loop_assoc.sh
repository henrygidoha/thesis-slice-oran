#!/bin/bash
ROOT=$HOME/thesis_final_one; MON=$ROOT/flexric/build/examples/xApp/c/monitor; SL=$ROOT/flexric/build/examples/xApp/c/slice
T=$ROOT/run/tools; EXT=192.168.70.135; GNB=$ROOT/run/logs/gnb_latest.log; DUR=${DUR:-20}; FLOOR=${FLOOR:-15}
D=/tmp/cl_assoc_$(date +%H%M%S); mkdir -p $D
tp(){ docker exec oai-ext-dn pkill iperf3 2>/dev/null; docker exec -d oai-ext-dn iperf3 -s -1 -p 5201; sleep 1
  sudo ip netns exec ue1 iperf3 -c $EXT -p 5201 --bind-dev oaitun_ue1 -u -b ${2:-50M} -l 1200 -R -t $1 --connect-timeout 5000 2>&1 | grep -E "receiver|error" | cut -c1-110; }
enf(){ grep SLICE_ENFORCE $GNB | tail -9 | awk '{match($0,/used=\[[0-9,]+\]/); s=substr($0,RSTART+6,RLENGTH-7); split(s,a,","); t=a[1]+a[2]+a[3]; if(t>=m){m=t;l=$0}} END{print substr(l,index(l,"[SLICE"))}'; }
send(){ ( cd $SL && env "$@" ./xapp_slice_cap >/dev/null 2>&1 ); sleep 2; }
ping1(){ sudo ip netns exec ue1 ping -c 2 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1; }
ping1 || { echo "UE1 khong ping duoc, dung"; exit 1; }
send CAP1=100 CAP2=100 CAP3=100
echo "--- A. baseline"; tp 8; enf
echo "--- B. doi chung: cap slice1=$FLOOR% nhung CHUA ASSOC"
send CAP1=$FLOOR CAP2=100 CAP3=100; tp 8; enf
send CAP1=100 CAP2=100 CAP3=100
echo "--- C. thu DB ($DUR s, tai kieu eMBB) + phan loai"
( cd $MON && timeout -s INT $((DUR+10)) ./xapp_gmrp_rate -d "$D/" -n gmrp.db > $D/gmrp.txt 2>&1 ) &
XP=$!; sleep 6; tp $DUR 10M >/dev/null; sleep 2
pkill -INT -f "[x]app_gmrp_rate"; wait $XP 2>/dev/null
OUT=$(python3 $T/classify_db.py $D/gmrp.db $GNB 2>&1); RC=$?; echo "$OUT"
[ $RC -eq 0 ] || { echo "classify_db.py loi rc=$RC"; exit 1; }
LINE=$(echo "$OUT" | awk '$1 ~ /^[0-9]+$/ && $3 ~ /^[123]$/' | sort -k2 -n | tail -1)
CU=$(echo $LINE | awk '{print $1}'); LABEL=$(echo $LINE | awk '{print $3}')
[ -n "$LABEL" ] || { echo "khong co nhan hop le"; exit 1; }
RNTI=$(python3 - "$CU" <<'PY'
import sys,pandas as pd
d=pd.read_csv("/tmp/cls_gmrp.db/dataset_cls.csv"); d=d[d.cu_ue_id==int(sys.argv[1])]
print(int(d.rnti_dec.dropna().mode().iloc[0]))
PY
)
echo "--- D. nhan=$LABEL cu_ue_id=$CU rnti=$RNTI -> ASSOC + cap slice1=$FLOOR%"
send CAP1=$FLOOR CAP2=100 CAP3=100 ASSOC_RNTI=$RNTI ASSOC_SLICE=$LABEL
grep CLOSEDLOOP-SLICE $GNB | tail -2 | cut -c1-150
tp 8; enf
send CAP1=100 CAP2=100 CAP3=100
echo "--- E. khoi phuc"; ping1 && echo "UE song" || echo "UE CHET"
echo "du lieu: $D"
