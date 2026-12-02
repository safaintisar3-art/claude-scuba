"""Drawing helpers: easing, gradients, anti-aliased sprites, text, captions."""
import functools
import math
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30

FONTS = {
    "black": "/usr/share/fonts/opentype/inter/Inter-Black.otf",
    "xbold": "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
    "bold": "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
    "semi": "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf",
    "regular": "/usr/share/fonts/opentype/inter/Inter-Regular.otf",
    "display": "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf",
    "mono": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-ExtraBold.ttf",
    "monoreg": "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf",
    "serif": "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "serifit": "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf",
    "sans": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
}


@functools.lru_cache(maxsize=256)
def font(name, size):
    return ImageFont.truetype(FONTS.get(name, name), int(size))


# ---------------------------------------------------------------- timing / easing

def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def prog(t, t0, d):
    """0..1 progress of t through [t0, t0+d]."""
    return clamp((t - t0) / d) if d > 0 else float(t >= t0)


def ease_out(x):
    return 1 - (1 - x) ** 3


def ease_in(x):
    return x ** 3


def ease_io(x):
    return 3 * x * x - 2 * x * x * x


def ease_back(x, s=1.7):
    x -= 1
    return x * x * ((s + 1) * x + s) + 1


def lerp(a, b, k):
    return a + (b - a) * k


def mix_col(c1, c2, k):
    return tuple(int(lerp(a, b, k)) for a, b in zip(c1, c2))


def shake(t, amp, seed=0, freq=24):
    if amp <= 0:
        return 0, 0
    return (amp * math.sin(t * freq * 1.3 + seed) * math.sin(t * 7.1 + seed * 2),
            amp * math.cos(t * freq + seed * 3) * math.sin(t * 5.3 + seed))


def hash01(*a):
    """Deterministic pseudo-random 0..1."""
    x = math.sin(sum((i + 1) * 12.9898 * v for i, v in enumerate(a)) + 78.233) * 43758.5453
    return x - math.floor(x)


# ---------------------------------------------------------------- image helpers

@functools.lru_cache(maxsize=64)
def vgrad(w, h, top, bottom):
    a = np.linspace(0, 1, h)[:, None, None]
    arr = (np.array(top)[None, None, :] * (1 - a) + np.array(bottom)[None, None, :] * a)
    arr = np.broadcast_to(arr, (h, w, 3)).astype(np.uint8)
    return Image.fromarray(np.ascontiguousarray(arr), "RGB")


@functools.lru_cache(maxsize=16)
def vignette(w, h, strength=0.75, color=(0, 0, 0), inner=0.35):
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    a = np.clip((d - inner) / (1 - inner), 0, 1) ** 1.6 * strength
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


@functools.lru_cache(maxsize=16)
def radial(w, h, color, radius, alpha=1.0, power=1.5):
    """Soft radial glow sprite of size (w, h)."""
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - w / 2) / radius) ** 2 + ((y - h / 2) / radius) ** 2)
    a = np.clip(1 - d, 0, 1) ** power * alpha
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


