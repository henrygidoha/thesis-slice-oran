#!/bin/bash
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools; MON=$ROOT/flexric/build/examples/xApp/c/monitor; SL=$ROOT/flexric/build/examples/xApp/c/slice
EXT=192.168.70.135; GNB=$ROOT/run/logs/gnb_latest.log; N=${N:-10}; FLOOR=${FLOOR:-15}; DUR=${DUR:-20}
SSTS=(1 1 2 2 3 3 1 1 2 3); CLS=(embb urllc mmtc embb urllc mmtc embb urllc mmtc embb)
D=$ROOT/results/cl10_runs/$(date +%H%M%S); mkdir -p $D
sudo -v || exit 1
ann(){ curl -s -m 3 -u admin:admin -X POST localhost:3000/api/annotations -H "Content-Type: application/json" -d "{\"dashboardUID\":\"flexric-live\",\"time\":$(date +%s%3N),\"text\":\"$1\"}" >/dev/null 2>&1; }
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
cleanup(){ pkill -INT -f "[x]app_live_rate"; sudo pkill -INT -f "[n]r-uesoftmodem"; sleep 6; sudo pkill -9 -f "[n]r-uesoftmodem"
  sudo pkill -INT -f "[n]r-softmodem"; pkill -INT -f "[n]earRT-RIC"; sleep 4
  sudo pkill -9 -f "[n]r-softmodem"; pkill -9 -f "[n]earRT-RIC"; pkill -9 -f "[x]app_live_rate"; }
trap 'cleanup; kill $KEEP 2>/dev/null' EXIT
pkill chrome 2>/dev/null; echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) chrome=$(pgrep -c chrome)"
cleanup; $T/restart_core.sh > $D/core.log 2>&1 || { echo "core khong san sang"; exit 1; }
nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > $D/ric.log 2>&1 &
sleep 4; nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
ok=0; for k in $(seq 1 60); do grep -q "E2 SETUP-REQUEST" $D/ric.log && { ok=1; break; }; sleep 1; done
[ $ok = 1 ] || { echo "gNB khong ket noi E2"; exit 1; }
rm -f $HOME/live_db/live.db*; ( cd $MON && nohup ./xapp_live_rate -d $HOME/live_db/ -n live.db > $D/live_xapp.log 2>&1 & )
sleep 5
for n in $(seq 1 $N); do
  $T/start_ue_ns.sh $n ${SSTS[$((n-1))]} $(printf "00101%010d" $n) 2>&1 | head -1 | grep -q "attach OK" || { echo "UE$n khong len, dung"; exit 1; }
done
sleep 20; python3 $T/mkdash.py >/dev/null 2>&1; echo "DASHBOARD san sang: bam F5 trang Grafana"; echo "RAM kha_dung=$(free -m | awk 'NR==2{print $7}') MB, load=$(cut -d' ' -f1 /proc/loadavg)"
send(){ ( cd $SL && env "$@" ./xapp_slice_cap >/dev/null 2>&1 ); sleep 2; }
meas(){ docker exec oai-ext-dn pkill iperf3 2>/dev/null
  for n in $(seq 1 $N); do docker exec -d oai-ext-dn iperf3 -s -1 -p $((5200+n)); done; sleep 1; P=()
  for n in $(seq 1 $N); do
    case ${CLS[$((n-1))]} in embb) o="-b ${EMBB:-8M} -l 1200 -R";; urllc) o="-b 300K -l 100 --bidir";; mmtc) o="-b 30K -l 80";; esac
    sudo ip netns exec ue$n iperf3 -c $EXT -p $((5200+n)) --bind-dev oaitun_ue1 -u -t $2 --connect-timeout 5000 $o > $D/${1}_t$n.txt 2>&1 & P+=($!)
  done; wait "${P[@]}"; }
