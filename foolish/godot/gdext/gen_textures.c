// gen_textures.c - Pure C11 port of foolish.cards procedural textures:
//   1. wool_bg.ppm    (exact port of foolish/src/utils/woolPixels.ts)
//   2. wood_btn.ppm   (exact port of foolish/src/components/WoodTexture.tsx)
//   3. fern_title.ppm (exact port of foolish/src/utils/fernFractal.tsx)
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Single deterministic seed (swappable with one line).
static uint64_t g_rng = 0x51A7F001154ULL;
static double rand01(void) {
    g_rng = g_rng * 6364136223846793005ULL + 1442695040888963407ULL;
    return (double)((g_rng >> 11) & ((1ULL << 53) - 1)) / (double)(1ULL << 53);
}

static uint8_t clamp_u8(double v) {
    if (v < 0.0) return 0;
    if (v > 255.0) return 255;
    return (uint8_t)v;
}

static void write_ppm(const char *path, int w, int h, const uint8_t *rgb) {
    FILE *f = fopen(path, "wb");
    if (!f) { perror(path); exit(1); }
    fprintf(f, "P6\n%d %d\n255\n", w, h);
    fwrite(rgb, 1, (size_t)w * (size_t)h * 3, f);
    fclose(f);
}

// 1. Exact port of foolish/src/utils/woolPixels.ts
static void gen_wool(const char *path, int width, int height) {
    uint8_t *data = (uint8_t *)malloc((size_t)width * (size_t)height * 3);
    for (int i = 0; i < width * height; i++) {
        data[i * 3 + 0] = 113;
        data[i * 3 + 1] = 65;
        data[i * 3 + 2] = 27;
    }

    double offsetX = 137.0, offsetY = 241.0;
    double r = 0.0, u = 100.0;
    int h_pass = 1;
    long max_iters = (long)(((double)width * (double)height / (1920.0 * 1080.0)) * 2000000.0);
    long switch_pt = (long)((double)max_iters * 0.4);

    for (long i = 0; i < max_iters; i++) {
        if (i == switch_pt) { h_pass = 0; r = 0.0; }
        double cr = cos(r) * 1000.0;
        double zVal = cr - floor(cr);

        double x, y, size, red_c, grn_c, blu_c;
        if (h_pass) {
            if (i % width == 0) {
                u = zVal * 500.0 + 100.0;
                r += 5.0;
            }
            double phase = sin((double)i / u);
            double dx = sin((double)(i - 1)) + phase * 6.0;
            int a = (int)floor((r + offsetX) / 80.0 + zVal / 4.0);
            int b = (int)floor(((double)(i % height) + offsetY) / 80.0);
            double red = (tan((double)(a ^ b)) > 0.3) ? 100.0 : 0.0;
            x = r + dx;
            y = (double)(i % height);
            red_c = 209.0 + 46.0 * phase + red;
            grn_c = 208.0 + 45.0 * phase - red;
            blu_c = 183.0 + 53.0 * phase - red * 0.5;
            size = 2.0;
        } else {
            if (i % height == 0) {
                u = zVal * 500.0 + 100.0;
                r += 3.0;
            }
            double phase = sin((double)i / u);
            int a = (int)floor((r + offsetY) / 80.0 + zVal / 4.0);
            int b = (int)floor(((double)(i % width) + offsetX) / 80.0);
            double red = (tan((double)(a ^ b)) > 0.3) ? 100.0 : 0.0;
            double dx = 4.0 * sin((double)(i - 1)) + sin((double)i / u) * 4.0;
            x = (double)(i % width);
            y = r + dx;
            red_c = 189.0 + 46.0 * phase + red;
            grn_c = 188.0 + 45.0 * phase - red;
            blu_c = 163.0 + 53.0 * phase - red * 0.5;
            size = 1.4 * (phase + 1.7);
        }

        if (x >= 0.0 && x < width && y >= 0.0 && y < height) {
            int xi = (int)floor(x);
            int yi = (int)floor(y);
            int si = (int)ceil(size);
            double fx = x - (double)xi;
            double fy = y - (double)yi;
            for (int dy = 0; dy < si; dy++) {
                int py = yi + dy;
                if (py < 0 || py >= height) continue;
                for (int dx = 0; dx < si; dx++) {
                    int px = xi + dx;
                    if (px < 0 || px >= width) continue;
                    double dist = fabs((double)dx - fx) + fabs((double)dy - fy);
                    double edge = 1.0 - dist / 4.0;
                    if (edge < 0.1) edge = 0.1;
                    double alpha = edge * 0.99;
                    double inv = 1.0 - alpha;
                    size_t idx = ((size_t)py * (size_t)width + (size_t)px) * 3;
                    data[idx + 0] = clamp_u8(data[idx + 0] * inv + red_c * alpha);
                    data[idx + 1] = clamp_u8(data[idx + 1] * inv + grn_c * alpha);
                    data[idx + 2] = clamp_u8(data[idx + 2] * inv + blu_c * alpha);
                }
            }
        }
    }

    write_ppm(path, width, height, data);
    free(data);
}

