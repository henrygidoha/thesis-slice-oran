#!/bin/bash
# PHA 3 - Comparison experiment across 5 branches (B0, B1, B2, B3, B4), 4 states (S1..S4), 5 blocks
# Seeds: 7100..7199 (100 phases total, randomized within each block rep=1..5)
# Usage:
#   bash run/tools/ra_compare.sh <results/ra_sweep_dir>
set -u

ROOT=$HOME/thesis_final_one
T=$ROOT/run/tools
MON=$ROOT/flexric/build/examples/xApp/c/monitor
SL=$ROOT/flexric/build/examples/xApp/c/slice
EXT=192.168.70.135
GNB=$ROOT/run/logs/gnb_latest.log
SWEEP_DIR=${1:?Usage: ra_compare.sh <results/ra_sweep_dir>}
RULE_JSON="$SWEEP_DIR/locked_rule.json"

[ -f "$RULE_JSON" ] || { echo "ERROR: $RULE_JSON chua ton tai (chay Pha 2 truoc)"; exit 1; }
[ -f "$ROOT/docs/PREREG_ra.md" ] || { echo "ERROR: docs/PREREG_ra.md chua ton tai"; exit 1; }

KEEP_STACK=${KEEP_STACK:-1}
DUR=${DUR:-35}
CLS_DUR=${CLS_DUR:-4}
REPS=${REPS:-5}

TS=$(date +%Y%m%d_%H%M%S)
O=$ROOT/results/ra_compare_$TS
mkdir -p "$O"
cp "$RULE_JSON" "$O/locked_rule.json"
cp "$ROOT/docs/PREREG_ra.md" "$O/PREREG_ra.md"

sudo -n true || exit 1
sudo prlimit --rttime=unlimited:unlimited --pid $$ || true
( while true; do sudo -n true; sleep 50; done ) & KEEP_SUDO=$!

cleanup_all() {
  pkill -INT -f "[x]app_gmrp_rate" 2>/dev/null || true
  docker exec oai-ext-dn pkill -9 iperf3 >/dev/null 2>&1 || true
  sudo pkill -9 iperf3 >/dev/null 2>&1 || true
  if [ "$KEEP_STACK" != "1" ]; then
    sudo pkill -INT -f "[n]r-uesoftmodem" 2>/dev/null || true
    sleep 4
    sudo pkill -9 -f "[n]r-uesoftmodem" 2>/dev/null || true
    sudo pkill -INT -f "[n]r-softmodem" 2>/dev/null || true
    pkill -INT -f "[n]earRT-RIC" 2>/dev/null || true
    sleep 3
    sudo pkill -9 -f "[n]r-softmodem" 2>/dev/null || true
    pkill -9 -f "[n]earRT-RIC" 2>/dev/null || true
  fi
  kill $KEEP_SUDO 2>/dev/null || true
}
trap 'cleanup_all' EXIT

for c in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
  echo performance | sudo tee "$c" >/dev/null 2>&1 || true
done

check_machine_cond() {
  local tag=$1
  local bad_gov
  bad_gov=$(cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | grep -v "^performance$" | wc -l)
  local chrome_cnt
  chrome_cnt=$(pgrep -xc chrome || true)
  local mem_kb
  mem_kb=$(awk '/MemAvailable:/ {print $2}' /proc/meminfo)
  local ts_now
  ts_now=$(date --iso-8601=seconds)
  echo "$tag,$ts_now,$bad_gov,$chrome_cnt,$mem_kb" >> "$O/conditions.csv"
  if [ "$bad_gov" -ne 0 ]; then
    echo "VI PHAM DIEU KIEN [$tag]: bad_governor_cores=$bad_gov" | tee -a "$O/cond.txt"
    exit 1
  fi
  if [ "$chrome_cnt" -ne 0 ]; then
    echo "VI PHAM DIEU KIEN [$tag]: chrome=$chrome_cnt" | tee -a "$O/cond.txt"
    exit 1
  fi
  local min_kb=${2:-4194304}
  if [ "$mem_kb" -lt "$min_kb" ]; then
    echo "VI PHAM DIEU KIEN [$tag]: MemAvailable=${mem_kb}kB < ${min_kb}kB" | tee -a "$O/cond.txt"
    exit 1
  fi
}

