#!/bin/bash
# usage: start_ue_ns.sh N SST IMSI
N=$1; SST=$2; IMSI=$3
[ -n "$IMSI" ] || { echo "usage: $0 N SST IMSI"; exit 1; }
ROOT=$HOME/thesis_final_one; OAI=$ROOT/openairinterface5g; LOG=$ROOT/run/logs
mkdir -p $LOG
sudo ip netns list | grep -qw "ue$N" || { echo "chua co namespace ue$N: cd $OAI && sudo ./tools/scripts/multi-ue.sh -c$N"; exit 1; }
date -u +%s > $LOG/ue$N.start
UELOG=$LOG/ue${N}_$(date +%Y%m%d_%H%M%S).log
cd $OAI/build || exit 1
sudo ip netns exec ue$N ./nr-uesoftmodem -O $ROOT/run/ue_base.conf -r 106 --numerology 1 --band 78 -C 3619200000 --rfsim --uicc0.imsi $IMSI "--uicc0.pdu_sessions.[0].nssai_sst" $SST "--rfsimulator.[0].serveraddr" 10.$((200+N)).1.100 > $UELOG 2>&1 &
for i in $(seq 1 25); do
  ip=$(sudo ip netns exec ue$N ip -4 -o addr show dev oaitun_ue1 2>/dev/null | awk '{print $4}' | cut -d/ -f1)
  [ -n "$ip" ] && { echo "UE$N attach OK ip=$ip log=$UELOG"; exit 0; }
  sleep 1
done
echo "UE$N khong len IP sau 60s, xem $UELOG"; tail -15 $UELOG; exit 1
