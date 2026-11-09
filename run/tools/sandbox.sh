#!/bin/bash
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools; MON=$ROOT/flexric/build/examples/xApp/c/monitor
N=${1:-3}; SSTS=(1 1 2 2 3 3 1 1 2 3); D=$ROOT/results/sandbox/$(date +%H%M%S); mkdir -p $D
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
cleanup(){ pkill -INT -f "[x]app_live_rate"; docker exec oai-ext-dn pkill iperf3 2>/dev/null
  sudo pkill -INT -f "[n]r-uesoftmodem"; sleep 6; sudo pkill -9 -f "[n]r-uesoftmodem"
  sudo pkill -INT -f "[n]r-softmodem"; pkill -INT -f "[n]earRT-RIC"; sleep 4
  sudo pkill -9 -f "[n]r-softmodem"; pkill -9 -f "[n]earRT-RIC"; pkill -9 -f "[x]app_live_rate"; }
trap 'cleanup; kill $KEEP 2>/dev/null' EXIT
echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)"
cleanup; $T/restart_core.sh > $D/core.log 2>&1 || { echo "core khong san sang"; exit 1; }
nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > $D/ric.log 2>&1 &
sleep 4; nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
ok=0; for k in $(seq 1 60); do grep -q "E2 SETUP-REQUEST" $D/ric.log && { ok=1; break; }; sleep 1; done
[ $ok = 1 ] || { echo "gNB khong ket noi E2"; exit 1; }
sleep 5
for n in $(seq 1 $N); do
  $T/start_ue_ns.sh $n ${SSTS[$((n-1))]} $(printf "00101%010d" $n) 2>&1 | head -1 | grep -q "attach OK" || { echo "UE$n khong len"; exit 1; }
done
rm -f $HOME/live_db/live.db* $HOME/live_db/rnti.txt
( cd $MON && nohup ./xapp_live_rate -d $HOME/live_db/ -n live.db > $D/live_xapp.log 2>&1 & )
sleep 5; python3 $T/mkdash.py >/dev/null 2>&1
echo "SAN SANG: $N UE (SST: ${SSTS[@]:0:$N}). Mo terminal khac: source $T/sb.sh"
read -p "Nhan Enter de dung tat ca... " _