send CAP1=100 CAP2=100 CAP3=100; echo "--- A baseline"; ann "A baseline"; meas A 8
echo "--- B cap slice1=$FLOOR% chua ASSOC"; ann "B cap slice1=$FLOOR% chua ASSOC"; send CAP1=$FLOOR CAP2=100 CAP3=100; meas B 8; send CAP1=100 CAP2=100 CAP3=100
echo "--- C thu DB $DUR s + phan loai"; ann "C thu DB $DUR s + phan loai"
CST=$(date +%s%6N); sleep 6; meas C $DUR; sleep 2
sqlite3 $HOME/live_db/live.db ".backup '$D/gmrp.db'"
for t in MAC_UE RLC_bearer PDCP_bearer GTP_NGUT; do sqlite3 $D/gmrp.db "delete from $t where tstamp < $CST" 2>/dev/null; done
python3 $T/classify_db.py $D/gmrp.db $GNB > $D/classify.txt 2>&1; echo "classify rc=$?"; cat $D/classify.txt
python3 - > $D/rnti.txt <<'PY'
import pandas as pd
d=pd.read_csv("/tmp/cls_gmrp.db/dataset_cls.csv")
for c,g in d.groupby("cu_ue_id"): print(int(c), int(g.rnti_dec.dropna().mode().iloc[0]))
PY
python3 $T/mkdash.py $D/rnti.txt >/dev/null 2>&1
echo "--- D ASSOC theo nhan + cap slice1=$FLOOR%"; ann "D ASSOC theo nhan + cap slice1=$FLOOR%"
awk '$1 ~ /^[0-9]+$/ && $3 ~ /^[123]$/ {print $1, $3}' $D/classify.txt | while read cu lab; do
  r=$(awk -v c=$cu '$1==c{print $2}' $D/rnti.txt); [ -n "$r" ] && send CAP1=$FLOOR CAP2=100 CAP3=100 ASSOC_RNTI=$r ASSOC_SLICE=$lab
done
meas D 8; send CAP1=100 CAP2=100 CAP3=100
for n in $(seq 1 $N); do sudo ip netns exec ue$n ping -c 2 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1 && echo -n "ue$n:song " || echo -n "ue$n:CHET "; done; echo
cp $GNB $D/gnb.log
python3 - $D $N <<'PY'
import re,sys,os
D,N=sys.argv[1],int(sys.argv[2]); SST=[1,1,2,2,3,3,1,1,2,3]; CLS=["embb","urllc","mmtc"]*4
T={"embb":1,"urllc":2,"mmtc":3}; pat=re.compile(r"([\d.]+)\s+([KMG]?)bits/sec.*receiver"); U={"K":1e-3,"M":1,"G":1e3,"":1e-6}
def tp(p,n):
    f=f"{D}/{p}_t{n}.txt"
    if not os.path.exists(f): return None
    L=[l for l in open(f) if "receiver" in l]; L=[l for l in L if "RX-C" in l] or L
    for l in L:
        m=pat.search(l)
        if m: return float(m.group(1))*U[m.group(2)]
pred={}
for l in open(D+"/classify.txt"):
    m=re.match(r"\s*(\d+)\s+(\d+)\s+(\S+)\s*$",l)
    if m: pred[int(m.group(1))]=m.group(3)
ok=0; print(f"{'ue':>3} {'tai':>6} {'SST':>3} {'dung':>4} {'doan':>7} | {'A':>8} {'B':>8} {'D':>8} (Mbps)")
for n in range(1,N+1):
    c=CLS[n-1]; p=pred.get(n,"-"); ok+=(p==str(T[c]))
    f=lambda x:"-" if x is None else f"{x:.3f}"
    print(f"{n:>3} {c:>6} {SST[n-1]:>3} {T[c]:>4} {p:>7} | {f(tp('A',n)):>8} {f(tp('B',n)):>8} {f(tp('D',n)):>8}")
print(f"phan loai dung {ok}/{N}")
PY
echo "du lieu: $D"
