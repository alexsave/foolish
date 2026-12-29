// qr.c - see qr.h.
#include "qr.h"

#include <stdlib.h>
#include <string.h>

static const char ALNUM[] = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:";

// Level L is one block for each of these versions.
static const int DATA_BYTES[6] = { 0, 19, 34, 55, 80, 108 };
static const int ECC_BYTES[6]  = { 0, 7, 10, 15, 20, 26 };

typedef struct {
    int     n;
    uint8_t m[QR_SIZE_MAX][QR_SIZE_MAX];       // [y][x]
    uint8_t fixed[QR_SIZE_MAX][QR_SIZE_MAX];   // a function module: no data, no mask
} Qr;

static uint8_t gf_mul(uint8_t a, uint8_t b) {
    int z = 0;
    for (int i = 7; i >= 0; i--) {
        z = (z << 1) ^ ((z >> 7) * 0x11D);
        z ^= ((b >> i) & 1) * a;
    }
    return (uint8_t)z;
}

static void ecc_of(const uint8_t *data, int n, int degree, uint8_t *out) {
    uint8_t gen[32] = { 0 };
    gen[degree - 1] = 1;
    uint8_t root = 1;
    for (int i = 0; i < degree; i++) {
        for (int j = 0; j < degree; j++) {
            gen[j] = gf_mul(gen[j], root);
            if (j + 1 < degree) gen[j] ^= gen[j + 1];
        }
        root = gf_mul(root, 2);
    }
    memset(out, 0, (size_t)degree);
    for (int i = 0; i < n; i++) {
        const uint8_t f = data[i] ^ out[0];
        memmove(out, out + 1, (size_t)degree - 1);
        out[degree - 1] = 0;
        for (int j = 0; j < degree; j++) out[j] ^= gf_mul(gen[j], f);
    }
}

static void put_fixed(Qr *q, int x, int y, int dark) {
    if (x < 0 || y < 0 || x >= q->n || y >= q->n) return;
    q->m[y][x] = (uint8_t)(dark != 0);
    q->fixed[y][x] = 1;
}

static void put_square(Qr *q, int cx, int cy, int radius, int light_ring) {
    for (int dy = -radius; dy <= radius; dy++)
        for (int dx = -radius; dx <= radius; dx++) {
            const int d = abs(dx) > abs(dy) ? abs(dx) : abs(dy);
            put_fixed(q, cx + dx, cy + dy, d != light_ring && d != 4);
        }
}

static void put_format(Qr *q, int mask) {
    const int data = 1 << 3 | mask;            // level L is 01
    int rem = data;
    for (int i = 0; i < 10; i++) rem = (rem << 1) ^ ((rem >> 9) * 0x537);
    const int bits = (data << 10 | rem) ^ 0x5412;
#define BIT(i) ((bits >> (i)) & 1)
    for (int i = 0; i <= 5; i++) put_fixed(q, 8, i, BIT(i));
    put_fixed(q, 8, 7, BIT(6));
    put_fixed(q, 8, 8, BIT(7));
    put_fixed(q, 7, 8, BIT(8));
    for (int i = 9; i < 15; i++) put_fixed(q, 14 - i, 8, BIT(i));
    for (int i = 0; i < 8; i++)  put_fixed(q, q->n - 1 - i, 8, BIT(i));
    for (int i = 8; i < 15; i++) put_fixed(q, 8, q->n - 15 + i, BIT(i));
    put_fixed(q, 8, q->n - 8, 1);
#undef BIT
}

static void apply_mask(Qr *q, int mask) {
    for (int y = 0; y < q->n; y++)
        for (int x = 0; x < q->n; x++) {
            int inv = 0;
            switch (mask) {
                case 0: inv = (x + y) % 2 == 0; break;
                case 1: inv = y % 2 == 0; break;
                case 2: inv = x % 3 == 0; break;
                case 3: inv = (x + y) % 3 == 0; break;
                case 4: inv = (x / 3 + y / 2) % 2 == 0; break;
                case 5: inv = x * y % 2 + x * y % 3 == 0; break;
                case 6: inv = (x * y % 2 + x * y % 3) % 2 == 0; break;
                default: inv = ((x + y) % 2 + x * y % 3) % 2 == 0; break;
            }
            if (!q->fixed[y][x]) q->m[y][x] ^= (uint8_t)inv;
        }
}

// Finder-like patterns that end at the newest run: 1:1:3:1:1 with 4 light on a side.
static int finders(const int h[7]) {
    const int n = h[1];
    const int core = n > 0 && h[2] == n && h[3] == n * 3 && h[4] == n && h[5] == n;
    return (core && h[0] >= n * 4 && h[6] >= n) + (core && h[6] >= n * 4 && h[0] >= n);
}

static void push_run(int h[7], int run, int n) {
    if (h[0] == 0) run += n;                   // the light border before the first run
    memmove(h + 1, h, 6 * sizeof h[0]);
    h[0] = run;
}

