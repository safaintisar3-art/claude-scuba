"""Draw a rainy-window night scene in code and encode a short looping segment.

Scene: looking out of a dark room through a rain-covered window at blurred
city lights, with a warm table lamp glowing in the lower-left corner.
Motion is minimal on purpose (a few lights breathe slowly, two drops slide
down the glass), and everything repeats exactly every SEGMENT seconds, so the
segment can be repeated with ffmpeg's concat demuxer without re-encoding.

Outputs: the encoded segment (.mp4) and a still frame (.png) for the thumbnail.
"""
import argparse
import subprocess

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

W, H = 1920, 1080
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

# Window geometry (pixels)
FRAME_L, FRAME_R, FRAME_T, SILL_Y = 70, 1850, 55, 955
MULLION_X, MULLION_HALF = 1235, 16
TRANSOM_Y, TRANSOM_HALF = 360, 13
LAMP = (255, 820)  # centre of the lampshade


def soft_disc(cx, cy, r, feather=1.2):
    """Return (y-slice, x-slice, alpha, normalized distance) for a disc."""
    x0, x1 = int(max(cx - r - 3, 0)), int(min(cx + r + 4, W))
    y0, y1 = int(max(cy - r - 3, 0)), int(min(cy + r + 4, H))
    if x0 >= x1 or y0 >= y1:
        return None
    yy, xx = YY[y0:y1, x0:x1], XX[y0:y1, x0:x1]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    a = np.clip((r - d) / feather + 0.5, 0, 1)
    return slice(y0, y1), slice(x0, x1), a, d / max(r, 1e-3)


def glass_mask():
    m = ((XX > FRAME_L) & (XX < FRAME_R) & (YY > FRAME_T) & (YY < SILL_Y)).astype(np.float32)
    m[:, MULLION_X - MULLION_HALF:MULLION_X + MULLION_HALF] = 0
    m[TRANSOM_Y - TRANSOM_HALF:TRANSOM_Y + TRANSOM_HALF, :] = 0
    return gaussian_filter(m, 1.0)


def bokeh(img, cx, cy, r, color, strength):
    s = soft_disc(cx, cy, r, feather=max(2.0, r * 0.08))
    if s is None:
        return
    ys, xs, a, nd = s
    shape = (0.75 + 0.25 * np.clip(nd, 0, 1) ** 6) * a  # slight bright rim
    img[ys, xs] += strength * shape[..., None] * np.asarray(color, np.float32)


def outside_scene(rng):
    img = np.zeros((H, W, 3), np.float32)
    # sky: deep blue at the top, hazy warm city glow near the horizon
    t = np.clip(YY / 620, 0, 1)[..., None]
    top = np.array([0.012, 0.018, 0.045], np.float32)
    hor = np.array([0.085, 0.075, 0.11], np.float32)
    img[:] = top * (1 - t) + hor * t
    glow = np.exp(-((YY - 560) / 260) ** 2)[..., None] * np.array([0.06, 0.035, 0.03], np.float32)
    img += glow

    # building silhouettes with lit windows (will be thrown out of focus)
    bld = np.zeros((H, W), np.float32)
    lights = np.zeros((H, W, 3), np.float32)
    x = -40
    while x < W + 40:
        bw = int(rng.uniform(70, 220))
        top_y = int(rng.uniform(300, 620))
        bld[top_y:, max(x, 0):max(x + bw, 0)] = 1
        for wy in range(top_y + 14, H, 26):
            for wx in range(x + 10, x + bw - 12, 22):
                if 0 <= wx < W - 10 and rng.random() < 0.28:
                    c = [(1.0, 0.72, 0.38), (1.0, 0.85, 0.6), (0.75, 0.85, 1.0)][rng.choice(3, p=[0.55, 0.3, 0.15])]
                    lights[wy:wy + 9, wx:wx + 8] += np.array(c, np.float32) * rng.uniform(0.25, 0.8)
        x += bw + int(rng.uniform(-10, 25))
    bld = gaussian_filter(bld, 14)[..., None]
    img = img * (1 - 0.75 * bld) + bld * np.array([0.015, 0.016, 0.03], np.float32)
    for c in range(3):
        img[..., c] += gaussian_filter(lights[..., c], 9) * 1.6

    # big out-of-focus city lights (bokeh)
    palette = [((1.0, 0.60, 0.25), 0.40), ((1.0, 0.82, 0.55), 0.25), ((0.6, 0.75, 1.0), 0.12),
               ((1.0, 0.32, 0.22), 0.10), ((1.0, 0.95, 0.85), 0.07)]
    cols = [p[0] for p in palette]
    probs = np.array([p[1] for p in palette]); probs /= probs.sum()
    discs = []
    for _ in range(120):
        cx = rng.uniform(-40, W + 40)
        cy = rng.normal(650, 120)
        r = rng.uniform(10, 46) * (1 + 0.35 * (cy > 720))
        col = cols[rng.choice(len(cols), p=probs)]
        st = rng.uniform(0.06, 0.28) * rng.choice([1.0, 0.5], p=[0.6, 0.4])
        discs.append((cx, cy, r, col, st))
        bokeh(img, cx, cy, r, col, st)
    # a row of street lamps receding into the distance
    for i in range(9):
        cx = 1350 + i * 70 - i * i * 3.0
        cy = 610 + i * 6
        bokeh(img, cx, cy, 40 - i * 3, (1.0, 0.66, 0.3), 0.35 - i * 0.025)
    return img, discs