@functools.lru_cache(maxsize=8)
def _grain_frames(w, h, amount):
    rng = np.random.default_rng(3)
    out = []
    for _ in range(6):
        n = rng.normal(0, amount, (h // 2, w // 2))
        n = np.clip(128 + n, 0, 255).astype(np.uint8)
        out.append(Image.fromarray(n, "L").resize((w, h), Image.NEAREST))
    return out


def grain(img, t, amount=18):
    """Add animated film grain (returns new RGB image)."""
    g = np.asarray(_grain_frames(img.width, img.height, amount)[int(t * FPS) % 6], np.int16) - 128
    a = np.asarray(img, np.int16) + g[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


_SPRITES = {}


def sprite(key, w, h, fn, ss=3):
    """Cached anti-aliased RGBA sprite: fn(draw, s) draws at ss-times scale; s(x) scales a coord."""
    k = (key, w, h)
    if k not in _SPRITES:
        big = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(big)
        fn(d, lambda v: v * ss, big)
        _SPRITES[k] = big.resize((w, h), Image.LANCZOS)
    return _SPRITES[k]


def paste(dst, src, x, y, anchor="mm", scale=1.0, alpha=1.0, rot=0.0):
    """Alpha-paste src onto dst (RGB or RGBA) at (x, y) with anchor, scale, opacity, rotation."""
    if src is None or alpha <= 0.003 or scale <= 0.01:
        return
    s = src
    if scale != 1.0:
        s = s.resize((max(1, int(s.width * scale)), max(1, int(s.height * scale))), Image.BILINEAR)
    if rot:
        s = s.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1.0:
        a = s.getchannel("A").point(lambda v: int(v * alpha))
        s = s.copy()
        s.putalpha(a)
    ox = {"l": 0, "m": s.width / 2, "r": s.width}[anchor[0]]
    oy = {"t": 0, "m": s.height / 2, "b": s.height}[anchor[1]]
    dst.paste(s, (int(round(x - ox)), int(round(y - oy))), s)


def overlay(dst, color, alpha):
    if alpha <= 0:
        return dst
    return Image.blend(dst, Image.new("RGB", dst.size, color), clamp(alpha))


@functools.lru_cache(maxsize=512)
def text_sprite(text, fname, size, fill=(255, 255, 255), stroke=0, stroke_fill=(0, 0, 0),
                shadow=0, spacing=0):
    f = font(fname, size)
    lines = text.split("\n")
    pad = stroke + shadow + 8
    bbs = [f.getbbox(l or " ", stroke_width=stroke) for l in lines]
    lh = int(size * 1.15) + spacing
    w = max(b[2] - b[0] for b in bbs) + pad * 2
    h = lh * len(lines) + pad * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lines):
        bw = bbs[i][2] - bbs[i][0]
        x = (w - bw) / 2 - bbs[i][0]
        y = pad + i * lh
        if shadow:
            d.text((x + shadow, y + shadow), l, font=f, fill=(0, 0, 0, 160),
                   stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
        d.text((x, y), l, font=f, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill)
    return img


def wrap(text, fname, size, maxw):
    f = font(fname, size)
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if f.getlength(trial) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def rrect(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


# ---------------------------------------------------------------- captions

CAPTION_STYLES = {
    # classic big word-by-word captions
    "pop": dict(font="black", size=96, fill=(255, 255, 255), hl=(255, 222, 40), stroke=11,
                stroke_fill=(0, 0, 0), upper=True, y=1330, maxw=900, box=None, max_words=3),
    # storybook: cream serif with soft dark plate
    "storybook": dict(font="serif", size=86, fill=(255, 244, 220), hl=(255, 176, 60), stroke=6,
                      stroke_fill=(30, 18, 40), upper=False, y=1440, maxw=920, box=(20, 12, 30, 150),
                      max_words=5),
    # notebook: black marker text with yellow highlighter on current word
    "notebook": dict(font="black", size=84, fill=(25, 25, 40), hl=(25, 25, 40), stroke=0,
                     stroke_fill=(0, 0, 0), upper=False, y=1460, maxw=900, box=(255, 255, 255, 235),
                     max_words=4, marker=(255, 236, 60)),
    # security cam: monospace, terminal green-white
    "cam": dict(font="mono", size=72, fill=(235, 255, 235), hl=(120, 255, 140), stroke=7,
                stroke_fill=(0, 20, 0), upper=True, y=1380, maxw=920, box=None, max_words=3),
    # chat: narration card
    "chat": dict(font="xbold", size=86, fill=(255, 255, 255), hl=(120, 200, 255), stroke=0,
                 stroke_fill=(0, 0, 0), upper=False, y=1390, maxw=880, box=(15, 15, 22, 225),
                 max_words=5),
}


def chunk_words(words, max_words, max_chars=18):
    """Group timed words into caption chunks, breaking at punctuation."""
    chunks, cur = [], []
    for w in words:
        if cur and len(" ".join(x[0] for x in cur + [w])) > max_chars:
            chunks.append(cur)
            cur = []
        cur.append(w)
        if len(cur) >= max_words or re.search(r"[.!?,…]$", w[0]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


class Captioner:
    def __init__(self, timeline, style="pop", only=None, y=None):
        self.st = dict(CAPTION_STYLES[style])
        if y is not None:
            self.st["y"] = y
        self.entries = []   # (start, end, words)
        for it in timeline.items:
            if not it.words or not it.line.caption:
                continue
            if only and it.line.id not in only:
                continue
            ch = chunk_words(it.words, self.st["max_words"])
            for i, c in enumerate(ch):
                s = c[0][1]
                e = ch[i + 1][0][1] if i + 1 < len(ch) else it.end + 0.25
                self.entries.append((s, e, c))
        self._cache = {}

    def chunk_at(self, t):
        for s, e, c in self.entries:
            if s <= t < e:
                return s, e, c
        return None

    def _render(self, words, hl):
        key = (tuple(w[0] for w in words), hl)
        if key in self._cache:
            return self._cache[key]
        st = self.st
        tx = [w[0].upper() if st["upper"] else w[0] for w in words]
        size = st["size"]
        f = font(st["font"], size)
        while f.getlength(" ".join(tx)) > st["maxw"] * 1.9 and size > 40:
            size -= 4
            f = font(st["font"], size)
        # wrap into lines
        lines, cur = [], []
        for i, w in enumerate(tx):
            if cur and f.getlength(" ".join(tx[j] for j in cur + [i])) > st["maxw"]:
                lines.append(cur)
                cur = []
            cur.append(i)
        lines.append(cur)
        stroke = st["stroke"]
        lh = int(size * 1.18)
        pad_x, pad_y = (40, 26) if st["box"] else (stroke + 6, stroke + 6)
        widths = [f.getlength(" ".join(tx[j] for j in l)) for l in lines]
        Wd = int(max(widths) + pad_x * 2 + stroke * 2)
        Hd = int(lh * len(lines) + pad_y * 2 + stroke)
        img = Image.new("RGBA", (Wd, Hd), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if st["box"]:
            d.rounded_rectangle((0, 0, Wd - 1, Hd - 1), 34, fill=st["box"])
        space = f.getlength(" ")
        for li, l in enumerate(lines):
            x = (Wd - widths[li]) / 2
            y = pad_y + li * lh
            for j in l:
                wlen = f.getlength(tx[j])
                if j == hl and st.get("marker"):
                    d.rounded_rectangle((x - 8, y + size * 0.12, x + wlen + 8, y + size * 1.12), 10,
                                        fill=st["marker"])
                col = st["hl"] if j == hl else st["fill"]
                d.text((x, y), tx[j], font=f, fill=col, stroke_width=stroke,
                       stroke_fill=st["stroke_fill"])
                x += wlen + space
        self._cache[key] = img
        return img

    def draw(self, frame, t, alpha=1.0, y=None):
        c = self.chunk_at(t)
        if not c:
            return
        s, e, words = c
        hl = 0
        for i, w in enumerate(words):
            if t >= w[1]:
                hl = i
        img = self._render(words, hl)
        k = prog(t, s, 0.12)
        sc = lerp(0.82, 1.0, ease_back(k))
        paste(frame, img, W / 2, y or self.st["y"], "mm", scale=sc, alpha=alpha * clamp(0.6 + k * 4))
