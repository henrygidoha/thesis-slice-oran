#!/bin/bash
sudo pkill -INT -f "[n]r-uesoftmodem"
for i in $(seq 1 15); do pgrep -f "[n]r-uesoftmodem" >/dev/null || break; sleep 1; done
sudo pkill -9 -f "[n]r-uesoftmodem" 2>/dev/null
echo "UE da dung (namespace giu nguyen; xoa: cd ~/thesis_final_one/openairinterface5g && sudo ./tools/scripts/multi-ue.sh -d 3)"
