#!/bin/bash
for t in AMF SMF UPF UDM UDR AUSF; do
  echo -n "$t: "
  curl -s --http2-prior-knowledge "http://192.168.70.130:8080/nnrf-disc/v1/nf-instances?target-nf-type=$t&requester-nf-type=AMF" \
   | python3 -c "import sys,json; print(len(json.load(sys.stdin)['nfInstances']))"
done
docker ps --format '{{.Names}} {{.Status}}' | grep -v healthy || echo "tat ca healthy"
date; docker exec oai-nrf date
