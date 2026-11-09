#!/bin/bash
NOW=$(date +%s)
L=$(docker logs --timestamps --tail 300 oai-smf 2>&1)
age() { [ -n "$1" ] && echo $(( NOW - $(date -d "$1" +%s) )) || echo 999; }
HB=$(age "$(echo "$L" | grep "PFCP HEARTBEAT PROCEDURE" | tail -n1 | cut -d' ' -f1)")
PD=$(age "$(echo "$L" | grep "already exists on pending associations" | tail -n1 | cut -d' ' -f1)")
echo "hb_age=${HB}s pending_age=${PD}s"
[ "$HB" -ge -2 ] && [ "$HB" -le 15 ] && [ "$PD" -gt 8 ]
