/* Kiem tra tuong duong rf_predict (C) voi sklearn (Python) + do thoi gian.
 * Bien dich (tu run/tools): gcc -O2 -o test_equiv rf_c/rf_predict.c rf_c/test_equiv.c
 * Chay: ./test_equiv [thu_muc_rf_c]   (mac dinh rf_c) */
#define _POSIX_C_SOURCE 199309L
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include "rf_predict.h"

static void *load(const char *dir, const char *name, int32_t *shape, int nshape, size_t elem)
{
  char p[1024]; snprintf(p, sizeof p, "%s/%s", dir, name);
  FILE *f = fopen(p, "rb"); if (!f) { perror(p); exit(2); }
  if (fread(shape, sizeof(int32_t), nshape, f) != (size_t)nshape) { fprintf(stderr, "hdr %s\n", p); exit(2); }
  size_t n = 1; for (int i = 0; i < nshape; i++) n *= (size_t)shape[i];
  void *b = malloc(n * elem);
  if (fread(b, elem, n, f) != n) { fprintf(stderr, "data %s\n", p); exit(2); }
  fclose(f); return b;
}

static int cmpd(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return (x > y) - (x < y); }
static double now_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1e9 + t.tv_nsec; }

int main(int argc, char **argv)
{
  const char *dir = argc > 1 ? argv[1] : "rf_c";
  int32_t sx[2], sl[1], sp[2];
  float *X = load(dir, "feat.bin", sx, 2, sizeof(float));
  int32_t *L = load(dir, "py_label.bin", sl, 1, sizeof(int32_t));
  double *P = load(dir, "py_prob.bin", sp, 2, sizeof(double));
  int N = sx[0], F = sx[1];
  if (F != 33 || sl[0] != N || sp[0] != N || sp[1] != 3) { fprintf(stderr, "kich thuoc khong khop\n"); return 2; }

  int ndiff = 0, shown = 0; double maxd = 0.0; int maxd_row = -1;
  for (int i = 0; i < N; i++) {
    float pr[3]; int c = rf_predict(&X[(size_t)i * F], pr);
    for (int k = 0; k < 3; k++) { double e = fabs((double)pr[k] - P[i * 3 + k]); if (e > maxd) { maxd = e; maxd_row = i; } }
    if (c != L[i]) {
      ndiff++;
      if (shown < 5) {
        printf("LECH row=%d C=%d Py=%d probC=[%.7f %.7f %.7f] probPy=[%.7f %.7f %.7f]\n", i, c, L[i],
               pr[0], pr[1], pr[2], P[i*3], P[i*3+1], P[i*3+2]); shown++;
      }
    }
  }

  /* do thoi gian: hang co dinh (hang 0), 1e6 lan, 5 lan do, median */
  const int ITER = 1000000, REP = 5; double t[REP]; volatile int sink = 0; float pr[3];
  for (int i = 0; i < 10000; i++) sink += rf_predict(&X[0], pr);   /* lam nong */
  for (int r = 0; r < REP; r++) {
    double a = now_ns();
    for (int i = 0; i < ITER; i++) sink += rf_predict(&X[0], pr);
    t[r] = (now_ns() - a) / ITER;
  }
  qsort(t, REP, sizeof(double), cmpd);

  printf("rows=%d\n", N);
  printf("label_diff_rows=%d\n", ndiff);
  printf("max_abs_dprob=%.3e (row %d)\n", maxd, maxd_row);
  printf("ns_per_call_median=%.1f (5 lan: %.1f %.1f %.1f %.1f %.1f; 1e6 lan/lan do, hang 0, gcc -O2)\n",
         t[2], t[0], t[1], t[2], t[3], t[4]);
  printf("model_sha256=%s\n", rf_model_sha256());
  int pass = (ndiff == 0 && maxd < 1e-5);
  printf("GATE=%s (0 hang lech nhan va max|dprob|<1e-5)\n", pass ? "PASS" : "FAIL");
  (void)sink; free(X); free(L); free(P);
  return pass ? 0 : 1;
}