// 2. Port of the grain of foolish/src/components/WoodTexture.tsx.
//
// The sweep is one pass from left to right on a canvas one stroke wider than the
// sheet, and the first stroke's width is cut off. The website starts in the middle
// and wraps, which leaves a hard vertical join and a dark, half-painted left edge:
// a plank cropped there shows a cut. Here every column has its full set of strokes,
// so any crop of the sheet is clean.
static void gen_wood(const char *path, int out_width, int height) {
    enum { STROKE = 40 };
    int width = out_width + STROKE;
    float *pix = (float *)malloc((size_t)width * (size_t)height * 3 * sizeof(float));
    for (int i = 0; i < width * height; i++) {
        pix[i * 3 + 0] = 70.0f / 255.0f;
        pix[i * 3 + 1] = 14.0f / 255.0f;
        pix[i * 3 + 2] = 9.0f  / 255.0f;
    }

    // The grain is a function of one phase per row. The website walks 0.001 per row,
    // and its rows cross black growth lines. The phases from 0.232 to 0.906 have none,
    // so the sheet's rows walk only that range.
    const double PHASE_TOP = 0.245, PHASE_BOTTOM = 0.875;
    double offsetX = 140.0;
    int steps = (int)ceil((double)width * 60.0 / 200.0);
    for (int step = 0; step < steps; step++) {
        double T = (double)step / 60.0;
        int xPos = (int)(T * 200.0);
        int rectW = STROKE;
        int xEnd = xPos + rectW;
        if (xEnd > width) xEnd = width;
        double xCenter = (double)xPos + (double)rectW * 0.5;

        for (int I = height - 1; I >= 0; I--) {
            double phase = PHASE_TOP + (PHASE_BOTTOM - PHASE_TOP) * (double)I / (double)(height - 1);
            double b = (T + offsetX * 0.01) / 24.0;
            for (int k = 24; k >= 0; k--) {
                double b2 = (b * b) * 0.5;
                b = cos(phase + cos(b2) * b + 4.0) * b - 2.8;
                if (b > 0.0) {
                    float red   = (float)((b * 120.0) / 255.0);
                    float green = (float)((b * b * 14.0) / 255.0);
                    float blue  = 9.0f / 255.0f;
                    for (int x = xPos; x < xEnd; x++) {
                        size_t idx = ((size_t)I * (size_t)width + (size_t)x) * 3;
                        double dist = fabs((double)x - xCenter) / ((double)rectW * 0.5);
                        double edge = 1.0 - dist * 0.5;
                        if (edge < 0.3) edge = 0.3;
                        float a = (float)(0.1 * edge);
                        float inv = 1.0f - a;
                        pix[idx + 0] = red   * a + pix[idx + 0] * inv;
                        pix[idx + 1] = green * a + pix[idx + 1] * inv;
                        pix[idx + 2] = blue  * a + pix[idx + 2] * inv;
                    }
                }
            }
        }
    }

    // Borderless full-scale wood sheet: buttons crop regions of it at 1:1 scale.
    uint8_t *out = (uint8_t *)malloc((size_t)out_width * (size_t)height * 3);
    for (int y = 0; y < height; y++) {
        for (int x = 0; x < out_width; x++) {
            size_t idx = ((size_t)y * (size_t)width + (size_t)(x + STROKE)) * 3;
            size_t o = ((size_t)y * (size_t)out_width + (size_t)x) * 3;
            out[o + 0] = clamp_u8(pix[idx + 0] * 255.0f);
            out[o + 1] = clamp_u8(pix[idx + 1] * 255.0f);
            out[o + 2] = clamp_u8(pix[idx + 2] * 255.0f);
        }
    }
    write_ppm(path, out_width, height, out);
    free(pix);
    free(out);
}

