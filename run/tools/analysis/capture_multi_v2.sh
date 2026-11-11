#!/bin/bash
# usage: capture_multi_v2.sh DURATION N:SST:IMSI:embb|urllc|mmtc ... [--seed S]
ROOT=$HOME/thesis_final_one; MON=$ROOT/flexric/build/examples/xApp/c/monitor; EXT=192.168.70.135
DUR=$1; shift; SPECS=(); SEED=$(date +%s)
while [ $# -gt 0 ]; do case $1 in --seed) SEED=$2; shift 2;; *) SPECS+=("$1"); shift;; esac; done
[ -n "$DUR" ] && [ ${#SPECS[@]} -gt 0 ] || { echo "usage: $0 DUR N:SST:IMSI:PROFILE ... [--seed S]"; exit 1; }
sudo -v || exit 1
[ "$(pgrep -c -x nr-uesoftmodem)" -eq $((2*${#SPECS[@]})) ] || { echo "so tien trinh UE khong khop: can $((2*${#SPECS[@]})), dang co $(pgrep -c -x nr-uesoftmodem)"; exit 1; }
RUN=$ROOT/run/data/runs/$(date +%Y%m%d_%H%M%S)_multi${#SPECS[@]}ue; mkdir -p "$RUN"
$ROOT/run/preflight.sh > "$RUN/preflight.txt" 2>&1
grep -q -E "^(AMF|SMF|UPF): 0" "$RUN/preflight.txt" && { echo "NRF thieu NF"; cat "$RUN/preflight.txt"; exit 1; }
python3 - "$SEED" "${SPECS[@]}" > "$RUN/plan.tsv" <<'PY'
import sys,random,os
seed=int(sys.argv[1])
planset=os.environ.get("PLANSET","v2")
for i,s in enumerate(sys.argv[2:]):
    n,sst,imsi,prof=s.split(":"); r=random.Random(seed+1000*i)
    if planset=="v2_strataB":
        # Tầng B: 6 run có URLLC rate 250-350 kbps, pkt 80-150B và mMTC rate 200-294 kbps
        if prof=="embb": rate,l,d=int(r.uniform(300,20000)),r.randint(500,1400),r.choice(["dl","dl","dl","ul","bidir"])
        elif prof=="urllc": rate,l,d=int(r.uniform(250,350)),r.randint(80,150),r.choice(["dl","ul","bidir"])
        elif prof=="mmtc": rate,l,d=int(r.uniform(200,294)),r.randint(20,200),r.choice(["ul","ul","ul","dl","bidir"])
        else: sys.exit("profile sai: "+prof)
    elif planset=="v2":
        # Tầng A: 12 run theo bộ sinh gốc của batch_20261031_135310
        if prof=="embb": rate,l,d=int(r.uniform(300,20000)),r.randint(500,1400),r.choice(["dl","dl","dl","ul","bidir"])
        elif prof=="urllc": rate,l,d=int(r.uniform(50,1500)),r.randint(64,400),r.choice(["dl","ul","bidir"])
        elif prof=="mmtc": rate,l,d=int(r.uniform(2,300)),r.randint(20,200),r.choice(["ul","ul","ul","dl","bidir"])
        else: sys.exit("profile sai: "+prof)
    else:
        if prof=="embb": rate,l,d=r.randint(2000,20000),r.randint(800,1400),"dl"
        elif prof=="urllc": rate,l,d=r.randint(100,1000),r.randint(64,300),"bidir"
        elif prof=="mmtc": rate,l,d=r.randint(2,40),r.randint(20,120),"ul"
        else: sys.exit("profile sai: "+prof)
    print(n,sst,imsi,prof,rate,l,d)
PY
[ -s "$RUN/plan.tsv" ] || { echo "plan loi"; exit 1; }
: > "$RUN/ue_ready.txt"
while read -r n sst imsi prof rate len dir; do
  ip=$(sudo ip netns exec ue$n ip -4 -o addr show dev oaitun_ue1 </dev/null | awk '{print $4}' | cut -d/ -f1)
  [ -n "$ip" ] || { echo "ue$n chua co IP"; exit 1; }
  echo "$n $ip $(cat $ROOT/run/logs/ue$n.start 2>/dev/null || echo 0)" >> "$RUN/ue_ready.txt"
  docker exec -d oai-ext-dn iperf3 -s -1 -p $((5200+n)) </dev/null
done < "$RUN/plan.tsv"
T0=$(date -u +%s); T=$((DUR+14)); cd "$MON"
SM_INTERVAL=10_ms timeout -s INT $T ./xapp_gmrp_rate -d "$RUN/" -n gmrp.db > "$RUN/gmrp.txt" 2>&1 &
for s in 1 2 3; do sleep 2; KPM_SST=$s timeout -s INT $T ./xapp_kpm_sst -d "$RUN/" -n kpm_sst$s.db > "$RUN/kpm_sst$s.txt" 2>&1 & done
sleep 8
TS=$(date -u +%s); PIDS=()
while read -r n sst imsi prof rate len dir; do
  opt="-u -b ${rate}K -l $len"; [ $dir = dl ] && opt="$opt -R"; [ $dir = bidir ] && opt="$opt --bidir"
  echo "UE$n: iperf3 $opt" | tee -a "$RUN/traffic_cmds.txt"
  sudo ip netns exec ue$n iperf3 -c $EXT -p $((5200+n)) --bind-dev oaitun_ue1 -t $DUR $opt > "$RUN/traffic_$n.txt" 2>&1 </dev/null &
  PIDS+=($!)
done < "$RUN/plan.tsv"
wait "${PIDS[@]}"; TE=$(date -u +%s)
wait; T1=$(date -u +%s)
python3 - "$RUN" "$SEED" $T0 $TS $TE $T1 <<'PY'
import sys,json
run,seed,t0,ts,te,t1=sys.argv[1:7]
ready={l.split()[0]:l.split() for l in open(run+"/ue_ready.txt")}
m=[]
for l in open(run+"/plan.tsv"):
    n,sst,imsi,prof,rate,pl,d=l.split()
    m.append({"ns":"ue"+n,"imsi":imsi,"sst":int(sst),"profile":prof,"ue_ip":ready[n][1],"ue_start_ts":int(ready[n][2]),
      "capture_start":int(t0),"capture_stop":int(t1),"traffic_start":int(ts),"traffic_stop":int(te),
      "params":{"rate_kbps":int(rate),"pkt_len":int(pl),"direction":d},"seed":int(seed)})
json.dump(m,open(run+"/manifest.json","w"),indent=1)
PY
N=${#SPECS[@]}
cp -L $ROOT/run/logs/gnb_latest.log "$RUN/gnb.log"
while read -r n rest; do cp "$(ls -t $ROOT/run/logs/ue${n}_*.log | head -1)" "$RUN/ue$n.log"; done < "$RUN/ue_ready.txt"
docker logs oai-smf 2>&1 | grep -E "QoS parameters: QFI 1, 5QI|UL F-TEID, TEID" | tail -$((2*N+2)) > "$RUN/smf_session.txt"
docker logs oai-amf 2>&1 | grep -o 'supi":"imsi-[0-9]*' | tail -$N > "$RUN/amf_supi.txt"
python3 - "$RUN" <<'PY'
import sqlite3,sys,os
d=sys.argv[1]
for f in ["gmrp.db","kpm_sst1.db","kpm_sst2.db","kpm_sst3.db"]:
    p=os.path.join(d,f)
    if not os.path.exists(p): print(f,"KHONG CO"); continue
    c=sqlite3.connect("file:"+p+"?mode=ro",uri=True); q=lambda s:c.execute(s).fetchall()
    try:
        if f=="gmrp.db": print(f,{t:q(f"select count(*) from {t}")[0][0] for t in ("MAC_UE","RLC_bearer","PDCP_bearer","GTP_NGUT")},"GTP",q("select distinct rnti,teidupf from GTP_NGUT"))
        else: print(f,q("select ue_id,ran_ue_id,count(*) from KPM_MeasRecord where ue_id!='(null)' group by ue_id,ran_ue_id"))
    except Exception as e: print(f,"LOI",e)
PY
echo "RUN=$RUN"; cat "$RUN/smf_session.txt" "$RUN/amf_supi.txt"
grep -n "Create UE context" "$RUN/gnb.log" | tail -$N
