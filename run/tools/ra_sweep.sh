#!/bin/bash
# Usage:
#   SMOKE=1 bash run/tools/ra_sweep.sh          # GATE 0: run 1 trial phase
#   bash run/tools/ra_sweep.sh                  # PHA 1: run all 48 phases (seed 7000..7047)
set -u

ROOT=$HOME/thesis_final_one
T=$ROOT/run/tools
SL=$ROOT/flexric/build/examples/xApp/c/slice
EXT=192.168.70.135
GNB=$ROOT/run/logs/gnb_latest.log
SMOKE=${SMOKE:-0}
KEEP_STACK=${KEEP_STACK:-1}
DUR=${DUR:-35}

TS=$(date +%Y%m%d_%H%M%S)
if [ "$SMOKE" = "1" ]; then
  O=$ROOT/results/ra_gate0_$TS
else
  O=$ROOT/results/ra_sweep_$TS
fi
mkdir -p "$O"

sudo -n true || exit 1
sudo prlimit --rttime=unlimited:unlimited --pid $$ || true
( while true; do sudo -n true; sleep 50; done ) & KEEP_SUDO=$!

cleanup_all() {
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

# Enforce performance governor on all cores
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
  # Pre-stack check requires >= 6 GiB (6291456 kB); in-flight with 4 UEs + gNB requires >= 4 GiB
  local min_kb=${2:-4194304}
  if [ "$mem_kb" -lt "$min_kb" ]; then
    echo "VI PHAM DIEU KIEN [$tag]: MemAvailable=${mem_kb}kB < ${min_kb}kB" | tee -a "$O/cond.txt"
    exit 1
  fi
}

echo "tag,timestamp,bad_gov_cores,chrome_procs,mem_avail_kb" > "$O/conditions.csv"

# Verify namespaces ue1..ue4 exist
for n in 1 2 3 4; do
  ip netns list | grep -qw "ue$n" || { echo "VI PHAM: thieu namespace ue$n"; exit 1; }
done

# Check if stack (gNB + RIC + 4 UEs) is already up and healthy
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

# Extract RNTI mapping (ue1..ue4 -> cu_ue_id, rnti_dec) from gnb_latest.log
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
# Take the first 4 unique CU UE IDs created in order of sequential UE attach
entries = entries[:4]
with open(out_path, "w", encoding="utf-8") as out:
    for idx, (cid, rnti) in enumerate(entries, start=1):
        out.write(f"{idx} {cid} {rnti} 0x{rnti:04x}\n")
PY
[ $? -eq 0 ] || { echo "Khong trich xuat duoc RNTI map tu $GNB"; exit 1; }
echo "=== RNTI MAP (ue_idx cu_ue_id rnti_dec rnti_hex) ===" | tee -a "$O/cond.txt"
cat "$O/rnti_map.txt" | tee -a "$O/cond.txt"

declare -A UE_RNTI
while read -r u_idx cid r_dec r_hex; do
  UE_RNTI[$u_idx]=$r_dec
done < "$O/rnti_map.txt"

# Generate 48-phase randomized schedule with seeds 7000..7047
python3 - "$O/manifest.csv" "$O/manifest.json" "$SMOKE" <<'PY'
import csv, json, random, sys
csv_path, json_path, smoke = sys.argv[1], sys.argv[2], int(sys.argv[3])
states = ["S1", "S2", "S3", "S4"]
caps = [15, 35, 60, 100]
reps = [1, 2, 3]
combos = [(s, c, r) for s in states for c in caps for r in reps]
rng = random.Random(7000)
rng.shuffle(combos)
if smoke == 1:
    # For GATE 0, run the first phase of the shuffled schedule (or S2 CAP1=15)
    combos = [("S2", 15, 1)]
manifest = []
for idx, (s, c, r) in enumerate(combos):
    seed = 7000 + idx
    pid = f"P{idx+1:02d}"
    manifest.append({
        "phase_id": pid,
        "seed": seed,
        "state": s,
        "cap1": c,
        "rep": r,
    })
with open(csv_path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, ["phase_id", "seed", "state", "cap1", "rep"], lineterminator="\n")
    w.writeheader()
    w.writerows(manifest)
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=2)
PY

{
  echo "out_dir=$O"
  echo "smoke=$SMOKE dur=$DUR"
  echo "start=$(date --iso-8601=seconds)"
  echo "gnb_log=$(readlink -f "$GNB")"
} >> "$O/cond.txt"

echo "phase_id,seed,state,cap1,rep,t0,t1,t0_epoch,t1_epoch" > "$O/phases.csv"

# Track current slice association on gNB to avoid redundant E2 control calls
declare -A CUR_SLICE
CUR_SLICE[1]=0
CUR_SLICE[2]=0
CUR_SLICE[3]=0
CUR_SLICE[4]=0

