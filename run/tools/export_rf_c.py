#!/usr/bin/env python3
"""Xuat RandomForest (models/slice_clf_v1.joblib) sang C thuan: rf_c/rf_model.h, rf_predict.h, rf_predict.c.
Chi doc models/; ghi vao run/tools/rf_c/."""
import os, sys, hashlib, datetime, joblib, numpy as np, sklearn

ROOT = os.path.expanduser("~/thesis_final_one")
MODEL = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/models/slice_clf_v1.joblib"
OUT = f"{ROOT}/run/tools/rf_c"
os.makedirs(OUT, exist_ok=True)

sha = hashlib.sha256(open(MODEL, "rb").read()).hexdigest()
pack = joblib.load(MODEL)
rf, cols = pack["model"], list(pack["cols"])
assert len(cols) == 33 and rf.n_features_in_ == 33, "can 33 cot"
if hasattr(rf, "feature_names_in_"):
    assert list(rf.feature_names_in_) == cols, "thu tu cot khac feature_names_in_"
classes = [int(c) for c in rf.classes_]
assert len(classes) == 3 and rf.n_outputs_ == 1
NF, NC = len(cols), len(classes)

roots, L, R, F, T, P = [], [], [], [], [], []
for est in rf.estimators_:
    t = est.tree_
    off = len(F); roots.append(off)
    v = t.value[:, 0, :].astype(np.float64)
    for i in range(t.node_count):
        leaf = t.children_left[i] == -1
        L.append(-1 if leaf else int(t.children_left[i]) + off)
        R.append(-1 if leaf else int(t.children_right[i]) + off)
        F.append(-1 if leaf else int(t.feature[i]))
        T.append(0.0 if leaf else float(t.threshold[i]))
        s = v[i].sum()
        P.append(list(v[i] / s) if (leaf and s > 0) else [0.0] * NC)
NT, NN = len(roots), len(F)
assert max(F) < 32768 and NN < 2**31
stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
hdr = (f"/* Sinh tu dong boi export_rf_c.py -- KHONG sua tay.\n"
       f" * model: {MODEL}\n * sha256: {sha}\n * sklearn: {sklearn.__version__} (pack['sklearn']={pack.get('sklearn')})\n"
       f" * thoi diem: {stamp}\n * cay={NT} nut={NN} dac_trung={NF} lop={classes}\n */\n")

def arr(ctype, name, vals, fmt, per=8):
    lines = [", ".join(fmt(x) for x in vals[i:i + per]) for i in range(0, len(vals), per)]
    return f"static const {ctype} {name}[{len(vals)}] = {{\n  " + ",\n  ".join(lines) + "\n};\n"

with open(f"{OUT}/rf_model.h", "w") as f:
    f.write(hdr + "#ifndef RF_MODEL_H\n#define RF_MODEL_H\n#include <stdint.h>\n\n")
    f.write(f"#define RF_N_TREES {NT}\n#define RF_N_NODES {NN}\n#define RF_N_FEATURES {NF}\n#define RF_N_CLASSES {NC}\n")
    f.write(f'#define RF_MODEL_SHA256 "{sha}"\n#define RF_SKLEARN_VERSION "{sklearn.__version__}"\n\n')
    f.write("static const int RF_CLASSES[RF_N_CLASSES] = {" + ", ".join(map(str, classes)) + "};\n")
    f.write("/* thu tu cot dau vao x[]: */\nstatic const char *const RF_FEATURE_NAMES[RF_N_FEATURES] = {\n  "
            + ",\n  ".join(f'"{c}"' for c in cols) + "\n};\n")
    f.write(arr("int32_t", "RF_ROOT", roots, str))
    f.write(arr("int32_t", "RF_LEFT", L, str, 16))
    f.write(arr("int32_t", "RF_RIGHT", R, str, 16))
    f.write(arr("int16_t", "RF_FEATURE", F, str, 16))
    f.write(arr("double", "RF_THRESHOLD", T, lambda x: repr(float(x)) if x == x else "0.0", 6))
    f.write(f"static const float RF_LEAF_PROB[{NN}][{NC}] = {{\n  "
            + ",\n  ".join("{" + ", ".join(f"{x:.9e}f" for x in p) + "}" for p in P) + "\n};\n")
    f.write("\n#endif\n")

with open(f"{OUT}/rf_predict.h", "w") as f:
    f.write(hdr + """#ifndef RF_PREDICT_H
#define RF_PREDICT_H
/* x: 33 dac trung theo RF_FEATURE_NAMES (NaN -> 0.0 truoc khi goi, nhu fillna(0.0)).
 * prob: xac suat trung binh cac cay (soft voting), theo thu tu RF_CLASSES.
 * Tra ve nhan lop (1..3) = RF_CLASSES[argmax prob], hoa -> chi so nho truoc. */
int rf_predict(const float x[33], float prob[3]);
const char *rf_model_sha256(void);
#endif
""")

with open(f"{OUT}/rf_predict.c", "w") as f:
    f.write(hdr + """#include "rf_predict.h"
#include "rf_model.h"

int rf_predict(const float x[33], float prob[3])
{
  double acc[RF_N_CLASSES] = {0};
  for (int t = 0; t < RF_N_TREES; t++) {
    int32_t n = RF_ROOT[t];
    while (RF_LEFT[n] != -1)
      n = ((double)x[RF_FEATURE[n]] <= RF_THRESHOLD[n]) ? RF_LEFT[n] : RF_RIGHT[n];
    for (int c = 0; c < RF_N_CLASSES; c++) acc[c] += (double)RF_LEAF_PROB[n][c];
  }
  int best = 0;
  for (int c = 0; c < RF_N_CLASSES; c++) {
    acc[c] /= (double)RF_N_TREES;
    if (prob) prob[c] = (float)acc[c];
    if (acc[c] > acc[best]) best = c;
  }
  return RF_CLASSES[best];
}

const char *rf_model_sha256(void) { return RF_MODEL_SHA256; }
""")
print(f"OK: {NT} cay, {NN} nut, lop {classes}, sha256 {sha}, sklearn {sklearn.__version__} -> {OUT}")
