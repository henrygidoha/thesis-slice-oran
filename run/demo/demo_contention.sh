#!/bin/bash
# usage: ./demo_contention.sh [REPS]
# Wrapper kich ban tranh chap 4 UE (S4):
# - Goi /home/henry/thesis_final_one/run/tools/sandbox_nolive.sh 4 de dung Core, RIC, gNB va 4 UE
# - Goi /home/henry/thesis_final_one/run/tools/run_extra.sh s4
# - Dau ra luu tai /home/henry/thesis_final_one/results/extra_s4_<MMDD_HHMMSS>/
set -u

ROOT="/home/henry/thesis_final_one"
SANDBOX_SCRIPT="$ROOT/run/tools/sandbox_nolive.sh"
ORIG_SCRIPT="$ROOT/run/tools/run_extra.sh"

if [ "${1:-}" = "--check-only" ]; then
  echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null) MemAvailable=$(awk '/^MemAvailable:/{print $2}' /proc/meminfo)kB"
  exit 0
fi

export REPS="${1:-${REPS:-3}}"
FIFO="/tmp/demo_s4_fifo_$$"
SB_LOG="/tmp/demo_s4_sandbox_$$.log"
mkfifo "$FIFO"

cleanup_wrapper() {
  if [ -p "$FIFO" ]; then
    echo "" >&3 2>/dev/null || true
    exec 3>&- 2>/dev/null || true
    rm -f "$FIFO"
  fi
}
trap cleanup_wrapper EXIT

echo "1) Khoi dong moi truong 4 UE qua $SANDBOX_SCRIPT 4 ..."
"$SANDBOX_SCRIPT" 4 < "$FIFO" > "$SB_LOG" 2>&1 &
SB_PID=$!
exec 3> "$FIFO"

ok=0
for _ in $(seq 1 180); do
  if grep -q "SAN SANG:" "$SB_LOG" 2>/dev/null; then
    ok=1
    break
  fi
  if ! kill -0 "$SB_PID" 2>/dev/null; then
    break
  fi
  sleep 1
done

if [ "$ok" -ne 1 ]; then
  echo "LOI: $SANDBOX_SCRIPT 4 khong san sang. Xem $SB_LOG:"
  tail -20 "$SB_LOG" 2>/dev/null || true
  exit 1
fi

echo "2) Chay $ORIG_SCRIPT s4 voi REPS=$REPS ..."
"$ORIG_SCRIPT" s4
RC=$?

echo "3) Dong sandbox 4 UE..."
echo "" >&3 2>/dev/null || true
exec 3>&- 2>/dev/null || true
wait "$SB_PID" 2>/dev/null || true
exit "$RC"