static int penalty(const Qr *q) {
    const int n = q->n;
    int score = 0, dark = 0;
    for (int axis = 0; axis < 2; axis++)
        for (int a = 0; a < n; a++) {
            int color = 0, run = 0, h[7] = { 0 };
            for (int b = 0; b < n; b++) {
                const int c = axis ? q->m[b][a] : q->m[a][b];
                if (c == color) {
                    run++;
                    if (run == 5) score += 3;
                    else if (run > 5) score++;
                } else {
                    push_run(h, run, n);
                    if (!color) score += finders(h) * 40;
                    color = c;
                    run = 1;
                }
            }
            if (color) { push_run(h, run, n); run = 0; }
            push_run(h, run + n, n);           // the light border after the last run
            score += finders(h) * 40;
        }
    for (int y = 0; y < n; y++)
        for (int x = 0; x < n; x++) {
            dark += q->m[y][x];
            if (x + 1 < n && y + 1 < n && q->m[y][x] == q->m[y][x + 1] && q->m[y][x] == q->m[y + 1][x]
                && q->m[y][x] == q->m[y + 1][x + 1]) score += 3;
        }
    const int total = n * n;
    return score + ((abs(dark * 20 - total * 10) + total - 1) / total - 1) * 10;
}

typedef struct { uint8_t b[160]; int n; } Bits;

static void add_bits(Bits *b, int v, int count) {
    for (int i = count - 1; i >= 0; i--, b->n++) b->b[b->n / 8] |= (uint8_t)(((v >> i) & 1) << (7 - b->n % 8));
}

int qr_encode(const char *text, uint8_t out[QR_SIZE_MAX * QR_SIZE_MAX]) {
    const int len = text ? (int)strlen(text) : 0;
    if (len == 0) return -1;
    const int need = 4 + 9 + len / 2 * 11 + len % 2 * 6;
    int ver = 1;
    while (ver <= 5 && need > DATA_BYTES[ver] * 8) ver++;
    if (ver > 5) return -1;

    Bits b = { .n = 0 };
    add_bits(&b, 2, 4);                        // the alphanumeric mode
    add_bits(&b, len, 9);
    for (int i = 0; i < len; i += 2) {
        const char *c0 = strchr(ALNUM, text[i]);
        const char *c1 = i + 1 < len ? strchr(ALNUM, text[i + 1]) : ALNUM;
        if (!c0 || !c1) return -1;
        if (i + 1 < len) add_bits(&b, (int)(c0 - ALNUM) * 45 + (int)(c1 - ALNUM), 11);
        else             add_bits(&b, (int)(c0 - ALNUM), 6);
    }
    const int cap = DATA_BYTES[ver] * 8;
    add_bits(&b, 0, cap - b.n < 4 ? cap - b.n : 4);
    add_bits(&b, 0, (8 - b.n % 8) % 8);
    for (int pad = 0xEC; b.n < cap; pad ^= 0xEC ^ 0x11) add_bits(&b, pad, 8);
    ecc_of(b.b, DATA_BYTES[ver], ECC_BYTES[ver], b.b + DATA_BYTES[ver]);
    const int n_bits = (DATA_BYTES[ver] + ECC_BYTES[ver]) * 8;

    Qr q;
    memset(&q, 0, sizeof q);
    q.n = ver * 4 + 17;
    for (int i = 0; i < q.n; i++) {
        put_fixed(&q, 6, i, i % 2 == 0);
        put_fixed(&q, i, 6, i % 2 == 0);
    }
    put_square(&q, 3, 3, 4, 2);
    put_square(&q, q.n - 4, 3, 4, 2);
    put_square(&q, 3, q.n - 4, 4, 2);
    if (ver > 1) put_square(&q, q.n - 7, q.n - 7, 2, 1);
    put_format(&q, 0);                         // holds the format's place while the data goes in

    int at = 0;
    for (int right = q.n - 1; right >= 1; right -= 2) {
        if (right == 6) right = 5;
        for (int v = 0; v < q.n; v++)
            for (int j = 0; j < 2; j++) {
                const int x = right - j;
                const int y = ((right + 1) & 2) == 0 ? q.n - 1 - v : v;
                if (!q.fixed[y][x] && at < n_bits) {
                    q.m[y][x] = (uint8_t)((b.b[at / 8] >> (7 - at % 8)) & 1);
                    at++;
                }
            }
    }
    int best = 0, best_score = -1;
    for (int mask = 0; mask < 8; mask++) {
        apply_mask(&q, mask);
        put_format(&q, mask);
        const int s = penalty(&q);
        if (best_score < 0 || s < best_score) { best = mask; best_score = s; }
        apply_mask(&q, mask);
    }
    apply_mask(&q, best);
    put_format(&q, best);
    for (int y = 0; y < q.n; y++)
        for (int x = 0; x < q.n; x++) out[y * q.n + x] = q.m[y][x];
    return q.n;
}
