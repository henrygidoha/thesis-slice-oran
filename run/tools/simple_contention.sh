#!/bin/bash

ROOT="$HOME/thesis_final_one"
source "$ROOT/run/tools/sb.sh"

OUT="$ROOT/results/simple_contention_$(date +%m%d_%H%M%S)"
mkdir -p "$OUT"

REPS=${1:-1}
EXT=${EXT:?EXT not defined by sb.sh}

pgrep -f "[n]r-softmodem" >/dev/null || {
    echo "gNB chua chay"
    exit 1
}

sudo -v || exit 1

(while true; do sudo -n true; sleep 50; done) &
KEEP=$!

trap 'cap 100 100 100 >/dev/null 2>&1; kill $KEEP 2>/dev/null' EXIT

# Tat traffic cu
stop_traffic() {
    docker exec oai-ext-dn pkill -9 iperf3 2>/dev/null || true
    sudo pkill -9 iperf3 2>/dev/null || true
    sleep 2
}

# Cho traffic ket thuc
wait_traffic() {
    sleep 3
}

run_scenario() {
    local name=$1

    echo
    echo "=============================="
    echo "SCENARIO: $name"
    echo "=============================="

    stop_traffic
    rm -f /tmp/sb_ue*.txt

    # Tat ca slice cap mac dinh 100
    cap 100 100 100 >/dev/null

    case "$name" in

        S0)
            echo "UE1: eMBB"
            ld 1 embb 35 50M >/dev/null
            ;;

        S1)
            echo "UE1: eMBB | UE3: URLLC"
            ld 1 embb 35 50M >/dev/null
            ld 3 urllc 35 >/dev/null
            ;;

        S2)
            echo "UE1: eMBB | UE2: eMBB"
            ld 1 embb 35 50M >/dev/null
            ld 2 embb 35 50M >/dev/null
            ;;
    esac

    # Cho traffic on dinh
    sleep 5

    # Ping trong khi traffic dang chay
    sudo ip netns exec ue1 ping \
        -c 20 -i 0.2 -I oaitun_ue1 "$EXT" \
        > "$OUT/${name}_ping.txt" 2>&1

    wait_traffic

    # Luu log throughput
    for f in /tmp/sb_ue*.txt; do
        [ -e "$f" ] && cp "$f" "$OUT/${name}_$(basename "$f")"
    done

    echo "Finished $name"
}

for r in $(seq 1 "$REPS"); do
    echo "========== REP $r =========="

    run_scenario S0
    run_scenario S1
    run_scenario S2
done

stop_traffic

echo
echo "Experiment finished."
echo "Results: $OUT"
