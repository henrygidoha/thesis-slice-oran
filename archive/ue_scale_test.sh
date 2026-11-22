#!/bin/bash
# usage: ue_scale_test.sh N   (bat UE 1..N tuan tu, do RAM, dung o UE dau tien loi)
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools; N=${1:-6}
SSTS=(1 1 2 2 3 3 1 1 2 3)
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
cleanup(){ sudo pkill -INT -f "[n]r-uesoftmodem"; sleep 6; sudo pkill -9 -f "[n]r-uesoftmodem"
  sudo pkill -INT -f "[n]r-softmodem"; pkill -INT -f "[n]earRT-RIC"; sleep 4
  sudo pkill -9 -f "[n]r-softmodem"; pkill -9 -f "[n]earRT-RIC"; }
trap 'cleanup; kill $KEEP 2>/dev/null' EXIT
echo "governor: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor)"; echo "chrome: $(pgrep -c chrome)"
cleanup; $T/restart_core.sh > /tmp/core_scale.log 2>&1 || { echo "core khong san sang"; tail -3 /tmp/core_scale.log; exit 1; }
nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > /tmp/ric_scale.log 2>&1 &
sleep 4; nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
ok=0; for k in $(seq 1 60); do grep -q "E2 SETUP-REQUEST" /tmp/ric_scale.log && { ok=1; break; }; sleep 1; done
[ $ok = 1 ] || { echo "gNB khong ket noi E2"; exit 1; }
sleep 5; echo "RAM truoc UE: $(free -m | awk 'NR==2{print "dung="$3" MB, kha_dung="$7" MB"}')"
for n in $(seq 1 $N); do
  imsi=$(printf "00101%010d" $n); sst=${SSTS[$((n-1))]}
  if $T/start_ue_ns.sh $n $sst $imsi 2>&1 | head -1 | grep -q "attach OK"; then st=OK; else st=LOI; fi
  sleep 5
  echo "UE$n sst=$sst imsi=$imsi $st | UE tien trinh=$(pgrep -c -x nr-uesoftmodem) RSS_UE=$(ps -eo rss,cmd | awk '/[n]r-uesoftmodem/{s+=$1} END{printf "%d MB",s/1024}') | $(free -m | awk 'NR==2{print "dung="$3" MB, kha_dung="$7" MB"}') | load=$(cut -d' ' -f1 /proc/loadavg)"
  [ $st = OK ] || { echo "DUNG o UE$n"; break; }
done
