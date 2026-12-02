"""Footsteps in the Attic: night-vision security-camera footage format."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from shortmaker import sfx  # noqa: E402
from shortmaker.build import main  # noqa: E402
from shortmaker.gfx import (W, H, clamp, ease_back, ease_io, ease_out, font, hash01, lerp, paste,  # noqa: E402
                            prog, radial, shake, sprite, text_sprite, vignette)
from shortmaker.voice import Line  # noqa: E402

SLUG = "attic-footsteps"
FORMAT = "Night-vision security-cam footage (CCTV HUD, handheld phone cam, colour reveal)"
TITLE = "I Put a Camera in the Attic to Catch What Walks Up There at 2 AM"
DESCRIPTION = """Every night at exactly 2 AM: footsteps in the attic. Thump. Drag. Thump. Drag. So I set up a camera. Night one: a shadow. Night two: glowing eyes. Night three, I went up there myself...

A spooky story with a twist that explains where all your socks go. Where do YOUR missing socks go? Wrong answers only!

Original story, voice, art and sound made from scratch."""
HASHTAGS = ["#shorts", "#scarystories", "#funny", "#cats", "#plottwist"]
CAPTION_STYLE = "cam"

LINES = [
    Line("h1", "Something lives in our attic.", section="HOOK", who="Narrator", pause=0.3),
    Line("h2", "Every night at 2 AM... footsteps.", section="TENSION", who="Narrator", speed=1.05, pause=0.3),
    Line("l3", "Thump. Drag. Thump. Drag.", who="Narrator", speed=1.35, pause=0.4),
    Line("l4", "So I set up a camera.", who="Narrator", pause=0.4),
    Line("l5", "Night one: a shadow.", who="Narrator", speed=1.1, pause=0.9),
    Line("l6", "Night two: eyes. Glowing ones.", who="Narrator", speed=1.1, pause=0.9),
    Line("l7", "Night three, I climbed up there myself.", section="SCARY", who="Narrator", pause=0.3),
    Line("l8", "My flashlight found something big... and furry...", who="Narrator", speed=1.15, pause=0.2),
    Line("meow", "", hold=1.3),
    Line("l9", "It was Mittens. Our cat.", section="TWIST", who="Narrator", pause=0.3),
    Line("l10", "Running a shop. Selling every sock we've ever lost.", who="Narrator", pause=0.3),
    Line("l11", "Her customers? Every cat in the neighborhood.", who="Narrator", pause=0.3),
    Line("l12", "She takes payment in bottle caps. Business is booming.", who="Narrator", pause=0.4),
    Line("q", "Where do your missing socks go? Wrong answers only!", section="QUESTION", who="Narrator", pause=0.3),
]

SOCK_COLS = [(230, 80, 90), (80, 160, 230), (250, 210, 70), (120, 200, 120), (200, 120, 220), (250, 250, 250)]


def setup(tl):
    pass


def thumps(tl):
    out = []
    for w in ("Thump", "Drag"):
        for ws, s_, e_ in tl.by_id["l3"].words:
            if ws.startswith(w):
                out.append((w, s_))
    return sorted(out, key=lambda x: x[1])


def sound(mix, tl):
    s = sfx
    mix.add_music("drone", 0.0, tl.start("l9") - 0.2, gain=0.28, fo=0.1)
    hum = s.whirr(tl.start("l7"), 60)
    mix.add(hum, 0.0, 0.08)                               # CCTV hum
    for t in (tl.word_at("h2", "footsteps") + 0.1, tl.word_at("h2", "footsteps") + 0.6):
        mix.add(s.footstep(0.8), t, 0.6)
    for w, t in thumps(tl):
        mix.add(s.footstep(1.0) if w == "Thump" else s.drag(0.5), t, 0.9 if w == "Thump" else 0.7)
    mix.add(s.click(), tl.word_at("l4", "camera"), 0.8)
    for lid in ("l5", "l6", "l7"):
        mix.add(s.static(0.35), tl.start(lid) - 0.2, 0.6)
    mix.add(s.whoosh(0.8, True), tl.word_at("l5", "shadow") - 0.3, 0.45)
    mix.add(s.chime((2637, 2793), 0.05), tl.word_at("l6", "Glowing"), 0.25)
    mix.add(s.heartbeat(8, 96), tl.start("l7"), 0.55)
    mix.add(s.click(), tl.word_at("l8", "flashlight") - 0.1, 0.8)
    mix.add(s.sting(), tl.start("meow") - 0.1, 0.8)
    mix.add(s.meow(0.8, 540), tl.start("meow") + 0.35, 0.9)
    mix.add(s.click(), tl.start("l9") - 0.15, 1.0)        # light switch
    mix.add_music("playful", tl.start("l9") - 0.1, tl.duration, gain=0.24)
    mix.add(s.boing(), tl.start("l9") + 0.1, 0.4)
    mix.add(s.meow(0.4, 700), tl.word_at("l11", "customers"), 0.35)
    mix.add(s.meow(0.45, 600), tl.word_at("l11", "neighborhood") + 0.3, 0.3)
    mix.add(s.ka_ching(), tl.word_at("l12", "bottle"), 0.5)
    mix.add(s.ka_ching(), tl.word_at("l12", "booming"), 0.5)
    mix.add(s.chime(), tl.start("q"), 0.35)


def key_moments(tl):
    return [("thump shake", thumps(tl)[0][1] + 0.05),
            ("night 1 shadow", tl.end("l5") + 0.4),
            ("night 2 eyes", tl.end("l6") + 0.3),
            ("phone cam climb", tl.start("l7") + 1.2),
            ("flashlight fur", tl.end("l8") + 0.1),
            ("meow beat", tl.start("meow") + 0.6),
            ("sock shop reveal", tl.start("l10") + 1.0),
            ("cat customers", tl.start("l11") + 1.6),
            ("bottle caps", tl.end("l12") - 0.3),
            ("question", tl.start("q") + 1.3)]


# ------------------------------------------------------------------ art

def attic_bg(colour=False):
    """Attic interior: sloped roof beams, floorboards, boxes, hatch, round window."""
    def fn(d, s, im):
        wall = (150, 120, 95) if colour else (120, 120, 120)
        d.rectangle((0, 0, s(W), s(H)), fill=wall)
        # sloped roof
        d.polygon([(0, 0), (s(540), 0), (0, s(900))], fill=(110, 82, 62) if colour else (70, 70, 70))
        d.polygon([(s(W), 0), (s(540), 0), (s(W), s(900))], fill=(110, 82, 62) if colour else (70, 70, 70))
        for k in range(1, 6):
            f = k / 6
            d.line((s(540 - 540 * f), 0, s(0), s(900 * (1 - f)) ), fill=(90, 64, 48) if colour else (55, 55, 55), width=s(18))
            d.line((s(540 + 540 * f), 0, s(W), s(900 * (1 - f))), fill=(90, 64, 48) if colour else (55, 55, 55), width=s(18))
        # round window
        d.ellipse((s(400), s(260), s(680), s(540)), fill=(40, 50, 90) if colour else (30, 30, 30),
                  outline=(240, 230, 210) if colour else (180, 180, 180), width=s(16))
        d.line((s(540), s(260), s(540), s(540)), fill=(240, 230, 210) if colour else (180, 180, 180), width=s(10))
        d.line((s(400), s(400), s(680), s(400)), fill=(240, 230, 210) if colour else (180, 180, 180), width=s(10))
        # floor
        d.rectangle((0, s(1180), s(W), s(H)), fill=(140, 100, 70) if colour else (95, 95, 95))
        for i in range(-6, 14):
            d.line((s(540), s(1180), s(540 + i * 160), s(H)), fill=(115, 80, 55) if colour else (75, 75, 75), width=s(5))
        # boxes + old lamp + chair
        d.rectangle((s(30), s(930), s(290), s(1220)), fill=(190, 150, 100) if colour else (140, 140, 140))
        d.rectangle((s(60), s(760), s(260), s(930)), fill=(180, 140, 95) if colour else (130, 130, 130))
        d.line((s(880), s(1220), s(880), s(900)), fill=(60, 60, 60), width=s(10))
        d.polygon([(s(800), s(900)), (s(960), s(900)), (s(920), s(800)), (s(840), s(800))],
                  fill=(220, 190, 120) if colour else (160, 160, 160))
        # floor hatch
        d.polygon([(s(380), s(1600)), (s(700), s(1600)), (s(740), s(1760)), (s(340), s(1760))], fill=(20, 20, 20))
    return sprite(("attic", colour), W, H, fn, ss=2)


def cat_sprite(size=520, visor=True, eyes_glow=False):
    def fn(d, s, im):
        o = (240, 150, 60)
        dk = (200, 110, 40)
        wh = (250, 248, 240)
        # tail
        d.arc((s(320), s(230), s(520), s(470)), 200, 70, fill=o, width=s(34))
        # body
        d.ellipse((s(110), s(250), s(410), s(500)), fill=o)
        for i in range(3):
            d.arc((s(150 + i * 70), s(280), s(230 + i * 70), s(420)), 200, 340, fill=dk, width=s(12))
        # white mitten paws
        for x in (150, 230, 300):
            d.ellipse((s(x), s(460), s(x + 70), s(510)), fill=wh)
        # head
        d.polygon([(s(110), s(120)), (s(140), s(10)), (s(210), s(90))], fill=o)
        d.polygon([(s(310), s(90)), (s(380), s(10)), (s(410), s(120))], fill=o)
        d.polygon([(s(135), s(95)), (s(148), s(40)), (s(185), s(85))], fill=(255, 190, 190))
        d.polygon([(s(335), s(85)), (s(372), s(40)), (s(385), s(95))], fill=(255, 190, 190))
        d.ellipse((s(90), s(50), s(430), s(320)), fill=o)
        d.ellipse((s(190), s(200), s(330), s(300)), fill=wh)
        for x in (190, 330):
            if eyes_glow:
                d.ellipse((s(x - 34), s(150), s(x + 34), s(205)), fill=(255, 255, 220))
            else:
                d.ellipse((s(x - 32), s(148), s(x + 32), s(208)), fill=(120, 200, 90))
                d.ellipse((s(x - 9), s(152), s(x + 9), s(204)), fill=(20, 20, 20))
                d.ellipse((s(x + 4), s(158), s(x + 16), s(172)), fill=(255, 255, 255))
        d.polygon([(s(245), s(222)), (s(275), s(222)), (s(260), s(240))], fill=(240, 120, 140))
        d.arc((s(225), s(232), s(262), s(265)), 0, 160, fill=(60, 40, 40), width=s(5))
        d.arc((s(258), s(232), s(295), s(265)), 20, 180, fill=(60, 40, 40), width=s(5))
        for dy in (-12, 6):
            d.line((s(200), s(240 + dy), s(110), s(225 + dy * 2)), fill=(60, 40, 40), width=s(3))
            d.line((s(320), s(240 + dy), s(410), s(225 + dy * 2)), fill=(60, 40, 40), width=s(3))
        if visor:   # green shopkeeper visor
            d.chord((s(120), s(40), s(400), s(200)), 180, 360, fill=(60, 180, 100))
            d.rectangle((s(110), s(110), s(410), s(128)), fill=(40, 140, 80))
    return sprite(("cat", size, visor, eyes_glow), size, size, lambda d, s, im: fn(d, lambda v: int(round(s(v * size / 520))), im))


def sock_sprite(col, i):
    def fn(d, s, im):
        d.line((s(40), s(10), s(40), s(110)), fill=col, width=s(44))
        d.ellipse((s(18), s(88), s(110), s(140)), fill=col)
        d.rectangle((s(18), s(10), s(62), s(30)), fill=(255, 255, 255))
        if i % 2:
            for y in (50, 75):
                d.line((s(20), s(y), s(60), s(y)), fill=(255, 255, 255), width=s(8))
    return sprite(("sock", col, i % 2), 120, 150, fn)


def caps_jar():
    def fn(d, s, im):
        d.rounded_rectangle((s(10), s(60), s(210), s(300)), s(30), fill=(200, 230, 240, 160), outline=(230, 250, 255),
                            width=s(6))
        for i in range(26):
            x = 30 + (i % 6) * 30 + (i // 6 % 2) * 12
            y = 270 - (i // 6) * 34
            c = [(220, 60, 60), (240, 200, 60), (60, 120, 220), (200, 200, 200)][i % 4]
            d.ellipse((s(x), s(y), s(x + 34), s(y + 22)), fill=c, outline=(80, 80, 80), width=s(2))
        d.rectangle((s(30), s(40), s(190), s(70)), fill=(150, 150, 160))
    return sprite("jar", 220, 310, fn)


# ------------------------------------------------------------------ night vision

_LUT = None


def nv(img):
    """Map an RGB image to green night-vision."""
    global _LUT
    if _LUT is None:
        x = np.linspace(0, 1, 256)
        _LUT = (np.stack([40 + 150 * x ** 1.6, 30 + 225 * x ** 0.9, 30 + 160 * x ** 1.5], 1) * 0.95).clip(0, 255).astype(np.uint8)
    g = np.asarray(img.convert("L"))
    return Image.fromarray(_LUT[g], "RGB")


_SCAN = None


def scanlines(img, t):
    global _SCAN
    if _SCAN is None:
        a = np.zeros((H, W, 4), np.uint8)
        a[::4, :, 3] = 60
        a[1::4, :, 3] = 25
        _SCAN = Image.fromarray(a, "RGBA")
    img.paste(_SCAN, (0, 0), _SCAN)
    # rolling bright band
    y = int((t * 260) % (H + 300)) - 150
    paste(img, radial(W * 2, 240, (200, 255, 200), 120, 0.07, 1.0), W / 2, y, scale=1.0)


def noise(img, t, amt=22):
    rng = np.random.default_rng(int(t * 30))
    n = rng.integers(-amt, amt, (H // 3, W // 3), dtype=np.int16)
    n = np.repeat(np.repeat(n, 3, 0), 3, 1)
    a = np.asarray(img, np.int16) + n[..., None]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def hud(img, t, tl, label, night, phone=False):
    d = ImageDraw.Draw(img)
    c = (230, 255, 230)
    f = font("mono", 46)
    if int(t * 2) % 2 == 0:
        d.ellipse((60, 92, 100, 132), fill=(255, 50, 50))
    d.text((115, 85), "REC", font=f, fill=c)
    d.text((W - 60, 85), label, font=f, fill=c, anchor="ra")
    secs = int(t * 1.0)
    d.text((60, 170), f"NIGHT {night}" if night else "LIVE", font=font("mono", 40), fill=c)
    d.text((W - 60, 170), f"02:{(secs // 60) % 60:02d}:{secs % 60:02d} AM", font=font("mono", 40), fill=c, anchor="ra")
    # corner brackets
    for (x, y, sx, sy) in ((40, 60, 1, 1), (W - 40, 60, -1, 1), (40, 1860, 1, -1), (W - 40, 1860, -1, -1)):
        d.line((x, y, x + sx * 80, y), fill=c, width=6)
        d.line((x, y, x, y + sy * 80), fill=c, width=6)
    if phone:
        d.text((W / 2, 260), "PHONE CAM  •  FLASH ON", font=font("mono", 34), fill=c, anchor="mm")


def night_title(img, t, t0, text):
    k = prog(t, t0 - 0.25, 0.2) * (1 - prog(t, t0 + 1.1, 0.3))
    if k <= 0:
        return
    paste(img, text_sprite(text, "mono", 130, fill=(230, 255, 230), stroke=8, stroke_fill=(0, 40, 0)), W / 2, 700,
          alpha=k)


def cctv(t, tl):
    """Static attic camera, nights 0-2."""
    base = attic_bg(False).convert("RGB")
    d = ImageDraw.Draw(base)
    # night 1: a huge pointy-eared shadow slides across the wall
    s5 = tl.word_at("l5", "shadow") - 0.3
    if s5 <= t < tl.start("l6") - 0.2:
        k = ease_io(prog(t, s5, 1.8))
        sh = cat_sprite(900, visor=False)
        a = np.asarray(sh.getchannel("A"))
        blk = Image.new("RGBA", sh.size, (10, 10, 10, 0))
        blk.putalpha(Image.fromarray((a * 0.85).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28)))
        blk = blk.resize((int(blk.width * 0.9), int(blk.height * 1.7)), Image.BILINEAR)
        paste(base, blk, lerp(-300, 1300, k), 560, rot=8)
    # night 2: glowing eyes in the corner (eye-shine)
    s6 = tl.word_at("l6", "eyes") - 0.2
    if s6 <= t < tl.start("l7") - 0.2:
        blink = (t - s6) % 2.2 < 0.12
        if not blink:
            for x in (820, 930):
                paste(base, radial(200, 200, (255, 255, 255), 100, 1.0, 0.8), x, 1110)
                paste(base, radial(70, 70, (255, 255, 255), 35, 1.0, 0.3), x, 1110)
    img = nv(base)
    # thump shake + dust
    sx = sy = 0
    for w, tt in thumps(tl) + [("Thump", tl.word_at("h2", "footsteps") + 0.1),
                                ("Thump", tl.word_at("h2", "footsteps") + 0.6)]:
        if tt <= t < tt + 0.35:
            a = (1 - (t - tt) / 0.35) * (18 if w == "Thump" else 6)
            sx, sy = shake(t, a, 4, 40)
            for i in range(14):
                x = hash01(i, round(tt, 2)) * W
                y = 60 + (t - tt) * 900 * (0.5 + hash01(i, 9))
                d2 = ImageDraw.Draw(img)
                d2.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(200, 255, 200))
    if sx or sy:
        img = img.transform(img.size, Image.AFFINE, (1, 0, -sx, 0, 1, -sy), fillcolor=(30, 40, 30))
    night = 0 if t < tl.start("l5") - 0.2 else (1 if t < tl.start("l6") - 0.2 else 2)
    scanlines(img, t)
    img = noise(img, t)
    paste(img, vignette(W, H, 0.9, (0, 0, 0)), 0, 0, "lt")
    hud(img, t, tl, "CAM 2: ATTIC", night)
    night_title(img, t, tl.start("l5"), "NIGHT 1")
    night_title(img, t, tl.start("l6"), "NIGHT 2")
    return img


def phonecam(t, tl):
    """Handheld climb + flashlight sweep, night 3."""
    t7 = tl.start("l7")
    base = attic_bg(False).convert("RGB")
    climb = ease_io(prog(t, t7, 1.8))
    # flashlight finds the cat close-up: fur fills the frame
    tf = tl.word_at("l8", "found")
    k = ease_io(prog(t, tf, 1.6))
    beam_x = lerp(200, 800, ease_io(prog(t, t7 + 1.0, 2.2))) + 60 * math.sin(t * 2.3)
    beam_y = lerp(1500, 1000, climb)
    sc = 1.0
    if t >= tf:
        beam_x = lerp(beam_x, 540, k)
        beam_y = lerp(beam_y, 980, k)
        cat = cat_sprite(520, visor=True, eyes_glow=True)
        sc = lerp(1.0, 4.5, ease_io(prog(t, tf + 0.4, 1.4)))
        paste(base, cat, 540, 1000 + 82 * sc, scale=sc)
    dark = Image.new("RGB", (W, H), (0, 0, 0))
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    r = 330
    md.ellipse((beam_x - r, beam_y - r, beam_x + r, beam_y + r), fill=230)
    mask = mask.filter(ImageFilter.GaussianBlur(60))
    img = Image.composite(base, dark, mask)
    if t >= tf + 0.6:   # eye-shine glows even outside the beam
        ka = prog(t, tf + 0.6, 0.5)
        for side in (-1, 1):
            paste(img, radial(320, 320, (255, 255, 255), 160, ka, 0.7), 540 + side * 70 * sc, 1000)
    img = nv(img)
    # handheld wobble + upward climb
    sx, sy = shake(t, 14, 7, 6)
    oy = lerp(500, 0, climb)
    img = img.transform(img.size, Image.AFFINE, (1, 0, -sx, 0, 1, -sy - oy), fillcolor=(0, 10, 0))
    if t < t7 + 1.8:   # hatch frame while climbing
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, int(lerp(1300, 0, climb))), fill=None)
        d.rectangle((0, int(lerp(1500, 1920, climb)), W, H), fill=(0, 8, 0))
    scanlines(img, t)
    img = noise(img, t, 28)
    paste(img, vignette(W, H, 1.0, (0, 0, 0), 0.25), 0, 0, "lt")
    hud(img, t, tl, "HANDHELD", 3, phone=True)
    night_title(img, t, t7, "NIGHT 3")
    if t >= tl.start("meow"):   # big MEOW
        km = ease_back(prog(t, tl.start("meow") + 0.3, 0.25))
        paste(img, text_sprite("MEOW.", "mono", 170, fill=(255, 255, 255), stroke=10, stroke_fill=(0, 40, 0)),
              W / 2, 1450, scale=km, rot=-4)
    return img


def shop(t, tl):
    """Full colour: the lights are on and Mittens runs a sock shop."""
    img = attic_bg(True).convert("RGB")
    paste(img, radial(1400, 1400, (255, 230, 170), 700, 0.35), 540, 400)
    d = ImageDraw.Draw(img)
    s9 = tl.start("l9")
    # sign
    sign = Image.new("RGBA", (760, 230), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sign)
    sd.rounded_rectangle((0, 0, 759, 229), 30, fill=(255, 240, 200), outline=(140, 80, 40), width=10)
    sd.text((380, 80), "SOCK SHOP", font=font("black", 96), fill=(200, 60, 60), anchor="mm")
    sd.text((380, 175), "open 2 - 4 AM", font=font("bold", 54), fill=(90, 60, 40), anchor="mm")
    paste(img, sign, 540, 680, rot=-3 + math.sin(t * 2) * 1.5)
    # counter (a shoebox) + cat
    d.rectangle((260, 1250, 820, 1450), fill=(70, 120, 200))
    d.rectangle((260, 1250, 820, 1290), fill=(50, 95, 170))
    d.text((540, 1370), "SHOES", font=font("black", 64), fill=(240, 240, 255), anchor="mm")
    bob = math.sin(t * 4) * 8
    paste(img, cat_sprite(520), 540, 1010 + bob, scale=ease_back(prog(t, s9 - 0.1, 0.4)) if t < s9 + 0.4 else 1.0)
    # sock piles with price tags
    tk = prog(t, tl.start("l10"), 0.8)
    for i, col in enumerate(SOCK_COLS):
        x = 110 + (i % 3) * 120 if i < 3 else 730 + (i % 3) * 120
        y = 1740 + (i % 2) * 30
        if tk > i / 6:
            paste(img, sock_sprite(col, i), x, y, rot=(i * 37) % 30 - 15, scale=ease_back(clamp(tk * 6 - i)))
    if t >= tl.start("l10"):
        tag = text_sprite("2 caps\neach", "black", 44, fill=(40, 30, 20))
        box = Image.new("RGBA", (tag.width + 20, tag.height + 10), (255, 250, 220, 255))
        box.paste(tag, (10, 5), tag)
        paste(img, box, 900, 1440, rot=8, alpha=tk)
    # cat customers queuing at the round window
    if t >= tl.start("l11"):
        kk = prog(t, tl.start("l11"), 1.2)
        for i in range(3):
            if kk > i / 3:
                paste(img, cat_sprite(200, visor=False), 430 + i * 110, 470 + (i % 2) * 12, scale=0.85)
        if t < tl.start("l12"):
            paste(img, text_sprite("CUSTOMERS \u2193", "black", 64, fill=(255, 255, 255), stroke=7,
                                   stroke_fill=(40, 30, 20)), 540, 250, alpha=kk)
    # bottle cap jar + flying caps
    if t >= tl.start("l12"):
        kj = ease_back(prog(t, tl.start("l12"), 0.4))
        paste(img, caps_jar(), 160, 930, "mb", scale=kj)
        for i in range(8):
            ph = (t * 1.3 + i / 8) % 1
            x = 160 + math.sin(i * 2.1) * 160 * ph
            y = 760 - 400 * ph + 500 * ph * ph
            c = [(220, 60, 60), (240, 200, 60), (60, 120, 220), (200, 200, 200)][i % 4]
            d2 = ImageDraw.Draw(img)
            d2.ellipse((x - 18, y - 12, x + 18, y + 12), fill=c, outline=(60, 60, 60), width=2)
        paste(img, text_sprite("BUSINESS IS\nBOOMING", "black", 80, fill=(255, 225, 60), stroke=8,
                               stroke_fill=(60, 30, 20)), 540, 280, scale=ease_back(prog(t, tl.word_at("l12", "Business"), 0.3)),
              rot=-4)
    if t < s9 + 0.25:   # light flicks on
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 240)), 0.8 * (1 - prog(t, s9 - 0.15, 0.4)))
    if t >= tl.start("q") - 0.1:
        k = ease_out(prog(t, tl.start("q") - 0.1, 0.4))
        img = Image.blend(img, Image.new("RGB", (W, H), (20, 15, 10)), 0.75 * k)
        card = text_sprite("WHERE DO YOUR\nSOCKS GO?", "black", 100, fill=(255, 225, 60), stroke=9,
                           stroke_fill=(30, 20, 10))
        paste(img, card, W / 2, 620, scale=lerp(0.6, 1, ease_back(k)), alpha=k)
        paste(img, text_sprite("wrong answers only ↓", "bold", 62, fill=(255, 255, 255), stroke=5,
                               stroke_fill=(30, 20, 10)), W / 2, 820 + 8 * math.sin(t * 6), alpha=k)
    return img


def draw(t, tl, cap):
    if t < tl.start("l7") - 0.2:
        img = cctv(t, tl)
        if any(tl.start(l) - 0.2 <= t < tl.start(l) for l in ("l5", "l6")):
            img = noise(img, t, 120)   # static between nights
    elif t < tl.start("l9") - 0.15:
        img = phonecam(t, tl)
        if t < tl.start("l7"):
            img = noise(img, t, 120)
    else:
        img = shop(t, tl)
    cap.draw(img, t, y=1330 if t < tl.start("l9") - 0.15 else 1580 if t < tl.start("q") - 0.1 else 1330)
    return img


if __name__ == "__main__":
    main(sys.modules[__name__], HERE)
