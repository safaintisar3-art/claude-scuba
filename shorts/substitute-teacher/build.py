"""The Substitute Teacher: notebook-doodle format (ink drawings that draw themselves, page flips)."""
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from shortmaker import sfx  # noqa: E402
from shortmaker.build import main  # noqa: E402
from shortmaker.gfx import (W, H, clamp, ease_back, ease_io, ease_out, font, hash01, lerp, paste,  # noqa: E402
                            prog, shake, sprite, vignette, grain)
from shortmaker.voice import Line  # noqa: E402

SLUG = "substitute-teacher"
FORMAT = "Notebook doodles (ballpoint drawings that draw themselves, page flips)"
TITLE = "Our Substitute Teacher Has No Reflection..."
DESCRIPTION = """Our new substitute doesn't blink, wears a cape (he calls it a "blazer"), and knew all our names before roll call. Then he closed the blinds, smiled... and I saw the fangs.

A funny-scary school story told in notebook doodles. Would you rather have a vampire teacher or a werewolf gym coach? Comment!

Original story, voice, drawings and sound made from scratch."""
HASHTAGS = ["#shorts", "#scarystories", "#funny", "#school", "#vampire"]
CAPTION_STYLE = "notebook"
CAPTION_Y = 1600

VAMP = dict(voice="ryan", fx="deep", who="Substitute")
LINES = [
    Line("h1", "Our substitute teacher has no reflection.", section="HOOK", who="Narrator", pause=0.3),
    Line("l2", "I saw it in the classroom window. Everyone else showed up. He didn't.", section="TENSION",
         who="Narrator", pause=0.4),
    Line("l3", "He never blinks. He wears a cape... and calls it a blazer.", who="Narrator", pause=0.4),
    Line("l4", "He knew all our names before roll call.", who="Narrator", pause=0.4),
    Line("l5", "Then he closed the blinds. All of them.", who="Narrator", speed=1.1, pause=0.4),
    Line("l6", "He smiled... and I saw the fangs.", section="SCARY", who="Narrator", speed=1.15, pause=0.5),
    Line("l7", "He leaned over my desk and whispered...", who="Narrator", speed=1.1, pause=0.4),
    Line("v1", "I have one rule.", speed=1.2, pause=0.4, **VAMP),
    Line("v2", "Do not tell the other classes...", speed=1.2, pause=0.3, **VAMP),
    Line("v3", "that there is a pop quiz on Friday.", section="TWIST", speed=1.0, pause=0.5, **VAMP),
    Line("l8", "So yeah. He's a vampire.", who="Narrator", pause=0.3),
    Line("l9", "But he's the best teacher we've ever had. He grades everything overnight. Literally.",
         who="Narrator", pause=0.4),
    Line("q", "Would you rather have a vampire teacher, or a werewolf gym coach? Comment!", section="QUESTION",
         who="Narrator", pause=0.3),
]

BLUE, RED, INK, PENCIL = (34, 58, 150), (210, 40, 50), (30, 30, 44), (120, 120, 130)
HILITE = (255, 236, 60)
S = 2  # supersample


# ------------------------------------------------------------------ sketchy geometry

def wob(pts, amp=4.0, seed=0, step=40):
    """Subdivide a polyline and add a hand-drawn wobble."""
    out = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for k in range(n):
            f = k / n
            j = i * 31 + k
            out.append((lerp(x0, x1, f) + (hash01(seed, j, 1) - 0.5) * amp,
                        lerp(y0, y1, f) + (hash01(seed, j, 2) - 0.5) * amp))
    out.append(pts[-1])
    return out


def circ(cx, cy, rx, ry=None, seed=0, a0=0, a1=360, amp=4):
    ry = ry or rx
    n = max(12, int(abs(a1 - a0) / 8))
    pts = [(cx + rx * math.cos(math.radians(lerp(a0, a1, i / n))) + (hash01(seed, i) - 0.5) * amp,
            cy + ry * math.sin(math.radians(lerp(a0, a1, i / n))) + (hash01(seed, i, 7) - 0.5) * amp)
           for i in range(n + 1)]
    return pts


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]