// 3. Exact port of shared/swift/Textures/FernCardBack.swift & foolish/cards/fern.c (ios mode:
//    1px dots, density 14/px, alpha 0.20 blended over black) + Welcome.tsx 60 deg rotation
//    + typography.css (rgba(35,0,0,0.5) wash over black base).
// The fern on a canvas of cw x ch: `iters` dots, `dot` px square, each `alpha` over what lies under it.
static uint8_t *fern(int cw, int ch, long iters, double alpha, int dot) {
    uint8_t *portrait = (uint8_t *)calloc((size_t)cw * (size_t)ch * 3, 1);

    const double scale = (double)cw / 70.0;
    const double scaleY = 14.0 * scale;
    const double rot_rad = -67.0 * 3.14159265358979323846 / 180.0;
    const double cos_r = cos(rot_rad);
    const double sin_r = sin(rot_rad);
    const double cx_c = (double)cw * 0.5;
    const double cy_c = (double)ch * 0.5;

    static const uint8_t pal[3][3] = {
        { 255, 215, 0 },   // #ffd700 primary
        { 255, 0,   0 },   // #ff0000 secondary (circle1)
        { 189, 120, 0 },   // #bd7800 tertiary  (circle2)
    };
    static const double cum[6] = { 0.01, 0.81, 0.89, 0.97, 0.99, 1.00 };

    double x = 0.0, y = 0.0;
    int prop_color = 0;

    // 20 warmup iterations (exact match to fernFractal.tsx / FernCardBack.swift)
    for (int i = 0; i < 20; i++) {
        double r = rand01();
        int idx = 5;
        for (int j = 0; j < 6; j++) { if (r < cum[j]) { idx = j; break; } }
        double nx = x, ny = y;
        if (idx == 0)      { nx = 0.02317 * x - 0.0013 * y; ny = 0.21422 * y; }
        else if (idx == 1) { nx = 0.789 * x + 0.1533 * y + 0.0617; ny = -0.1877 * x + 0.8734 * y + 2.0; }
        else if (idx == 2) { nx = -0.4556 * x - 0.2832 * y; ny = -0.3847 * x + 0.3305 * y + 1.0; }
        else if (idx == 3) { nx = 0.3 * x + 0.2 * y; ny = -0.2 * x + 0.2 * y; }
        else if (idx == 4) { double a = rand01() * 6.28318530718; double rd = sqrt(rand01()) * 0.4817; nx = 2.803 + rd * cos(a); ny = 0.5296 + rd * sin(a); }
        else               { double a = rand01() * 6.28318530718; double rd = sqrt(rand01()) * 0.2894; nx = -4.5784 + rd * cos(a); ny = 1.4463 + rd * sin(a); }
        x = nx; y = ny;
    }

    const double ia = 1.0 - alpha;
    for (long i = 0; i < iters; i++) {
        double r = rand01();
        int idx = 5;
        for (int j = 0; j < 6; j++) { if (r < cum[j]) { idx = j; break; } }
        double nx = x, ny = y;
        if (idx == 0)      { nx = 0.02317 * x - 0.0013 * y; ny = 0.21422 * y; }
        else if (idx == 1) { nx = 0.789 * x + 0.1533 * y + 0.0617; ny = -0.1877 * x + 0.8734 * y + 2.0; }
        else if (idx == 2) { nx = -0.4556 * x - 0.2832 * y; ny = -0.3847 * x + 0.3305 * y + 1.0; }
        else if (idx == 3) { nx = 0.3 * x + 0.2 * y; ny = -0.2 * x + 0.2 * y; }
        else if (idx == 4) { double a = rand01() * 6.28318530718; double rd = sqrt(rand01()) * 0.4817; nx = 2.803 + rd * cos(a); ny = 0.5296 + rd * sin(a); }
        else               { double a = rand01() * 6.28318530718; double rd = sqrt(rand01()) * 0.2894; nx = -4.5784 + rd * cos(a); ny = 1.4463 + rd * sin(a); }
        x = nx; y = ny;

        double drawX = x, drawY = y;
        if (idx == 4 || idx == 5) {
            double ccx = (idx == 4) ? 2.803 : -4.5784;
            double ccy = (idx == 4) ? 0.5296 : 1.4463;
            double ccr = (idx == 4) ? 0.4817 : 0.2894;
            double a = rand01() * 6.28318530718;
            double rd = sqrt(rand01()) * ccr;
            drawX = ccx + rd * cos(a);
            drawY = ccy + rd * sin(a);
            prop_color = (idx == 4) ? 1 : 2;
        } else if (idx == 0) {
            prop_color = 0;
        }
        if (rand01() < 0.5) {
            drawX = -drawX;
            drawY = -drawY;
        }

        double rx = drawX * cos_r - drawY * sin_r;
        double ry = drawX * sin_r + drawY * cos_r;
        const int left = (int)floor(cx_c + rx * scaleY - (dot - 1) * 0.5);
        const int top = (int)floor(cy_c - ry * scaleY - (dot - 1) * 0.5);
        for (int py = top; py < top + dot; py++) {
            for (int px = left; px < left + dot; px++) {
                if (px < 0 || px >= cw || py < 0 || py >= ch) continue;
                uint8_t *at = portrait + ((size_t)py * (size_t)cw + (size_t)px) * 3;
                for (int c = 0; c < 3; c++) at[c] = clamp_u8(pal[prop_color][c] * alpha + at[c] * ia);
            }
        }
    }

    return portrait;
}

