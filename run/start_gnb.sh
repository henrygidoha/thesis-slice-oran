#!/bin/bash
BUILD_DIR="/home/henry/thesis_final_one/openairinterface5g/build"
CONF_FILE="/home/henry/thesis_final_one/run/gnb.conf"
LOG_DIR="/home/henry/thesis_final_one/run/logs"
LOG_FILE="$LOG_DIR/gnb_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$LOG_DIR"
ln -sf "$LOG_FILE" "$LOG_DIR/gnb_latest.log"
cd "$BUILD_DIR" || exit 1
sudo stdbuf -oL -eL ./nr-softmodem -O "$CONF_FILE" "--gNBs.[0].min_rxtxtime" 6 --rfsim 2>&1 \
  | awk '{ print strftime("%Y-%m-%d %H:%M:%S", systime()), $0; fflush() }' | tee "$LOG_FILE"
