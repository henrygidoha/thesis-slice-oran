#!/bin/bash
# run/verify.sh — Verify SHA-256 of all locked files/models and reproduce
# exact unit accuracy numbers via eval_v3.py on perm18 (48/54), online_v2 (49/54), and v3 (59/72, 65/72).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

echo "=== 1. KIEM TRA SHA-256 CAC FILE VA MODEL KHOA HASH ==="
sha256sum -c <<'EOF'
890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0  models/slice_clf_v1.joblib
4d25b7521cd2719f0cd3ff511741e469e22bce4805a160ce4b01268c147ffb45  models/slice_clf_v2.joblib
c9360e8a2936417073a9829211b97d445372d03cb57058089ea6f06356717314  run/tools/run_batch.sh
e9d0dfe18975f305882665517d6bf9e9f8c6ead380bb0376085d7b1ae6ec880b  run/tools/run_batch_v3.sh
b2633895c8f980b63ebef6765e7c8f25457f409c09d102e2161e71be06630614  run/tools/perm_specs_B.py
46a63b6afd0e024572c20011efa86c9470dbb5760cf54debf788c16d29adfd41  run/tools/perm_specs_v3.py
4b4f9d79e069112f81c010bf113f2a208e7c2819be0c1971775085fd692490d0  run/tools/capture_multi_B.sh
2a392583e7c0cb36b7191d6cd53b22f6edc65ee58ad38d2023932b561e02072e  run/tools/capture_multi_v3.sh
11db43adcbb2a300b8350751822ef4d1b4d351e8a69665ca78d73baed01596e7  run/tools/build_dataset.py
32ff9330d57fdc7ad6be04f06a52fb805601c424961b14c278dad4a7ac745a74  run/tools/classify_db.py
914346680d5ba4d70cf9c434e4b521a6baece2a43d383c8c925047e9a923049b  run/tools/train_v2.py
531fd93a0236bb1b3daf9817ddfb271333ba851f1fc4ab3c65a5f3ac57911c6f  run/tools/eval_v3.py
ef62f14b94dc54d76f5ff12ec711d8f290aa0fd141ddfdbe753e1fc79fce30cd  run/tools/capture_multi.sh
ca1e58035ab6564a701bfc8282852026a9a9e2595c58d1a9acb0f47aa4e392c6  run/tools/perm_specs.py
41a40a90e30985d8d95b3acb9ec6be95bf32fea4583e15320ac7c27164393432  run/tools/classify_db_batch.py
e72d2827f924718c66f2f2a36322879d3715f1c9d572347ddaaa32611aaf934c  run/tools/cl10_perm.sh
d271d4baf7bc896a61384212ac23cea4504e7231929e3e23adaf080ae39c30f6  results/eval_v3_frozen_d271d4ba.py.bak
EOF

echo ""
echo "=== 2. CHAY eval_v3.py TREN 3 TAP (perm18, online_v2, v3) ==="

OUT1=$(python3 run/tools/eval_v3.py run/data/batch_20261031_135310/batch_log.tsv --tag PERM18_VERIFY)
echo "$OUT1" | grep -E "EVALUATION REPORT:|So run danh gia:|Model v1:|Model v2:"
echo "$OUT1" | grep -q "Model v1: 48/54" || { echo "SAI SO PERM18 (can 48/54)"; exit 1; }

OUT2=$(python3 run/tools/eval_v3.py run/data/batch_20261110_140447/batch_log.tsv --tag ONLINE_V2_VERIFY)
echo "$OUT2" | grep -E "EVALUATION REPORT:|So run danh gia:|Model v1:|Model v2:"
echo "$OUT2" | grep -q "Model v1: 49/54" || { echo "SAI SO ONLINE_V2 (can 49/54)"; exit 1; }

OUT3=$(python3 run/tools/eval_v3.py run/data/batch_20261118_135913/batch_log.tsv --tag V3_VERIFY)
echo "$OUT3" | grep -E "EVALUATION REPORT:|So run danh gia:|Model v1:|Model v2:"
echo "$OUT3" | grep -q "Model v1: 59/72" || { echo "SAI SO V3 MODEL V1 (can 59/72)"; exit 1; }
echo "$OUT3" | grep -q "Model v2: 65/72" || { echo "SAI SO V3 MODEL V2 (can 65/72)"; exit 1; }

echo ""
echo "=== GATE VERIFY: TAT CA SHA-256 VA 4 SO CHUAN (48/54, 49/54, 59/72, 65/72) KHOP 100% ==="