echo "tag,timestamp,bad_gov_cores,chrome_procs,mem_avail_kb" > "$O/conditions.csv"

for n in 1 2 3 4; do
  ip netns list | grep -qw "ue$n" || { echo "VI PHAM: thieu namespace ue$n"; exit 1; }
done

stack_healthy() {
  pgrep -f "[n]earRT-RIC" >/dev/null || return 1
  pgrep -f "[n]r-softmodem" >/dev/null || return 1
  for n in 1 2 3 4; do
    sudo ip netns exec ue$n ping -c 1 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1 || return 1
  done
  return 0
}

SSTS=(1 1 2 2)

bring_up_stack() {
  check_machine_cond "PRE_STACK" 6291456
  echo ">>> Bringing up RIC + gNB + 4 UEs (SSTS: ${SSTS[*]}) ..."
  sudo pkill -INT -f "[n]r-uesoftmodem" 2>/dev/null || true
  sleep 4
  sudo pkill -9 -f "[n]r-uesoftmodem" 2>/dev/null || true
  sudo pkill -INT -f "[n]r-softmodem" 2>/dev/null || true
  pkill -INT -f "[n]earRT-RIC" 2>/dev/null || true
  sleep 3
  sudo pkill -9 -f "[n]r-softmodem" 2>/dev/null || true
  pkill -9 -f "[n]earRT-RIC" 2>/dev/null || true

  if $ROOT/run/preflight.sh 2>&1 | grep -q -E "^(AMF|SMF|UPF|UDM|UDR|AUSF): 0"; then
    $T/restart_core.sh > "$O/core.log" 2>&1 || { echo "core khong san sang"; exit 1; }
  fi

  nohup stdbuf -oL -eL $ROOT/run/start_ric.sh > "$O/ric.log" 2>&1 &
  sleep 4
  nohup $ROOT/run/start_gnb.sh > /dev/null 2>&1 &
  local ok=0
  for k in $(seq 1 60); do
    grep -q "E2 SETUP-REQUEST" "$O/ric.log" 2>/dev/null && { ok=1; break; }
    sleep 1
  done
  [ "$ok" = "1" ] || { echo "gNB khong ket noi E2"; exit 1; }
  sleep 5

  for n in 1 2 3 4; do
    local sst=${SSTS[$((n-1))]}
    local imsi
    imsi=$(printf "00101%010d" $n)
    $T/start_ue_ns.sh $n $sst $imsi > "$O/ue${n}_attach.log" 2>&1
    grep -q "attach OK" "$O/ue${n}_attach.log" || { echo "UE$n khong attach OK"; cat "$O/ue${n}_attach.log"; exit 1; }
    sleep 2
  done
  sleep 8
  for n in 1 2 3 4; do
    sudo ip netns exec ue$n ping -c 2 -W 2 -I oaitun_ue1 $EXT >/dev/null 2>&1 || { echo "UE$n khong ping duoc $EXT"; exit 1; }
  done
  echo ">>> Stack SAN SANG: 4 UEs attached & pingable."
}

if stack_healthy; then
  echo ">>> Reusing running healthy stack (RIC + gNB + 4 UEs)."
  check_machine_cond "INIT_REUSE" 2621440
else
  bring_up_stack
  check_machine_cond "POST_STACK" 2621440
fi

python3 - "$GNB" "$O/rnti_map.txt" <<'PY'
import re, sys
gnb_log, out_path = sys.argv[1], sys.argv[2]
rx = re.compile(r"Create UE context: CU UE ID (\d+) DU UE ID (\d+) \(rnti: ([0-9a-fA-F]+)")
seen = set()
entries = []
with open(gnb_log, "r", encoding="utf-8", errors="ignore") as f:
    for line in f:
        m = rx.search(line)
        if m:
            cid = int(m.group(1))
            rnti = int(m.group(3), 16)
            if cid not in seen:
                seen.add(cid)
                entries.append((cid, rnti))