def draw_drop(glass, src, cx, cy, r, rng, elong=1.0, warm=1.0):
    """A water drop: tiny inverted wide-angle image of the scene, dark rim, highlight."""
    rx, ry = r, r * elong
    x0, x1 = int(max(cx - rx - 2, 0)), int(min(cx + rx + 3, W))
    y0, y1 = int(max(cy - ry - 2, 0)), int(min(cy + ry + 3, H))
    if x0 >= x1 or y0 >= y1:
        return
    yy, xx = YY[y0:y1, x0:x1], XX[y0:y1, x0:x1]
    dx, dy = (xx - cx) / rx, (yy - cy) / ry
    d = np.sqrt(dx * dx + dy * dy)
    a = np.clip((1 - d) * r / 1.1 + 0.5, 0, 1)
    if a.max() <= 0:
        return
    # refraction: inverted, demagnified view of a wide patch behind the drop
    k = 9.0 + 3 * r
    sx = np.clip(cx - dx * k * 1.15, 0, W - 1)
    sy = np.clip(cy - dy * k * 0.9 - 25, 0, H - 1)
    inner = np.stack([map_coordinates(src[..., c], [sy.ravel(), sx.ravel()], order=1).reshape(sx.shape)
                      for c in range(3)], -1)
    inner *= 1.15
    rim = np.clip((d - 0.55) / 0.45, 0, 1) ** 1.6       # dark edge (total internal reflection)
    col = inner * (1 - 0.7 * rim[..., None])
    # warm highlight on the lamp side (lower-left) and a small cool one top-right
    hl = np.exp(-(((dx + 0.38) ** 2 + (dy - 0.32) ** 2) / 0.045))
    hl2 = np.exp(-(((dx - 0.35) ** 2 + (dy + 0.4) ** 2) / 0.02))
    col += (hl[..., None] * np.array([0.9, 0.55, 0.28], np.float32) * 0.55 * warm
            + hl2[..., None] * np.array([0.5, 0.55, 0.65], np.float32) * 0.25)
    a3 = a[..., None]
    glass[y0:y1, x0:x1] = glass[y0:y1, x0:x1] * (1 - a3) + col * a3


