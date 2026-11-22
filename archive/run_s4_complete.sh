#!/bin/bash
source $HOME/thesis_final_one/run/tools/sb.sh

# Tao thu muc ket qua moi hoan toan
TS=$(date +%H%M%S)
O=$HOME/thesis_final_one/results/s4_v2_$TS
mkdir -p "$O"
echo "=== Thu muc luu ket qua moi: $O ==="

# Thu chuyen CPU sang performance (neu duoc) va ghi nhan dieu kien truoc khi chay
for cpu in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    echo performance | sudo tee "$cpu" >/dev/null 2>&1 || true
done
echo "start_time=$(date --iso-8601=seconds)" > "$O/cond.txt"
echo "governor=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) chrome=$(pgrep -c chrome)" \vert{} tee -a "$O/cond.txt"

phase_v2() {
    local name=$1 mode=$2
    echo ">>> Dang chay pha: $name ($mode) luc$(date +%H:%M:%S) ..."
    rm -f /tmp/sb_ue*.txt
    docker exec oai-ext-dn pkill -9 iperf3 >/dev/null 2>&1 || true
    sudo pkill -9 iperf3 >/dev/null 2>&1 || true
    sleep 1

    if [ "$mode" = "load" ]; then
        ld 1 embb 35 50M
        ld 2 embb 35 50M
    fi
    ld 3 urllc 35
    ld 4 mmtc 35

    sleep 8
    rtt 3 50 > "$O/${name}_rtt.txt"

    # Doi cho den khi tat ca iperf3 client thuc su ket thuc (toi da 35s nua)
    for w in $(seq 1 35); do
        pgrep -f "iperf3 -c $EXT" >/dev/null || break
        sleep 1
    done
    sleep 2

    # Luu ket qua tom tat va copy toan bo file raw cua tung UE
    res > "$O/${name}_res.txt"
    for f in /tmp/sb_ue*.txt; do
        [ -e "$f" ] && cp "$f" "$O/${name}_$(basename$f)"
    done
    echo "=== Ket qua tom tat $name ==="
    cat "$O/${name}_res.txt"
    cat "$O/${name}_rtt.txt"
    sleep 4
}

# Chay A_1 (khong tai eMBB) va 3 vong lap B (khong cap), C (cap 15)
cap 100 100 100
phase_v2 A_1 noload

for i in 1 2 3; do
    cap 100 100 100
    phase_v2 B_$i load
    cap 15 100 100
    phase_v2 C_$i load
done

cap 100 100 100
echo "end_time=$(date --iso-8601=seconds)" >> "$O/cond.txt"
echo "governor_end=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor) chrome_end=$(pgrep -c chrome)" \vert{} tee -a "$O/cond.txt"

# Tim file gnb.log moi nhat va trich xuat SLICE_ENFORCE vao thu muc ket qua
LATEST_GNB=$(ls -t$HOME/thesis_final_one/run/logs/gnb_*.log 2>/dev/null | head -1)
if [ -n "$LATEST_GNB" ]; then
    echo "gnb_log=$LATEST_GNB" >> "$O/cond.txt"
    grep "SLICE_ENFORCE" "$LATEST_GNB" > "$O/slice_enforce.log"
    echo "Da luu $(wc -l < "$O/slice_enforce.log") dong SLICE_ENFORCE tu $LATEST_GNB"
fi

echo "=== HOAN
