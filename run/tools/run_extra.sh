#!/bin/bash
# Usage (terminal 2, sandbox.sh 4 dang chay o terminal 1):
#   run_extra.sh capacity   # dung luong cell: 1 UE / 2 UE / 1 UE + cap 15
#   run_extra.sh s4         # S4 lap lai, thu tu ngau nhien, 8 luot moi dieu kien
ROOT=$HOME/thesis_final_one
source $ROOT/run/tools/sb.sh
MODE=${1:?dung: run_extra.sh capacity|s4}
REPS=${REPS:-8}
O=$ROOT/results/extra_${MODE}_$(date +%m%d_%H%M%S); mkdir -p "$O"
pgrep -f "[n]r-softmodem" >/dev/null || { echo "gNB chua chay (mo sandbox.sh 4 truoc)"; exit 1; }
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
trap 'cap 100 100 100 >/dev/null; kill $KEEP 2>/dev/null' EXIT
for c in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do echo performance | sudo tee "$c" >/dev/null 2>&1 || true; done
{ echo "mode=$MODE reps=$REPS"; echo "start=$(date --iso-8601=seconds)"
  echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) chrome=$(pgrep -c chrome)"
  echo "ue_namespaces=$(ip netns list | tr '\n' ' ')"; } | tee "$O/cond.txt"

wait_done(){ for w in $(seq 1 60); do pgrep -f "iperf3 -c $EXT" >/dev/null || break; sleep 1; done; sleep 3; }

run_phase(){ local id=$1 cond=$2 t0
  rm -f /tmp/sb_ue*.txt
  docker exec oai-ext-dn pkill -9 iperf3 >/dev/null 2>&1 || true
  sudo pkill -9 iperf3 >/dev/null 2>&1 || true; sleep 1
  case $cond in C|U1c) cap 15 100 100 >/dev/null;; *) cap 100 100 100 >/dev/null;; esac
  t0=$(date +%T)
  case $MODE:$cond in
    s4:A)  ld 3 urllc 35 >/dev/null; ld 4 mmtc 35 >/dev/null;;
    s4:B|s4:C) ld 1 embb 35 50M >/dev/null; ld 2 embb 35 50M >/dev/null; ld 3 urllc 35 >/dev/null; ld 4 mmtc 35 >/dev/null;;
    capacity:U1|capacity:U1c) ld 1 embb 35 150M >/dev/null;;
    capacity:U2) ld 1 embb 35 150M >/dev/null; ld 2 embb 35 150M >/dev/null;;
  esac
  if [ $MODE = s4 ]; then
    sleep 8
    sudo ip netns exec ue3 ping -c 100 -i 0.2 -I oaitun_ue1 $EXT > "$O/${id}_${cond}_ping.txt" 2>&1
  fi
  wait_done
  for f in /tmp/sb_ue*.txt; do [ -e "$f" ] && cp "$f" "$O/${id}_${cond}_$(basename $f)"; done
  case $MODE:$cond in s4:A|capacity:U1|capacity:U1c) exp=$([ $MODE = s4 ] && echo 2 || echo 1);; s4:*) exp=4;; *) exp=2;; esac
  got=$(ls "$O/${id}_${cond}_sb_ue"*.txt 2>/dev/null | wc -l)
  [ "$got" -ge "$exp" ] || echo "!! CANH BAO $id $cond: chi copy duoc $got/$exp file sb_ue*"
  echo "$id $cond $t0 $(date +%T)" >> "$O/phases.txt"
  echo "$id $cond $t0 -> $(date +%T)"
}

if [ $MODE = s4 ]; then CONDS="A B C"; WARM=B; else CONDS="U1 U2 U1c"; WARM=U1; fi
SEQ=$(for c in $CONDS; do for i in $(seq 1 $REPS); do echo $c; done; done | shuf)
echo "thu tu: W0($WARM,bo) $(echo $SEQ | tr ' ' ',')" | tee -a "$O/cond.txt"
run_phase W0 $WARM
i=0; for c in $SEQ; do i=$((i+1)); run_phase $(printf "R%02d" $i) $c; done

echo "end=$(date --iso-8601=seconds) governor_end=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) chrome_end=$(pgrep -c chrome)" >> "$O/cond.txt"
G=$(ls -t $ROOT/run/logs/gnb_*.log 2>/dev/null | head -1)
[ -n "$G" ] && { echo "gnb_log=$G" >> "$O/cond.txt"; grep SLICE_ENFORCE "$G" > "$O/slice_enforce.log"; }
python3 "$(dirname "$0")/summarize_extra.py" "$O" | tee "$O/summary.txt"
echo "=== XONG: $O ==="