// The card back (CardBack.tsx, fernFractal.tsx): 5,000,000 opaque dots on 1000 x 1400. WebGL
// takes four samples in a pixel, so a dot that lies between pixels colours a part of each.
static void gen_cardback(const char *path) {
    const int w = 1000, h = 1400;
    uint8_t *fine = fern(w * 2, h * 2, 5000000, 1.0, 2);
    uint8_t *out = (uint8_t *)malloc((size_t)w * (size_t)h * 3);
    for (int y = 0; y < h; y++)
        for (int x = 0; x < w; x++)
            for (int c = 0; c < 3; c++) {
                const uint8_t *p = fine + ((size_t)(y * 2) * (size_t)(w * 2) + (size_t)(x * 2)) * 3 + c;
                out[((size_t)y * (size_t)w + (size_t)x) * 3 + (size_t)c] = (uint8_t)((p[0] + p[3] + p[w * 6] + p[w * 6 + 3]) / 4);
            }
    write_ppm(path, w, h, out);
    free(fine);
    free(out);
}

static void gen_title(const char *path, int out_w, int out_h) {
    const int cw = 480;
    const int ch = 672;
    const double cx_c = (double)cw * 0.5;
    const double cy_c = (double)ch * 0.5;
    uint8_t *portrait = fern(cw, ch, (long)cw * ch * 14, 0.20, 1);

    // Rotate 60 deg clockwise (Welcome.tsx FERN_ROTATION_DEG = 60) and apply
    // typography.css dark-red wash: linear-gradient(rgba(35,0,0,0.5)) over black.
    uint8_t *out = (uint8_t *)calloc((size_t)out_w * (size_t)out_h * 3, 1);
    const double t_rad = 60.0 * 3.14159265358979323846 / 180.0;
    const double ct = cos(-t_rad);
    const double st = sin(-t_rad);
    // Zoom slightly (120% in typography.css) so the fern fills the wide title box
    const double inv_zoom = 1.0 / 1.15;
    for (int oy = 0; oy < out_h; oy++) {
        for (int ox = 0; ox < out_w; ox++) {
            double dx = ((double)ox - (double)out_w * 0.5) * inv_zoom;
            double dy = ((double)oy - (double)out_h * 0.5) * inv_zoom;
            int sx = (int)(dx * ct - dy * st + cx_c);
            int sy = (int)(dx * st + dy * ct + cy_c);
            uint8_t r = 0, g = 0, b = 0;
            if (sx >= 0 && sx < cw && sy >= 0 && sy < ch) {
                size_t sidx = ((size_t)sy * (size_t)cw + (size_t)sx) * 3;
                r = portrait[sidx + 0];
                g = portrait[sidx + 1];
                b = portrait[sidx + 2];
            }
            size_t oidx = ((size_t)oy * (size_t)out_w + (size_t)ox) * 3;
            out[oidx + 0] = clamp_u8((double)r * 0.5 + 35.0 * 0.5);
            out[oidx + 1] = clamp_u8((double)g * 0.5);
            out[oidx + 2] = clamp_u8((double)b * 0.5);
        }
    }
    write_ppm(path, out_w, out_h, out);
    free(portrait);
    free(out);
}

int main(void) {
    gen_wool("/tmp/wool_bg.ppm", 1280, 720);
    gen_wood("/tmp/wood_sheet.ppm", 1920, 1080);
    gen_title("/tmp/fern_title.ppm", 900, 320);
    gen_cardback("/tmp/fern_cardback.ppm");
    printf("ok gen_textures: wool_bg (1280x720), wood_sheet (1920x1080), fern_title (900x320), fern_cardback (1000x1400)\n");
    return 0;
}
