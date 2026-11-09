#!/bin/bash
# usage: capture.sh <sst 1|2|3> <imsi> <embb|urllc|mmtc> [seconds]
SST=$1; IMSI=$2; PROF=$3; DUR=${4:-60}
ROOT=$HOME/thesis_final_one; MON=$ROOT/flexric/build/examples/xApp/c/monitor; EXT=192.168.70.135
[ -n "$PROF" ] || { echo "usage: $0 sst imsi profile [sec]"; exit 1; }
RUN=$ROOT/run/data/runs/$(date +%Y%m%d_%H%M%S)_sst${SST}_${PROF}
mkdir -p "$RUN"
ip -br a | grep -q oaitun_ue1 || { echo "UE chua len"; exit 1; }
UEIP=$(ip -4 -o addr show oaitun_ue1 | awk '{print $4}' | cut -d/ -f1)
$ROOT/run/preflight.sh > "$RUN/preflight.txt" 2>&1
grep -q -E "^(AMF|SMF|UPF): 0" "$RUN/preflight.txt" && { echo "NRF thieu NF"; cat "$RUN/preflight.txt"; exit 1; }
if [ "$PROF" != mmtc ]; then
  docker exec oai-ext-dn iperf3 -v >/dev/null 2>&1 || { echo "ext-dn khong co iperf3"; exit 1; }
  docker exec -d oai-ext-dn iperf3 -s -1
  sleep 1
fi
T0=$(date -u +%s)
cd "$MON"
SM_INTERVAL=10_ms timeout -s INT $((DUR+12)) ./xapp_gmrp_rate -d "$RUN/" -n gmrp.db > "$RUN/gmrp.txt" 2>&1 &
for s in 1 2 3; do sleep 2; KPM_SST=$s timeout -s INT $((DUR+12)) ./xapp_kpm_sst -d "$RUN/" -n kpm_sst$s.db > "$RUN/kpm_sst$s.txt" 2>&1 & done
sleep 8
TS=$(date -u +%s)
case $PROF in
 embb)  iperf3 -c $EXT --bind-dev oaitun_ue1 -u -b 10M -l 1200 -R -t $DUR > "$RUN/traffic.txt" 2>&1 ;;
 urllc) iperf3 -c $EXT --bind-dev oaitun_ue1 --bidir -u -b 300K -l 100 -t $DUR > "$RUN/traffic.txt" 2>&1 ;;
 mmtc)  ping -I oaitun_ue1 -s 32 -i 1 -c $DUR $EXT > "$RUN/traffic.txt" 2>&1 ;;
esac
TE=$(date -u +%s)
wait
T1=$(date -u +%s)
cat > "$RUN/manifest.json" <<JSON
[{"imsi":"$IMSI","sst":$SST,"profile":"$PROF","ue_ip":"$UEIP","capture_start":$T0,"capture_stop":$T1,"traffic_start":$TS,"traffic_stop":$TE}]
JSON
cp -L $ROOT/run/logs/gnb_latest.log "$RUN/gnb.log"
docker logs oai-smf 2>&1 | grep -E "QoS parameters: QFI 1, 5QI|UL F-TEID, TEID|DL GTP F-TEID" | tail -3 > "$RUN/smf_session.txt"
docker logs oai-amf 2>&1 | grep -o 'supi":"imsi-[0-9]*' | tail -1 > "$RUN/amf_supi.txt"
python3 - "$RUN" <<'PY'
import sqlite3,sys,os
d=sys.argv[1]
for f in ["gmrp.db","kpm_sst1.db","kpm_sst2.db","kpm_sst3.db"]:
    p=os.path.join(d,f)
    if not os.path.exists(p): print(f,"KHONG CO"); continue
    c=sqlite3.connect("file:"+p+"?mode=ro",uri=True); q=lambda s:c.execute(s).fetchall()
    if f=="gmrp.db":
        print(f,{t:q(f"select count(*) from {t}")[0][0] for t in ("MAC_UE","RLC_bearer","PDCP_bearer","GTP_NGUT")})
    else:
        print(f,q("select ue_id,ran_ue_id,count(*) from KPM_MeasRecord where ue_id!='(null)' group by ue_id,ran_ue_id"))
PY
echo "RUN=$RUN"; tail -n 3 "$RUN/traffic.txt"; cat "$RUN/smf_session.txt" "$RUN/amf_supi.txt"