def partial(pts, f):
    if f >= 1:
        return pts
    L = [0.0]
    for i in range(1, len(pts)):
        L.append(L[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    target = L[-1] * f
    out = [pts[0]]
    for i in range(1, len(pts)):
        if L[i] <= target:
            out.append(pts[i])
        else:
            seg = L[i] - L[i - 1]
            k = (target - L[i - 1]) / seg if seg else 0
            out.append((lerp(pts[i - 1][0], pts[i][0], k), lerp(pts[i - 1][1], pts[i][1], k)))
            break
    return out


# ------------------------------------------------------------------ pages

class Page:
    def __init__(self, start, dark=None):
        self.start = start
        self.items = []
        self.dark = dark

    def stroke(self, pts, t0, dur=0.4, col=BLUE, w=7, seed=0, amp=4, wobble=True):
        p = wob(pts, amp, seed) if wobble else pts
        self.items.append(("s", p, col, w, t0, dur))
        return t0 + dur

    def text(self, x, y, s, t0, size=60, col=BLUE, rot=0, fnt="bold", dur=None):
        self.items.append(("t", x, y, s, size, col, t0, rot, fnt, dur if dur is not None else 0.03 * len(s)))

    def fill(self, poly, col, t0, dur=0.3):
        self.items.append(("f", poly, col, t0, dur))


def paper():
    def fn(d, s, im):
        d.rectangle((0, 0, s(W), s(H)), fill=(250, 248, 240))
        for y in range(240, H, 70):
            d.line((0, s(y), s(W), s(y)), fill=(170, 200, 235), width=s(3))
        d.line((s(140), 0, s(140), s(H)), fill=(240, 150, 160), width=s(4))
        for y in (380, 960, 1540):
            d.ellipse((s(40), s(y - 30), s(100), s(y + 30)), fill=(215, 212, 205))
    return sprite("paper", W, H, fn, ss=1).convert("RGB")


PAGES = []


def build_pages(tl):
    PAGES.clear()
    st, wa = tl.start, tl.word_at

    # page 1: the classroom window (no reflection)
    p = Page(-1)
    t = -1
    p.stroke(rect(200, 330, 960, 1020), t, 0.01, INK, 9, 1)
    p.stroke([(580, 330), (580, 1020)], t, 0.01, INK, 7, 2)
    p.stroke([(200, 675), (960, 675)], t, 0.01, INK, 7, 3)
    p.text(580, 290, "classroom window", t, 46, PENCIL, -2, "semi", 0.01)
    t = 0.15
    kids = [(290, 820), (420, 840), (720, 830), (860, 820)]
    for i, (x, y) in enumerate(kids):
        t = p.stroke(circ(x, y - 110, 38, seed=10 + i), -1, 0.01, BLUE, 7)
        p.stroke([(x, y - 72), (x, y + 60)], t, 0.1, BLUE, 7, 20 + i)
        p.stroke([(x - 45, y - 20), (x, y - 40), (x + 45, y - 20)], t, 0.1, BLUE, 7, 30 + i)
    ws = wa("l2", "Everyone")
    p.text(580, 1080, "everyone shows up...", ws, 52, BLUE, -1)
    hd = wa("l2", "didn't")
    rf = wa("h1", "reflection")
    p.stroke(circ(575, 760, 95, 140, seed=5), rf - 0.1, 0.45, RED, 9)
    p.text(575, 760, "???", rf + 0.2, 70, RED, 4, "black")
    p.text(575, 1170, "...except HIM", hd + 0.1, 64, RED, -3, "black")
    PAGES.append(p)

    # page 2: portrait of the sub
    p = Page(st("l3") - 0.1)
    t0 = st("l3")
    p.stroke(circ(540, 760, 210, 270, seed=50), t0, 0.5, INK, 9)
    p.fill([(330, 640), (540, 760), (750, 640), (700, 500), (540, 480), (380, 500)], INK, t0 + 0.4, 0.3)
    p.fill([(390, 520), (540, 610), (690, 520), (640, 470), (440, 470)], INK, t0 + 0.4, 0.3)
    for i, x in enumerate((460, 620)):
        p.stroke(circ(x, 760, 46, seed=60 + i), t0 + 0.6, 0.25, INK, 8)
        p.stroke(circ(x, 760, 9, seed=62 + i), t0 + 0.8, 0.1, INK, 12)
    p.stroke([(500, 900), (540, 915), (580, 900)], t0 + 0.9, 0.2, INK, 8, 63)
    bl = wa("l3", "blinks")
    p.stroke([(780, 700), (900, 600)], bl - 0.2, 0.2, RED, 7, 64)
    p.text(910, 560, "0 blinks", bl, 50, RED, 6, "black")
    cp = wa("l3", "cape")
    p.stroke([(330, 1000), (150, 880), (330, 1300), (540, 1060), (750, 1300), (930, 880), (750, 1000)],
             cp - 0.2, 0.6, INK, 9, 70)
    p.text(270, 1360, "CAPE", cp + 0.3, 64, BLUE, -5, "black")
    bz = wa("l3", "blazer")
    p.text(720, 1400, '("blazer")', bz, 60, RED, 4, "black")
    p.stroke([(560, 1400), (420, 1370)], bz + 0.2, 0.2, RED, 6, 71)
    PAGES.append(p)

    # page 3: roll call
    p = Page(st("l4") - 0.1)
    t0 = st("l4")
    p.text(540, 330, "ROLL CALL", t0, 90, INK, -2, "black")
    p.stroke([(300, 395), (790, 395)], t0 + 0.2, 0.3, RED, 8, 80)
    names = ["Ava", "Ben", "Chloe", "Dev", "Ella", "me :("]
    for i, n in enumerate(names):
        y = 520 + i * 140
        p.stroke(rect(250, y - 40, 330, y + 40), t0 - 0.1, 0.01, INK, 6, 81 + i)
        p.text(560, y, n, t0 - 0.1, 66, BLUE, 0, "bold", 0.01)
        p.stroke([(258, y), (285, y + 30), (345, y - 55)], t0 + 0.3 + i * 0.2, 0.15, RED, 9, 90 + i)
    p.text(560, 1420, "(he never asked!!)", wa("l4", "before"), 58, RED, -3, "black")
    PAGES.append(p)

    # page 4: blinds + fangs (page goes dark)
    p = Page(st("l5") - 0.1, dark=(st("l5"), st("l8") - 0.1))
    t0 = st("l5")
    p.stroke(rect(220, 300, 860, 900), t0 - 0.1, 0.01, INK, 9, 100)
    for i in range(9):
        y = 340 + i * 62
        p.stroke([(230, y), (850, y)], t0 + 0.2 + i * 0.12, 0.12, INK, 10, 110 + i)
    p.text(540, 960, "ALL of them.", wa("l5", "All"), 60, RED, -2, "black")
    f0 = st("l6")
    p.stroke(circ(540, 1300, 300, 120, seed=120, a0=10, a1=170), f0, 0.5, INK, 12)
    p.stroke([(255, 1335), (825, 1335)], f0 + 0.3, 0.3, INK, 10, 121)
    fg = wa("l6", "fangs")
    p.fill([(410, 1335), (450, 1335), (430, 1430)], (250, 250, 255), fg - 0.1, 0.1)
    p.stroke([(410, 1335), (430, 1430), (450, 1335)], fg - 0.1, 0.2, RED, 10, 122)
    p.fill([(630, 1335), (670, 1335), (650, 1430)], (250, 250, 255), fg - 0.1, 0.1)
    p.stroke([(630, 1335), (650, 1430), (670, 1335)], fg, 0.2, RED, 10, 123)
    PAGES.append(p)

    # page 5: he leans in + speech bubble
    p = Page(st("l7") - 0.1, dark=(0, st("l8") - 0.1))
    t0 = st("l7")
    p.stroke(circ(540, 1150, 330, 380, seed=130), t0, 0.6, INK, 11)
    p.fill([(220, 1000), (540, 1180), (860, 1000), (800, 800), (540, 760), (280, 800)], INK, t0 + 0.5, 0.3)
    for i, x in enumerate((420, 660)):
        p.stroke(circ(x, 1180, 60, seed=140 + i), t0 + 0.7, 0.2, INK, 9)
        p.fill(circ(x, 1180, 16, seed=142 + i, amp=0), RED, t0 + 0.9, 0.1)
    p.stroke(circ(540, 1380, 120, 40, seed=150, a0=0, a1=180), t0 + 1.0, 0.3, INK, 10)
    p.stroke([(470, 1400), (485, 1460), (500, 1405)], t0 + 1.2, 0.1, RED, 8, 151)
    p.stroke([(580, 1400), (595, 1460), (610, 1405)], t0 + 1.2, 0.1, RED, 8, 152)
    b0 = st("v1") - 0.2
    p.stroke([(160, 280), (920, 280), (920, 640), (640, 640), (560, 760), (560, 640), (160, 640), (160, 280)],
             b0, 0.4, BLUE, 8, 153)
    p.text(540, 380, "I have one rule.", st("v1"), 62, BLUE, 0, "black", 0.5)
    p.text(540, 500, "Do not tell the", st("v2"), 56, BLUE, 0, "black", 0.5)
    p.text(540, 575, "other classes...", st("v2") + 0.6, 56, BLUE, 0, "black", 0.5)
    PAGES.append(p)

    # page 6: POP QUIZ
    p = Page(st("v3") - 0.15)
    t0 = st("v3")
    pq = wa("v3", "pop")
    p.fill([(150, 400), (930, 380), (940, 700), (140, 720)], HILITE + (150,), pq - 0.1, 0.3)
    p.text(540, 470, "POP QUIZ", pq, 140, RED, -3, "black", 0.25)
    p.text(540, 640, "FRIDAY!!", wa("v3", "Friday"), 120, RED, 2, "black", 0.25)
    # sweating student
    p.stroke(circ(540, 1050, 120, seed=160), t0 + 0.2, 0.3, BLUE, 8)
    for i, x in enumerate((500, 580)):
        p.stroke(circ(x, 1030, 18, seed=161 + i), t0 + 0.5, 0.1, BLUE, 8)
    p.stroke(circ(540, 1110, 30, 22, seed=163), t0 + 0.6, 0.15, BLUE, 8)
    p.stroke([(680, 960), (700, 1010), (680, 1030), (660, 1010), (680, 960)], t0 + 0.8, 0.2, (90, 160, 230), 7, 164)
    v = wa("l8", "vampire")
    p.text(540, 1300, "...he's a vampire.", st("l8"), 66, INK, -2, "black", 0.6)
    bat = [(x, y - 60) for x, y in [(380, 1480), (450, 1430), (500, 1470), (540, 1440), (580, 1470), (630, 1430),
           (700, 1480), (640, 1490), (600, 1520), (540, 1490), (480, 1520), (440, 1490), (380, 1480)]]
    p.stroke(bat, v - 0.1, 0.4, INK, 8, 165)
    PAGES.append(p)

    # page 7: grades everything overnight
    p = Page(st("l9") - 0.1)
    t0 = st("l9")
    p.text(540, 330, "BEST TEACHER EVER", t0, 76, BLUE, -2, "black", 0.5)
    for i in range(5):
        a = 0 + i * 72
        p.stroke([(540, 470), (540 + 70 * math.cos(math.radians(a - 90)), 470 + 70 * math.sin(math.radians(a - 90)))],
                 t0 + 0.3 + i * 0.05, 0.1, (230, 170, 30), 8, 170 + i)
    ov = wa("l9", "overnight")
    p.stroke(circ(820, 650, 90, seed=180, a0=60, a1=320), ov - 0.4, 0.4, INK, 9)   # moon
    p.stroke(rect(200, 1000, 880, 1060), ov - 0.3, 0.3, INK, 9, 181)                # desk
    p.stroke([(240, 1060), (240, 1300)], ov - 0.1, 0.1, INK, 9, 182)
    p.stroke([(840, 1060), (840, 1300)], ov - 0.1, 0.1, INK, 9, 183)
    for i in range(6):
        p.stroke(rect(300 + i * 10, 990 - i * 40, 520 + i * 10, 1020 - i * 40), ov + 0.1 * i, 0.12, BLUE, 6, 184 + i)
    for i, (x, y) in enumerate(((680, 900), (760, 780), (650, 760))):
        p.text(x, y, "A+", ov + 0.4 + i * 0.3, 80, RED, -10 + i * 9, "black", 0.1)
    p.text(540, 1400, "LITERALLY.", wa("l9", "Literally"), 96, RED, -3, "black", 0.3)
    PAGES.append(p)

    # page 8: the question
    p = Page(st("q") - 0.1)
    t0 = st("q")
    p.text(540, 330, "WOULD YOU RATHER...", t0, 76, INK, -1, "black", 0.4)
    p.stroke(rect(200, 500, 300, 600), t0 + 0.2, 0.2, INK, 8, 190)
    p.text(620, 550, "vampire teacher", wa("q", "vampire"), 62, BLUE, 0, "black", 0.3)
    p.stroke(rect(200, 760, 300, 860), wa("q", "werewolf") - 0.1, 0.2, INK, 8, 191)
    p.text(640, 810, "werewolf gym coach", wa("q", "werewolf"), 58, BLUE, 0, "black", 0.3)
    p.text(540, 1060, "↓ tell me ↓", wa("q", "Comment"), 90, RED, -2, "black", 0.3)
    PAGES.append(p)


def setup(tl):
    build_pages(tl)


def page_at(t):
    idx = 0
    for i, p in enumerate(PAGES):
        if t >= p.start:
            idx = i
    return idx


def render_page(p, t):
    img = paper().resize((W * S, H * S), Image.NEAREST) if S > 1 else paper().copy()
    d = ImageDraw.Draw(img, "RGBA")
    for it in p.items:
        if it[0] == "s":
            _, pts, col, w, t0, dur = it
            f = prog(t, t0, dur)
            if f <= 0:
                continue
            pp = [(x * S, y * S) for x, y in partial(pts, f)]
            if len(pp) >= 2:
                d.line(pp, fill=col, width=w * S, joint="curve")
                r = w * S / 2
                for x, y in (pp[0], pp[-1]):
                    d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        elif it[0] == "f":
            _, poly, col, t0, dur = it
            f = prog(t, t0, dur)
            if f <= 0:
                continue
            c = col if len(col) == 4 else col + (255,)
            d.polygon([(x * S, y * S) for x, y in poly], fill=c[:3] + (int(c[3] * f),))
        elif it[0] == "t":
            _, x, y, s, size, col, t0, rot, fnt, dur = it
            if t < t0:
                continue
            n = len(s) if dur <= 0 else int(len(s) * prog(t, t0, dur) + 0.999)
            shown = s[:n]
            if not shown:
                continue
            f = font(fnt, size * S)
            full_w = f.getlength(s)
            tw = int(full_w + 40 * S)
            th = int(size * 1.5 * S)
            layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
            ImageDraw.Draw(layer).text((20 * S, th / 2), shown, font=f, fill=col, anchor="lm")
            if rot:
                layer = layer.rotate(rot, resample=Image.BICUBIC, expand=True)
            img.paste(layer, (int(x * S - layer.width / 2), int(y * S - layer.height / 2)), layer)
    return img.resize((W, H), Image.BILINEAR) if S > 1 else img


def sound(mix, tl):
    s = sfx
    mix.add(s.bell(1.0, 700), 0.0, 0.25)
    mix.add_music("spooky_box", 0.0, tl.start("v3") - 0.1, gain=0.2, fo=0.1)
    for p in PAGES[1:]:
        mix.add(s.whoosh(0.35, False), p.start - 0.05, 0.4)
    for p in PAGES:
        last = -9
        for it in p.items:
            t0 = it[4] if it[0] == "s" else (it[6] if it[0] == "t" else it[3])
            if t0 >= 0 and t0 - last > 0.35:
                mix.add(s.scribble(0.35), t0, 0.5)
                last = t0
    mix.add(s.heartbeat(8, 90), tl.start("l5"), 0.5)
    mix.add(s.sting(), tl.word_at("l6", "fangs") - 0.05, 0.9)
    mix.add(s.drone(tl.start("v3") - tl.start("l7"), 49), tl.start("l7"), 0.35)
    mix.add(s.slide_whistle(False, 0.5), tl.word_at("v3", "pop") - 0.1, 0.4)
    mix.add(s.boing(), tl.word_at("v3", "Friday") + 0.3, 0.45)
    mix.add_music("playful", tl.end("v3"), tl.duration, gain=0.24)
    mix.add(s.ka_ching(), tl.word_at("l9", "overnight") + 0.4, 0.3)
    mix.add(s.chime(), tl.start("q"), 0.35)


def key_moments(tl):
    return [("no reflection circle", tl.end("l2") - 0.1),
            ("cape/blazer", tl.end("l3")),
            ("roll call", tl.end("l4")),
            ("fangs dark", tl.end("l6") + 0.2),
            ("speech bubble", tl.end("v2")),
            ("pop quiz", tl.end("v3")),
            ("he's a vampire", tl.end("l8")),
            ("grades overnight", tl.end("l9")),
            ("question", tl.end("q") - 0.3)]


def draw(t, tl, cap):
    i = page_at(t)
    p = PAGES[i]
    img = render_page(p, t)
    if p.dark:
        a, b = p.dark
        k = 0.55 * ease_io(prog(t, a, 1.2)) * (1 - prog(t, b - 0.3, 0.3))
        if k > 0:
            img = Image.blend(img, Image.new("RGB", (W, H), (12, 12, 30)), k)
            paste(img, vignette(W, H, 0.9), 0, 0, "lt", alpha=k * 1.5)
    if tl.word_at("l6", "fangs") <= t < tl.end("l6") + 0.6:
        dx, dy = shake(t, 14 * (1 - prog(t, tl.word_at("l6", "fangs"), 1.2)), 2)
        img = img.transform(img.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), fillcolor=(20, 20, 30))
    # page flip: previous page slides away
    if i > 0 and t < p.start + 0.35:
        prev = render_page(PAGES[i - 1], t)
        if PAGES[i - 1].dark:
            a, b = PAGES[i - 1].dark
            k = 0.55 * ease_io(prog(t, a, 1.2)) * (1 - prog(t, b - 0.3, 0.3))
            prev = Image.blend(prev, Image.new("RGB", (W, H), (12, 12, 30)), k)
        k = ease_io(prog(t, p.start, 0.35))
        rot = 8 * k
        pr = prev.convert("RGBA").rotate(rot, resample=Image.BILINEAR, expand=False, center=(0, H))
        img.paste(pr, (int(-W * 1.1 * k), int(-120 * k)), pr)
    cap.draw(img, t)
    return grain(img, t, 8)


if __name__ == "__main__":
    main(sys.modules[__name__], HERE)