if len(entries) < 4:
    print(f"ERROR: only found {len(entries)} UE contexts in {gnb_log}", file=sys.stderr)
    sys.exit(1)
entries = entries[:4]
with open(out_path, "w", encoding="utf-8") as out:
    for idx, (cid, rnti) in enumerate(entries, start=1):
        out.write(f"{idx} {cid} {rnti} 0x{rnti:04x}\n")
PY
[ $? -eq 0 ] || { echo "Khong trich xuat duoc RNTI map tu $GNB"; exit 1; }
cat "$O/rnti_map.txt" | tee -a "$O/cond.txt"

declare -A UE_RNTI
declare -A UE_CUID
while read -r u_idx cid r_dec r_hex; do
  UE_RNTI[$u_idx]=$r_dec
  UE_CUID[$u_idx]=$cid
done < "$O/rnti_map.txt"

# Generate 100-phase block-randomized schedule with seeds 7100..7199
python3 - "$O/manifest.csv" "$O/manifest.json" "$REPS" <<'PY'
import csv, json, random, sys
csv_path, json_path, reps = sys.argv[1], sys.argv[2], int(sys.argv[3])
states = ["S1", "S2", "S3", "S4"]
branches = ["B0", "B1", "B2", "B3", "B4"]
manifest = []
idx = 0
for blk in range(1, reps + 1):
    block_items = [(s, b) for s in states for b in branches]
    rng = random.Random(7100 + blk)
    rng.shuffle(block_items)
    for s, b in block_items:
        seed = 7100 + idx
        idx += 1
        pid = f"C{idx:03d}"
        manifest.append({
            "phase_id": pid,
            "seed": seed,
            "block": blk,
            "state": s,
            "branch": b,
        })
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["phase_id", "seed", "block", "state", "branch"], lineterminator="\n")
    w.writeheader()
    w.writerows(manifest)
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
PY

{
  echo "out_dir=$O"
  echo "sweep_dir=$SWEEP_DIR"
  echo "dur=$DUR cls_dur=$CLS_DUR reps=$REPS"
  echo "start=$(date --iso-8601=seconds)"
  echo "gnb_log=$(readlink -f "$GNB")"
} >> "$O/cond.txt"

echo "phase_id,seed,block,state,branch,cap1_applied,y1_true,y2_true,y3_true,y4_true,y1_hat,y2_hat,y3_hat,y4_hat,n1_true,n2_true,n3_true,n1_hat,n2_hat,n3_hat,nhat_correct,t0,t1,t0_epoch,t1_epoch" > "$O/phases.csv"

declare -A CUR_SLICE
CUR_SLICE[1]=0
CUR_SLICE[2]=0
CUR_SLICE[3]=0
CUR_SLICE[4]=0

start_ue_load_dur() {
  local out_prefix=$1 u=$2 role=$3 d=$4
  local opts
  case $role in
    embb)  opts="-b 50M -l 1200 -R --forceflush" ;;
    urllc) opts="-b 300K -l 100 --bidir" ;;
    mmtc)  opts="-b 30K -l 80" ;;
  esac
  sudo ip netns exec ue$u iperf3 -c $EXT -p $((5200+u)) --bind-dev oaitun_ue1 -u -t $d -i 1 --connect-timeout 15000 $opts > "${out_prefix}_ue${u}.txt" 2>&1 &
  PIDS+=($!)
}

