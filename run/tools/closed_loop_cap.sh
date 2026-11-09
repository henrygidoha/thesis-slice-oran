#!/bin/bash
# usage: closed_loop_cap.sh LABEL   (LABEL = slice du doan cua UE1: 1 embb, 2 urllc, 3 mmtc)
# Quy tac: UE duoc phan loai eMBB -> cap slice 1 = FLOOR %, con lai 100. Luon >= FLOOR de khong bo doi bao hieu.
FLOOR=${FLOOR:-15}; L=$1; [ -n "$L" ] || { echo "thieu LABEL"; exit 1; }
C=(100 100 100); [ "$L" = 1 ] && C[0]=$FLOOR
cd ~/thesis_final_one/flexric/build/examples/xApp/c/slice
echo "label=$L -> CAP=${C[*]}"
CAP1=${C[0]} CAP2=${C[1]} CAP3=${C[2]} ./xapp_slice_cap >/dev/null 2>&1; sleep 2
grep -E "CLOSEDLOOP-SLICE" ~/thesis_final_one/run/logs/gnb_latest.log | tail -1
