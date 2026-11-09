#!/bin/bash
# Script start nearRT-RIC for thesis_final_one

RIC_EXEC="/home/henry/thesis_final_one/flexric/build/examples/ric/nearRT-RIC"
CONF_FILE="/usr/local/etc/flexric/flexric.conf"

if [ ! -f "$RIC_EXEC" ]; then
    echo "ERROR: nearRT-RIC binary not found at $RIC_EXEC"
    exit 1
fi

if [ ! -f "$CONF_FILE" ]; then
    echo "ERROR: flexric.conf not found at $CONF_FILE"
    exit 1
fi

echo "Starting nearRT-RIC with config $CONF_FILE..."
exec "$RIC_EXEC" -c "$CONF_FILE"