def interior(rng):
    """Window frame, sill, lamp and the warm light they catch. Returns (color, alpha)."""
    col = np.zeros((H, W, 3), np.float32)
    alpha = 1 - glass_mask()
    wall = np.array([0.028, 0.02, 0.018], np.float32)
    col[:] = wall
    # warm light falloff from the lamp
    r = np.sqrt((XX - LAMP[0]) ** 2 + ((YY - LAMP[1]) * 1.15) ** 2)
    lampl = (np.exp(-r / 380) * 1.0 + np.exp(-r / 900) * 0.35)[..., None]
    warm = np.array([1.0, 0.58, 0.28], np.float32)
    col += lampl * warm * 0.42
    # lit inner edges of the frame and mullions (bevels facing the lamp)
    bevel = np.zeros((H, W), np.float32)
    bevel[FRAME_T:SILL_Y, FRAME_L - 6:FRAME_L] = 1
    bevel[FRAME_T:SILL_Y, MULLION_X - MULLION_HALF:MULLION_X - MULLION_HALF + 5] = 1
    bevel[TRANSOM_Y + TRANSOM_HALF - 4:TRANSOM_Y + TRANSOM_HALF, FRAME_L:FRAME_R] = 1
    bevel[SILL_Y:SILL_Y + 8, :] = 1.6
    col += gaussian_filter(bevel, 1.5)[..., None] * lampl * warm * 0.9
    # windowsill: wood grain catching the light
    sill = (YY >= SILL_Y).astype(np.float32)
    grain = 0.85 + 0.15 * np.sin(XX / 37 + 3 * np.sin(XX / 211) + YY / 9)
    col += (sill * grain)[..., None] * lampl * np.array([0.55, 0.3, 0.14], np.float32) * 0.9
    # the lamp: glowing fabric shade on a dark base, slightly out of focus
    lamp = np.zeros((H, W, 3), np.float32)
    la = np.zeros((H, W), np.float32)
    cx, cy = LAMP
    top_y, bot_y = cy - 120, cy + 70
    t = np.clip((YY - top_y) / (bot_y - top_y), 0, 1)
    half = 85 + 70 * t
    shade = ((YY >= top_y) & (YY <= bot_y) & (np.abs(XX - cx) <= half)).astype(np.float32)
    shade_col = np.array([1.0, 0.6, 0.3], np.float32) * (0.75 + 0.45 * t)[..., None] \
        * (1 - 0.35 * (np.abs(XX - cx) / half) ** 2)[..., None]
    lamp += shade[..., None] * shade_col
    la = np.maximum(la, shade)
    base = ((YY > bot_y) & (YY < SILL_Y + 60) & (np.abs(XX - cx) < 14 + 0.8 * np.clip(YY - SILL_Y, 0, 60))).astype(np.float32)
    lamp += base[..., None] * np.array([0.06, 0.035, 0.02], np.float32)
    la = np.maximum(la, base)
    for c in range(3):
        lamp[..., c] = gaussian_filter(lamp[..., c], 4)
    la = gaussian_filter(la, 4)
    return col, alpha, lampl, lamp, la