apply_policy() {
  local pid=$1 state=$2 cap1=$3
  declare -A TSLICE
  case $state in
    S1) TSLICE[1]=3; TSLICE[2]=3; TSLICE[3]=2; TSLICE[4]=1 ;;
    S2) TSLICE[1]=1; TSLICE[2]=3; TSLICE[3]=2; TSLICE[4]=1 ;;
    S3) TSLICE[1]=1; TSLICE[2]=1; TSLICE[3]=2; TSLICE[4]=1 ;;
    S4) TSLICE[1]=1; TSLICE[2]=1; TSLICE[3]=3; TSLICE[4]=3 ;;
  esac

  local sent_any=0
  for n in 1 2 3 4; do
    if [ "${CUR_SLICE[$n]}" != "${TSLICE[$n]}" ]; then
      ( cd "$SL" && env CAP1=$cap1 CAP2=100 CAP3=100 ASSOC_RNTI=${UE_RNTI[$n]} ASSOC_SLICE=${TSLICE[$n]} ./xapp_slice_cap > "$O/${pid}_xapp_assoc_ue${n}.log" 2>&1 )
      CUR_SLICE[$n]=${TSLICE[$n]}
      sent_any=1
    fi
  done
  if [ "$sent_any" = "0" ]; then
    ( cd "$SL" && env CAP1=$cap1 CAP2=100 CAP3=100 ./xapp_slice_cap > "$O/${pid}_xapp_cap.log" 2>&1 )
  fi
}

start_ue_load() {
  local pid=$1 u=$2 role=$3
  local opts
  case $role in
    embb)  opts="-b 50M -l 1200 -R --forceflush" ;;
    urllc) opts="-b 300K -l 100 --bidir" ;;
    mmtc)  opts="-b 30K -l 80" ;;
  esac
  sudo ip netns exec ue$u iperf3 -c $EXT -p $((5200+u)) --bind-dev oaitun_ue1 -u -t $DUR -i 1 --connect-timeout 5000 $opts > "$O/${pid}_ue${u}.txt" 2>&1 &
  PIDS+=($!)
}

run_phase() {
  local pid=$1 seed=$2 state=$3 cap1=$4 rep=$5
  check_machine_cond "${pid}_START" 2621440

  docker exec oai-ext-dn pkill -9 -x iperf3 >/dev/null 2>&1 || true
  sudo pkill -9 -x iperf3 >/dev/null 2>&1 || true
  sleep 1

  apply_policy "$pid" "$state" "$cap1"

  for u in 1 2 3 4; do
    docker exec -d oai-ext-dn iperf3 -s -1 -p $((5200+u)) >/dev/null 2>&1
  done
  sleep 1

  local t0 t0_ep t1 t1_ep
  t0=$(date +%T)
  t0_ep=$(date +%s)
  local gnb_start_line
  gnb_start_line=$(wc -l < "$GNB")

  PIDS=()
  case $state in
    S1)
      start_ue_load "$pid" 1 mmtc
      start_ue_load "$pid" 2 mmtc
      start_ue_load "$pid" 3 urllc
      start_ue_load "$pid" 4 embb
      ;;
    S2)
      start_ue_load "$pid" 1 embb
      start_ue_load "$pid" 2 mmtc
      start_ue_load "$pid" 3 urllc
      start_ue_load "$pid" 4 embb
      ;;
    S3)
      start_ue_load "$pid" 1 embb
      start_ue_load "$pid" 2 embb
      start_ue_load "$pid" 3 urllc
      start_ue_load "$pid" 4 embb
      ;;
    S4)
      start_ue_load "$pid" 1 embb
      start_ue_load "$pid" 2 embb
      start_ue_load "$pid" 3 mmtc
      start_ue_load "$pid" 4 mmtc
      ;;
  esac

  # Skip first 8s
  sleep 8
  local gnb_8s_line
  gnb_8s_line=$(wc -l < "$GNB")

  if [ "$state" != "S4" ]; then
    sudo ip netns exec ue3 ping -c 100 -i 0.2 -I oaitun_ue1 $EXT > "$O/${pid}_ping.txt" 2>&1
  else
    sleep 20
  fi

  # Wait up to 10s after 28s elapsed (total 38s for a 35s iperf3 run)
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

  t1=$(date +%T)
  t1_ep=$(date +%s)
  local gnb_end_line
  gnb_end_line=$(wc -l < "$GNB")

  # Extract SLICE_ENFORCE lines after the first 8s of the phase
  sed -n "$((gnb_8s_line+1)),${gnb_end_line}p" "$GNB" | grep "SLICE_ENFORCE" > "$O/${pid}_slice_enforce.log" || true
  sed -n "$((gnb_start_line+1)),${gnb_end_line}p" "$GNB" | grep "CLOSEDLOOP-SLICE" > "$O/${pid}_closedloop.log" || true

  check_machine_cond "${pid}_END" 2621440
  echo "$pid,$seed,$state,$cap1,$rep,$t0,$t1,$t0_ep,$t1_ep" >> "$O/phases.csv"
  echo "[$pid] seed=$seed state=$state cap1=$cap1 rep=$rep $t0 -> $t1"
}

while IFS=, read -r pid seed state cap1 rep; do
  run_phase "$pid" "$seed" "$state" "$cap1" "$rep"
done < <(tail -n +2 "$O/manifest.csv")

# Reset cap to 100 100 100 after sweep
( cd "$SL" && env CAP1=100 CAP2=100 CAP3=100 ./xapp_slice_cap >/dev/null 2>&1 ) || true

echo "end=$(date --iso-8601=seconds)" >> "$O/cond.txt"
grep "SLICE_ENFORCE" "$GNB" > "$O/slice_enforce_all.log" || true

python3 "$T/ra_summarize_sweep.py" "$O" | tee "$O/summary.txt"
echo "=== HOAN TAT RA_SWEEP: $O ==="
