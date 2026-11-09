#!/bin/bash
# usage: cl3_repeat.sh N   (moi lan: don, restart core, RIC, gNB, 3 UE, closed_loop_3ue.sh)
ROOT=$HOME/thesis_final_one; T=$ROOT/run/tools; N=${1:-3}
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
cleanup(){ sudo pkill -INT -f "[n]r-uesoftmodem"; sleep 6; sudo pkill -9 -f "[n]r-uesoftmodem"
  sudo pkill -INT -f "[n]r-softmodem"; pkill -INT -f "[n]earRT-RIC"; sleep 4
  sudo pkill -9 -f "[n]r-softmodem"; pkill -9 -f "[n]earRT-RIC"; }
trap 'cleanup; kill $KEEP 2>/dev/null' EXIT
for i in $(seq 1 $N); do
  echo "===== LAN $i/$N $(date +%T)"; cleanup
  ( cd $ROOT/cn5g && docker compose restart oai-amf oai-smf oai-upf >/dev/null 2>&1 ); sleep 30
  $ROOT/run/preflight.sh 2>&1 | grep -q -E "^(AMF|SMF|UPF): 0" && { echo "NRF thieu NF"; continue; }
  nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > /tmp/ric_cl3_$i.log 2>&1 &
  sleep 4; nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
  ok=0; for k in $(seq 1 60); do grep -q "E2 SETUP-REQUEST" /tmp/ric_cl3_$i.log && { ok=1; break; }; sleep 1; done
  [ $ok = 1 ] || { echo "gNB khong ket noi E2"; continue; }
  sleep 5
  $T/start_ue_ns.sh 1 3 001010000000005 && $T/start_ue_ns.sh 2 1 001010000000001 && $T/start_ue_ns.sh 3 2 001010000000003 || { echo "UE khong len"; continue; }
  sleep 20
  $T/closed_loop_3ue.sh 2>&1 | tee $ROOT/results/closedloop_3ue_$(date +%Y%m%d_%H%M)_r$i.out | grep -E "^---|du_doan|^ +[0-9]+ +[0-9]+ +[0-9]|ue[123]: |song|CHET|loi|dung"
done
echo "===== XONG"
