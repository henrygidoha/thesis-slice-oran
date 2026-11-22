/* Sinh tu dong boi export_rf_c.py -- KHONG sua tay.
 * model: /home/henry/thesis_final_one/models/slice_clf_v1.joblib
 * sha256: 890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0
 * sklearn: 1.9.0 (pack['sklearn']=1.9.0)
 * thoi diem: 2026-11-18T07:45:47+07:00
 * cay=150 nut=6014 dac_trung=33 lop=[1, 2, 3]
 */
#include "rf_predict.h"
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