def build(rng):
    outside, discs = outside_scene(rng)
    view = gaussian_filter(outside, (3, 3, 0))  # softens building edges a bit more
    # fogged glass: faint grey-blue haze, thicker toward the bottom
    fog = (0.03 + 0.05 * np.clip((YY - 500) / 500, 0, 1))[..., None]
    glass = view * 0.88 + fog * np.array([0.5, 0.55, 0.7], np.float32)

    # wet trails where drops have already run down
    trails = np.zeros((H, W), np.float32)
    for _ in range(26):
        x = rng.uniform(FRAME_L + 20, FRAME_R - 20)
        y0 = rng.uniform(FRAME_T, SILL_Y - 200)
        y1 = min(SILL_Y, y0 + rng.uniform(150, 600))
        ys = np.arange(int(y0), int(y1))
        xs = x + 6 * np.sin(ys / rng.uniform(40, 90) + rng.uniform(0, 6)) + np.cumsum(rng.normal(0, 0.25, len(ys)))
        for yv, xv in zip(ys, xs):
            xi = int(xv)
            if 2 <= xi < W - 3:
                trails[yv, xi - 2:xi + 3] += np.array([0.3, 0.8, 1.0, 0.8, 0.3])
    trails = gaussian_filter(np.clip(trails, 0, 1), 1.2)[..., None]
    glass = glass * (1 - 0.35 * trails) + trails * view * 0.5 + trails * 0.012

    # thousands of drops: mostly tiny, some medium, a few big
    sizes = np.concatenate([rng.uniform(1.4, 3.5, 2600), rng.uniform(3.5, 7.5, 650), rng.uniform(7.5, 15, 70)])
    for r in sizes:
        cx, cy = rng.uniform(FRAME_L, FRAME_R), rng.uniform(FRAME_T, SILL_Y)
        warm = float(np.exp(-np.hypot(cx - LAMP[0], cy - LAMP[1]) / 700)) * 1.6 + 0.25
        draw_drop(glass, view, cx, cy, r, rng, elong=rng.uniform(1.0, 1.25), warm=warm)

    inside, alpha, lampl, lamp, la = interior(rng)
    gm = glass_mask()[..., None]
    # reflection of the warm room in the glass
    glass += lampl * np.array([1.0, 0.58, 0.28], np.float32) * 0.07
    img = glass * gm + inside * (1 - gm)
    img = img * (1 - la[..., None]) + lamp  # the lamp stands in front of the window
    # lamp halo over everything (light scattered in the lens)
    rr = np.sqrt((XX - LAMP[0]) ** 2 + (YY - (LAMP[1] - 20)) ** 2)
    img += (np.exp(-(rr / 230) ** 2) * 0.35 + np.exp(-rr / 600) * 0.12)[..., None] * np.array([1.0, 0.62, 0.32], np.float32)
    return img, view, discs


def finish(img, dither):
    vig = 1 - 0.38 * (((XX - W / 2) / (W / 2)) ** 2 + ((YY - H / 2) / (H / 2)) ** 2) ** 1.3
    x = img * vig[..., None]
    x = x / (1 + 0.55 * x)                    # gentle tone curve, no clipping
    x = np.clip(x, 0, 1) ** (1 / 1.15)
    return np.clip(x * 255 + dither, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=30)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", required=True)
    ap.add_argument("--still", required=True)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)

    base, view, discs = build(rng)
    gm = glass_mask()[..., None]
    dither = rng.uniform(-0.5, 0.5, (H, W, 1)).astype(np.float32)

    # breathing lights: a handful of bokeh discs on two slow layers
    layers = [np.zeros((H, W, 3), np.float32) for _ in range(3)]
    for i, (cx, cy, r, col, st) in enumerate(discs[:60]):
        bokeh(layers[i % 3], cx, cy, r, col, st * 0.35)
    layers = [l * gm for l in layers]
    n = a.seconds * a.fps
    phases = rng.uniform(0, 2 * np.pi, 3)
    cycles = [1, 2, 3]  # whole cycles per segment -> seamless repeat

    # two drops sliding slowly down the glass, fading in and out
    sliders = [(520, 130, 600, 6.5, 0.0), (1560, 420, 470, 5.5, 0.5)]

    Image = __import__("PIL.Image", fromlist=["Image"])
    Image.fromarray(finish(base, dither)).save(a.still)

    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(a.fps), "-i", "-",
           "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-tune", "film",
           "-g", str(n), "-keyint_min", str(n), "-pix_fmt", "yuv420p", "-movflags", "+faststart", a.out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        ph = f / n
        img = base.copy()
        for k, layer in enumerate(layers):
            img += layer * np.float32(np.sin(2 * np.pi * (cycles[k] * ph) + phases[k]))
        for x0, y0, dist, r, off in sliders:
            u = (ph + off) % 1.0
            fade = np.sin(np.pi * u) ** 2
            if fade < 0.02:
                continue
            cx = x0 + 4 * np.sin(u * 9)
            cy = y0 + dist * u
            # a temporary layer so the drop fades smoothly
            tmp = img.copy()
            draw_drop(tmp, view, cx, cy, r, rng=None, elong=1.3, warm=0.8)
            img = img * (1 - fade) + tmp * fade
        p.stdin.write(finish(img, dither).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    print("wrote", a.out, a.still)


if __name__ == "__main__":
    main()
