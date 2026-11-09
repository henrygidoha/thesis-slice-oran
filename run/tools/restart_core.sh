#!/bin/bash
R=$HOME/thesis_final_one/run
docker compose -f $HOME/thesis_final_one/cn5g/docker-compose.yaml up -d >/dev/null 2>&1; sleep 30
for attempt in 1 2 3; do
  echo "[restart_core] lan $attempt $(date +%T)"
  docker restart oai-upf >/dev/null; sleep 12
  docker restart oai-smf >/dev/null; sleep 8
  docker restart oai-amf >/dev/null
  for k in $(seq 1 30); do
    sleep 2
    if $R/tools/core_ready.sh && ! $R/preflight.sh 2>&1 | grep -q -E "^(AMF|SMF|UPF): 0"; then
      sleep 5; echo "[restart_core] SAN SANG sau lan $attempt"; exit 0
    fi
  done
  docker logs --since 2m oai-smf 2>&1 | tail -15
done
echo "[restart_core] KHONG san sang"; exit 1
