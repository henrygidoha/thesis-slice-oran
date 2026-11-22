#!/bin/bash
# usage: ./demo_multi_ue.sh [SEED]
# Wrapper goi /home/henry/thesis_final_one/run/tools/cl10_perm.sh (10 UE hoan vi)
set -u

ROOT="/home/henry/thesis_final_one"
ORIG_SCRIPT="$ROOT/run/tools/cl10_perm.sh"

echo "Luu y: Kich ban 10 UE mem tieu thu ~3.3 GB RAM (~330 MB/UE)."

if [ "${1:-}" = "--check-only" ]; then
  echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null) MemAvailable=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)kB"
  exit 0
fi

export SEED="${1:-${SEED:-2000}}"
export N="${N:-10}"
export FLOOR="${FLOOR:-15}"
export DUR="${DUR:-20}"

mkdir -p "$ROOT/results"
OUT_FILE="$ROOT/results/demo_cl10_seed${SEED}_$(date +%H%M).out"
echo "Chay $ORIG_SCRIPT voi SEED=$SEED N=$N FLOOR=$FLOOR DUR=$DUR -> $OUT_FILE"
"$ORIG_SCRIPT" 2>&1 | tee "$OUT_FILE"
exit "${PIPESTATUS[0]}"
