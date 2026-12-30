/* run core disc script frames outprefix every [opt=val ...] : boots a PlayStation disc, presses buttons, saves pictures (.ppm) and main memory */
#include <dlfcn.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
struct game { const char *path; const void *data; size_t size; const char *meta; };
struct var { const char *key, *value; };
static int fmt, frame, n, nopt; static char **opt; static unsigned lw, lh, held; static struct { int a, b, id; } sc[4096]; static uint8_t rgb[2048 * 1024 * 3];
static void logger(int l, const char *f, ...) { if (l < 1) return; va_list v; va_start(v, f); vfprintf(stderr, f, v); va_end(v); }
static bool env(unsigned c, void *d)
{
    switch (c & 0xFFFF) {
    case 10: fmt = *(int *)d; return true;
    case 9: *(const char **)d = getenv("SYS"); return true;
    case 31: *(const char **)d = getenv("SAVE"); return true;
    case 27: *(void **)d = (void *)logger; return true;
    case 3: *(bool *)d = true; return true;
    case 17: *(bool *)d = false; return true;
    case 15: { struct var *v = d; for (int i = 0; i < nopt; i++) { size_t k = strlen(v->key); if (!strncmp(opt[i], v->key, k) && opt[i][k] == '=') { v->value = opt[i] + k + 1; return true; } } v->value = NULL; return false; }
    } return false;
}
static void video(const void *p, unsigned w, unsigned h, size_t pitch)
{
    if (!p || (size_t)p == (size_t)-1) return;
    if (w != lw || h != lh) { fprintf(stderr, "frame %d: picture is %ux%u\n", frame, w, h); lw = w; lh = h; }
    for (unsigned y = 0; y < h; y++) for (unsigned x = 0; x < w; x++) { uint8_t *o = rgb + (y * w + x) * 3; const uint8_t *s = (const uint8_t *)p + y * pitch;
        if (fmt == 1) { uint32_t v = ((uint32_t *)s)[x]; o[0] = v >> 16; o[1] = v >> 8; o[2] = v; }
        else { unsigned v = ((uint16_t *)s)[x]; o[0] = (v >> 11) * 255 / 31; o[1] = (v >> 5 & 63) * 255 / 63; o[2] = (v & 31) * 255 / 31; } }
}
static FILE *wav; static long heard; static size_t audio(const int16_t *d, size_t f) { heard += f; if (wav) fwrite(d, 4, f, wav); return f; } static void audio1(int16_t l, int16_t r) { int16_t s[2] = {l, r}; audio(s, 1); } static void poll(void) {}
static int16_t input(unsigned port, unsigned dev, unsigned i, unsigned id) { if (port) return 0; if (id == 256) return held; return id < 16 ? held >> id & 1 : 0; }
#define F(name, ret, ...) ret (*name)(__VA_ARGS__) = dlsym(so, "retro_" #name); if (!name) { puts("missing " #name); return 1; }
int main(int c, char **a)
{
    if (c < 7) return 1; opt = a + 7; nopt = c - 7;
    void *so = dlopen(a[1], RTLD_NOW); if (!so) { puts(dlerror()); return 1; }
    F(set_environment, void, void *) F(set_video_refresh, void, void *) F(set_audio_sample, void, void *) F(set_audio_sample_batch, void, void *) F(set_input_poll, void, void *) F(set_input_state, void, void *)
    F(init, void, void) F(load_game, bool, struct game *) F(run, void, void) F(get_memory_data, void *, unsigned) F(get_memory_size, size_t, unsigned)
    static const struct { const char *n; int id; } B[] = {{"UP", 4}, {"DOWN", 5}, {"LEFT", 6}, {"RIGHT", 7}, {"START", 3}, {"CROSS", 0}, {"SQUARE", 1}, {"SELECT", 2}, {"CIRCLE", 8}, {"TRIANGLE", 9}, {"L1", 10}, {"R1", 11}, {"L2", 12}, {"R2", 13}};
    FILE *s = fopen(a[3], "r"); char nm[16]; while (s && fscanf(s, "%d %d %15s", &sc[n].a, &sc[n].b, nm) == 3) { sc[n].id = -1; for (int i = 0; i < 14; i++) if (!strcmp(nm, B[i].n)) sc[n].id = B[i].id; if (sc[n].id < 0) return printf("bad button %s\n", nm), 1; n++; }
    set_environment(env); init(); set_video_refresh(video); set_audio_sample(audio1); set_audio_sample_batch(audio); set_input_poll(poll); set_input_state(input);
    struct game g = {a[2], NULL, 0, NULL}; if (!load_game(&g)) { puts("core refused the disc"); return 1; }
    int every = atoi(a[6]); int from = getenv("FROM") ? atoi(getenv("FROM")) : 0; FILE *raw = getenv("RAW") ? fopen(getenv("RAW"), "wb") : NULL; char fn[512]; size_t rs = get_memory_size(2); fprintf(stderr, "ram %zu\n", rs); snprintf(fn, 512, "%s.trace", a[5]); FILE *tr = fopen(fn, "wb");
    if (getenv("PCM")) wav = fopen(getenv("PCM"), "wb");
    for (int total = atoi(a[4]); frame < total; frame++) {
        if (frame == from) fprintf(stderr, "sound before the first picture: %ld samples\n", heard);
        held = 0; for (int i = 0; i < n; i++) if (frame >= sc[i].a && frame <= sc[i].b) held |= 1u << sc[i].id; run();
        uint8_t *m = get_memory_data(2); long off = getenv("DBG") ? strtol(getenv("DBG"), 0, 16) : 0; if (m && off) fwrite(m + off, 1, getenv("DBGN") ? atoi(getenv("DBGN")) : 48, tr);
        if (raw && frame >= from && lw) fwrite(rgb, 3, lw * lh, raw);
        if (every && frame >= from && frame % every == 0 && lw) { snprintf(fn, 512, "%s_%05d.ppm", a[5], frame); FILE *f = fopen(fn, "wb"); fprintf(f, "P6 %u %u 255\n", lw, lh); fwrite(rgb, 3, lw * lh, f); fclose(f); }
    }
    if (wav) fclose(wav); fclose(tr); if (rs) { snprintf(fn, 512, "%s.ram", a[5]); FILE *q = fopen(fn, "wb"); fwrite(get_memory_data(2), 1, rs, q); fclose(q); } return 0;
}
