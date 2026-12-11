// Poeira procedimental: splats gaussianos aditivos num buffer float RGB 4K.
#include <math.h>
#include <stdint.h>
#include <string.h>
typedef struct { float r, th0, z, b, s, hue; } P;
// px: n partículas; par: cx,cy,A,B,ang,t,omega0,S,zH ; dens: mapa 480x270 (0..1); col: 480x270x3 crominância
void render(float *img, int W, int H, const P *px, int n, const float *par,
            const float *dens, const float *col, int dw, int dh) {
  float cx = par[0], cy = par[1], A = par[2], B = par[3], ang = par[4], t = par[5], w0 = par[6], S = par[7], zH = par[8];
  float ca = cosf(ang), sa = sinf(ang);
  for (int i = 0; i < n; i++) {
    float r = px[i].r * S;
    float rr = px[i].r < 0.06f ? 0.06f : px[i].r;
    float om = w0 * powf(0.47f / rr, 1.5f); if (om > 4.f * w0) om = 4.f * w0;
    float th = px[i].th0 + om * t;
    float u = A * r * cosf(th), v = B * r * sinf(th) - zH * px[i].z * S;
    float x = cx + ca * u - sa * v, y = cy + sa * u + ca * v;
    if (x < 2 || y < 2 || x >= W - 3 || y >= H - 3) continue;
    int dx = (int)(x * dw / W), dy = (int)(y * dh / H);
    float d = dens[dy * dw + dx]; if (d <= 0.002f) continue;
    float br = px[i].b * d;
    const float *c = col + 3 * (dy * dw + dx);
    float hot = br > 1.f ? 1.f : br; hot *= 0.45f;
    float cr[3]; for (int k = 0; k < 3; k++) cr[k] = c[k] * (1 - hot) + hot * (k == 0 ? 0.93f : (k == 1 ? 1.0f : 1.07f));
    // tom por partícula (umas mais vermelhas, outras mais amarelas)
    cr[2] *= 1.f + 0.18f * px[i].hue; cr[0] *= 1.f - 0.25f * px[i].hue;
    float s = px[i].s, inv = 1.f / (2 * s * s);
    int R = (int)ceilf(2.5f * s);
    int xi = (int)floorf(x), yi = (int)floorf(y);
    for (int yy = yi - R; yy <= yi + R + 1; yy++) {
      if (yy < 0 || yy >= H) continue;
      float fy = yy - y; fy *= fy;
      for (int xx = xi - R; xx <= xi + R + 1; xx++) {
        if (xx < 0 || xx >= W) continue;
        float fx = xx - x; float g = br * expf(-(fx * fx + fy) * inv);
        float *p = img + 3 * ((size_t)yy * W + xx);
        p[0] += g * cr[0]; p[1] += g * cr[1]; p[2] += g * cr[2];
      }
    }
  }
}