launch_state_traffic() {
  local prefix=$1 state=$2 d=$3
  docker exec oai-ext-dn pkill -9 -x iperf3 >/dev/null 2>&1 || true
  sudo pkill -9 -x iperf3 >/dev/null 2>&1 || true
  sleep 0.5
  # Ensure DL RLC buffer for all 4 UEs is drained before starting iperf3 TCP handshake
  for u in 1 2 3 4; do
    for try in $(seq 1 15); do
      sudo ip netns exec ue$u ping -c 1 -W 1 -I oaitun_ue1 $EXT >/dev/null 2>&1 && break
      sleep 0.5
    done
  done
  for u in 1 2 3 4; do
    docker exec -d oai-ext-dn iperf3 -s -1 -p $((5200+u)) >/dev/null 2>&1
  done
  sleep 1
  PIDS=()
  case $state in
    S1)
      start_ue_load_dur "$prefix" 1 mmtc "$d"
      start_ue_load_dur "$prefix" 2 mmtc "$d"
      start_ue_load_dur "$prefix" 3 urllc "$d"
      start_ue_load_dur "$prefix" 4 embb "$d"
      ;;
    S2)
      start_ue_load_dur "$prefix" 1 embb "$d"
      start_ue_load_dur "$prefix" 2 mmtc "$d"
      start_ue_load_dur "$prefix" 3 urllc "$d"
      start_ue_load_dur "$prefix" 4 embb "$d"
      ;;
    S3)
      start_ue_load_dur "$prefix" 1 embb "$d"
      start_ue_load_dur "$prefix" 2 embb "$d"
      start_ue_load_dur "$prefix" 3 urllc "$d"
      start_ue_load_dur "$prefix" 4 embb "$d"
      ;;
    S4)
      start_ue_load_dur "$prefix" 1 embb "$d"
      start_ue_load_dur "$prefix" 2 embb "$d"
      start_ue_load_dur "$prefix" 3 mmtc "$d"
      start_ue_load_dur "$prefix" 4 mmtc "$d"
      ;;
  esac
}

stop_traffic() {
  for w in $(seq 1 10); do
    pgrep -x iperf3 >/dev/null || break
    sleep 1
  done
  docker exec oai-ext-dn pkill -9 -x iperf3 >/dev/null 2>&1 || true
  if pgrep -x iperf3 >/dev/null; then
    sudo pkill -INT -x iperf3 >/dev/null 2>&1 || true
    sleep 1
    sudo pkill -9 -x iperf3 >/dev/null 2>&1 || true
  fi
  wait "${PIDS[@]}" 2>/dev/null || true
  sleep 2
}

