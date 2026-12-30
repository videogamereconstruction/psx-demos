// PlayStation sound chip ADPCM: 28 samples to 16 bytes, 4 bits each, 5 predictors, 13 shifts. Keeps the best few histories from block to block instead of the single best one.
#include <math.h>
#include <stdint.h>
#include <string.h>
#define K 12
static const int F0[5] = {0, 60, 115, 98, 122}, F1[5] = {0, 0, -52, -55, -60};
typedef struct { int a, b; double err; uint8_t blk[16]; int from; } St;
static inline int clamp(int v, int lo, int hi) { return v < lo ? lo : v > hi ? hi : v; }
// one block from history (a = last, b = the one before); returns error, fills out
static double block(const float *x, int f, int s, int *pa, int *pb, uint8_t *o)
{
    int a = *pa, b = *pb; double e = 0; memset(o, 0, 16); o[0] = s | f << 4;
    for (int i = 0; i < 28; i++) {
        int p = (a * F0[f] + b * F1[f] + 32) >> 6; double d = x[i] - p; int q = clamp((int)lrint(d / (4096 >> s)), -8, 7); int v = clamp(p + ((q * 4096) >> s), -32768, 32767); double r = x[i] - v; e += r * r; b = a; a = v; o[2 + i / 2] |= (q & 15) << (i & 1) * 4;
    } *pa = a, *pb = b; return e;
}
// n must be a multiple of 28. a0,b0: history before the first sample. Returns the history after the last one in *a0,*b0. first0: the first block may only use predictor 0
double encode(const float *x, int n, int *a0, int *b0, int first0, uint8_t *out)
{
    int nb = n / 28; static St st[20000][K]; int cnt = 1; St cur[K] = {{*a0, *b0, 0}};
    for (int t = 0; t < nb; t++) {
        St best[K]; int m = 0;
        for (int k = 0; k < cnt; k++) for (int f = 0; f < (t == 0 && first0 ? 1 : 5); f++) for (int s = 0; s < 13; s++) {
            St c; c.a = cur[k].a, c.b = cur[k].b; c.err = cur[k].err + block(x + t * 28, f, s, &c.a, &c.b, c.blk); c.from = k;
            int j = 0; while (j < m && best[j].err <= c.err) j++; if (j >= K) continue;
            int dup = 0; for (int i = 0; i < m; i++) if (best[i].a == c.a && best[i].b == c.b && best[i].err <= c.err) dup = 1; if (dup) continue;
            if (m < K) m++; for (int i = m - 1; i > j; i--) best[i] = best[i - 1]; best[j] = c;
        }
        memcpy(cur, best, sizeof(St) * m); memcpy(st[t], best, sizeof(St) * m); cnt = m;
    }
    int k = 0; double e = nb ? st[nb - 1][0].err : 0; if (nb) *a0 = st[nb - 1][0].a, *b0 = st[nb - 1][0].b;
    for (int t = nb - 1; t >= 0; t--) { memcpy(out + t * 16, st[t][k].blk, 16); k = st[t][k].from; } return e;
}
void decode(const uint8_t *in, int nb, int *a0, int *b0, int16_t *y)
{
    int a = *a0, b = *b0; for (int t = 0; t < nb; t++, in += 16) { int f = in[0] >> 4, s = in[0] & 15; for (int i = 0; i < 28; i++) { int q = in[2 + i / 2] >> (i & 1) * 4 & 15; if (q > 7) q -= 16; int v = clamp(((q * 4096) >> s) + ((a * F0[f] + b * F1[f] + 32) >> 6), -32768, 32767); b = a; a = v; *y++ = v; } } *a0 = a, *b0 = b;
}
