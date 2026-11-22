#!/bin/bash
# usage: ./demo_3ue.sh [N_REPS]
# Wrapper goi /home/henry/thesis_final_one/run/tools/cl3_repeat_B.sh
# Tai: eMBB 30 Mbit/s (1000 B), URLLC 300 kbit/s (100 B, bidir), mMTC 30 kbit/s (80 B)
set -u

ROOT="/home/henry/thesis_final_one"
ORIG_SCRIPT="$ROOT/run/tools/cl3_repeat_B.sh"

if [ "${1:-}" = "--check-only" ]; then
  echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null) MemAvailable=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)kB"
  exit 0
fi

N_REPS="${1:-1}"
OUT_DIR="$ROOT/results/demo_cl"
mkdir -p "$OUT_DIR"
OUT_FILE="$OUT_DIR/demo_$(date +%H%M).out"

export R1="${R1:-30M}"
export L1="${L1:-1000}"
export R2="${R2:-300K}"
export L2="${L2:-100}"
export R3="${R3:-30K}"
export L3="${L3:-80}"
export DUR="${DUR:-20}"
export FLOOR="${FLOOR:-15}"
export OUTSUB="${OUTSUB:-demo_cl}"

echo "Chay $ORIG_SCRIPT voi N=$N_REPS (R1=$R1/$L1, R2=$R2/$L2, R3=$R3/$L3) -> $OUT_FILE"
"$ORIG_SCRIPT" "$N_REPS" 2>&1 | tee "$OUT_FILE"
exit "${PIPESTATUS[0]}"