run_compare_phase() {
  local pid=$1 seed=$2 blk=$3 state=$4 branch=$5
  check_machine_cond "${pid}_START" 2621440

  declare -A YTRUE
  local n1_t n2_t n3_t
  case $state in
    S1) YTRUE[1]=3; YTRUE[2]=3; YTRUE[3]=2; YTRUE[4]=1; n1_t=1; n2_t=1; n3_t=2 ;;
    S2) YTRUE[1]=1; YTRUE[2]=3; YTRUE[3]=2; YTRUE[4]=1; n1_t=2; n2_t=1; n3_t=1 ;;
    S3) YTRUE[1]=1; YTRUE[2]=1; YTRUE[3]=2; YTRUE[4]=1; n1_t=3; n2_t=1; n3_t=0 ;;
    S4) YTRUE[1]=1; YTRUE[2]=1; YTRUE[3]=3; YTRUE[4]=3; n1_t=2; n2_t=0; n3_t=2 ;;
  esac

  local y1_h="-" y2_h="-" y3_h="-" y4_h="-"
  local n1_h="-" n2_h="-" n3_h="-" nhat_ok="-"
  local cap1_apply=100

  declare -A TSLICE
  if [ "$branch" = "B0" ] || [ "$branch" = "B1" ]; then
    # Use registered SST (ue1=1, ue2=1, ue3=2, ue4=2), no ML
    TSLICE[1]=1; TSLICE[2]=1; TSLICE[3]=2; TSLICE[4]=2
    if [ "$branch" = "B0" ]; then
      cap1_apply=100
    else
      cap1_apply=15
    fi
    local sent_any=0
    for n in 1 2 3 4; do
      if [ "${CUR_SLICE[$n]}" != "${TSLICE[$n]}" ]; then
        ( cd "$SL" && env CAP1=$cap1_apply CAP2=100 CAP3=100 ASSOC_RNTI=${UE_RNTI[$n]} ASSOC_SLICE=${TSLICE[$n]} ./xapp_slice_cap > "$O/${pid}_xapp_ue${n}.log" 2>&1 )
        CUR_SLICE[$n]=${TSLICE[$n]}
        sent_any=1
      fi
    done
    if [ "$sent_any" = "0" ]; then
      ( cd "$SL" && env CAP1=$cap1_apply CAP2=100 CAP3=100 ./xapp_slice_cap > "$O/${pid}_xapp_cap.log" 2>&1 )
    fi

  elif [ "$branch" = "B4" ]; then
    # Oracle: true labels + optimal CAP1 from locked_rule.json
    for n in 1 2 3 4; do TSLICE[$n]=${YTRUE[$n]}; done
    y1_h=${YTRUE[1]}; y2_h=${YTRUE[2]}; y3_h=${YTRUE[3]}; y4_h=${YTRUE[4]}
    n1_h=$n1_t; n2_h=$n2_t; n3_h=$n3_t; nhat_ok=1
    cap1_apply=$(python3 -c "import json; r=json.load(open('$RULE_JSON')); print(r['oracle_cap1_by_state']['$state'])")
    local sent_any=0
    for n in 1 2 3 4; do
      if [ "${CUR_SLICE[$n]}" != "${TSLICE[$n]}" ]; then
        ( cd "$SL" && env CAP1=$cap1_apply CAP2=100 CAP3=100 ASSOC_RNTI=${UE_RNTI[$n]} ASSOC_SLICE=${TSLICE[$n]} ./xapp_slice_cap > "$O/${pid}_xapp_ue${n}.log" 2>&1 )
        CUR_SLICE[$n]=${TSLICE[$n]}
        sent_any=1
      fi
    done
    if [ "$sent_any" = "0" ]; then
      ( cd "$SL" && env CAP1=$cap1_apply CAP2=100 CAP3=100 ./xapp_slice_cap > "$O/${pid}_xapp_cap.log" 2>&1 )
    fi

  else
    # B2 or B3: online classification with xapp_gmrp_rate + classify_db.py (slice_clf_v1, DUR=4s, k=3)
    # Start xapp_gmrp_rate first so it subscribes (~2s), then run 5s probe traffic (giving >=4 full 1s windows >= k=3)
    rm -f "$O/${pid}_gmrp.db"*
    ( cd "$MON" && timeout -s INT $((CLS_DUR+8)) ./xapp_gmrp_rate -d "$O/" -n "${pid}_gmrp.db" > "$O/${pid}_gmrp.txt" 2>&1 ) &
    local xp=$!
    sleep 2
    launch_state_traffic "$O/${pid}_probe" "$state" $((CLS_DUR+2))
    sleep $((CLS_DUR+1))
    pkill -INT -f "[x]app_gmrp_rate" 2>/dev/null || true
    wait $xp 2>/dev/null || true
    stop_traffic

    python3 "$T/classify_db.py" "$O/${pid}_gmrp.db" "$GNB" > "$O/${pid}_classify.txt" 2>&1
    cp "/tmp/cls_${pid}_gmrp.db/dataset_cls.csv" "$O/${pid}_dataset_cls.csv" 2>/dev/null || true

    # Parse classify_db.py output and compute (y1_hat..y4_hat, N1_hat..N3_hat, cap1_apply)
    read -r y1_h y2_h y3_h y4_h n1_h n2_h n3_h nhat_ok cap1_apply < <(
      python3 - "$O/${pid}_classify.txt" "$O/rnti_map.txt" "$RULE_JSON" "$branch" "$n1_t" "$n2_t" "$n3_t" <<'PY'
import json, re, sys
cls_file, rnti_file, rule_file, branch = sys.argv[1:5]
n1_t, n2_t, n3_t = map(int, sys.argv[5:8])
rule = json.load(open(rule_file))

# Map ue_idx (1..4) -> cu_ue_id
ue_to_cid = {}
for line in open(rnti_file):
    parts = line.split()
    if len(parts) >= 2:
        ue_to_cid[int(parts[0])] = int(parts[1])

cid_to_pred = {}
for line in open(cls_file):
    m = re.match(r"^\s*(\d+)\s+(\d+)\s+([123])\s*$", line)
    if m:
        cid_to_pred[int(m.group(1))] = int(m.group(3))

# Fallback if a UE had <3 windows (use registered SST)
reg_sst = {1: 1, 2: 1, 3: 2, 4: 2}
preds = {}
for u in range(1, 5):
    cid = ue_to_cid[u]
    preds[u] = cid_to_pred.get(cid, reg_sst[u])

n1_h = sum(1 for u in range(1, 5) if preds[u] == 1)
n2_h = sum(1 for u in range(1, 5) if preds[u] == 2)
n3_h = sum(1 for u in range(1, 5) if preds[u] == 3)
nhat_ok = int(n1_h == n1_t and n2_h == n2_t and n3_h == n3_t)

if branch == "B2":
    cap1 = 15
else:
    if n2_h == 0:
        cap1 = int(rule["cap_when_n2_eq_0"])
    else:
        k = str(max(1, min(3, n1_h)))
        cap1 = int(rule["rule_by_n1_hat"][k])

print(preds[1], preds[2], preds[3], preds[4], n1_h, n2_h, n3_h, nhat_ok, cap1)
PY
    )

    TSLICE[1]=$y1_h; TSLICE[2]=$y2_h; TSLICE[3]=$y3_h; TSLICE[4]=$y4_h
    # Send xapp_slice_cap once for each UE as required by B2/B3 spec
    for n in 1 2 3 4; do
      ( cd "$SL" && env CAP1=$cap1_apply CAP2=100 CAP3=100 ASSOC_RNTI=${UE_RNTI[$n]} ASSOC_SLICE=${TSLICE[$n]} ./xapp_slice_cap > "$O/${pid}_xapp_ue${n}.log" 2>&1 )
      CUR_SLICE[$n]=${TSLICE[$n]}
    done
  fi

  local t0 t0_ep t1 t1_ep
  t0=$(date +%T)
  t0_ep=$(date +%s)
  local gnb_start_line
  gnb_start_line=$(wc -l < "$GNB")

  launch_state_traffic "$O/${pid}" "$state" "$DUR"

  # Skip first 8s
  sleep 8
  local gnb_8s_line
  gnb_8s_line=$(wc -l < "$GNB")

  if [ "$state" != "S4" ]; then
    sudo ip netns exec ue3 ping -c 100 -i 0.2 -I oaitun_ue1 $EXT > "$O/${pid}_ping.txt" 2>&1
  else
    sleep 20
  fi

  stop_traffic

  t1=$(date +%T)
  t1_ep=$(date +%s)
  local gnb_end_line
  gnb_end_line=$(wc -l < "$GNB")

  sed -n "$((gnb_8s_line+1)),${gnb_end_line}p" "$GNB" | grep "SLICE_ENFORCE" > "$O/${pid}_slice_enforce.log" || true
  sed -n "$((gnb_start_line+1)),${gnb_end_line}p" "$GNB" | grep "CLOSEDLOOP-SLICE" > "$O/${pid}_closedloop.log" || true

  check_machine_cond "${pid}_END" 2621440
  echo "$pid,$seed,$blk,$state,$branch,$cap1_apply,${YTRUE[1]},${YTRUE[2]},${YTRUE[3]},${YTRUE[4]},$y1_h,$y2_h,$y3_h,$y4_h,$n1_t,$n2_t,$n3_t,$n1_h,$n2_h,$n3_h,$nhat_ok,$t0,$t1,$t0_ep,$t1_ep" >> "$O/phases.csv"
  echo "[$pid] seed=$seed blk=$blk state=$state branch=$branch cap1=$cap1_apply N_hat=($n1_h,$n2_h,$n3_h) ok=$nhat_ok $t0 -> $t1"
}

while IFS=, read -r pid seed blk state branch; do
  run_compare_phase "$pid" "$seed" "$blk" "$state" "$branch"
done < <(tail -n +2 "$O/manifest.csv")

( cd "$SL" && env CAP1=100 CAP2=100 CAP3=100 ./xapp_slice_cap >/dev/null 2>&1 ) || true
echo "end=$(date --iso-8601=seconds)" >> "$O/cond.txt"
grep "SLICE_ENFORCE" "$GNB" > "$O/slice_enforce_all.log" || true

python3 "$T/ra_summarize_compare.py" "$O" | tee "$O/summary.txt"
echo "=== HOAN TAT RA_COMPARE: $O ==="
