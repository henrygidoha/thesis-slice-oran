/* Sinh tu dong boi export_rf_c.py -- KHONG sua tay.
 * model: /home/henry/thesis_final_one/models/slice_clf_v1.joblib
 * sha256: 890cfc54f0be35b002173e0acedde509b2744becae0b8e4e4ef7a179f8a250f0
 * sklearn: 1.9.0 (pack['sklearn']=1.9.0)
 * thoi diem: 2026-11-18T07:45:47+07:00
 * cay=150 nut=6014 dac_trung=33 lop=[1, 2, 3]
 */
#ifndef RF_PREDICT_H
#define RF_PREDICT_H
/* x: 33 dac trung theo RF_FEATURE_NAMES (NaN -> 0.0 truoc khi goi, nhu fillna(0.0)).
 * prob: xac suat trung binh cac cay (soft voting), theo thu tu RF_CLASSES.
 * Tra ve nhan lop (1..3) = RF_CLASSES[argmax prob], hoa -> chi so nho truoc. */
int rf_predict(const float x[33], float prob[3]);
const char *rf_model_sha256(void);
#endif
