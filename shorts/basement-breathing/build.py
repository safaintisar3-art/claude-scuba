"""The Basement Breathing: illustrated storybook scenes with slow camera moves."""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from shortmaker import sfx  # noqa: E402
from shortmaker.build import main  # noqa: E402
from shortmaker.gfx import (W, H, clamp, ease_back, ease_in, ease_io, ease_out, font, grain, hash01,  # noqa: E402
                            lerp, paste, prog, radial, shake, sprite, text_sprite, vgrad, vignette)
from shortmaker.voice import Line  # noqa: E402

SLUG = "basement-breathing"
FORMAT = "Illustrated storybook scenes (painted scenes, slow camera moves, page captions)"
TITLE = "Something in Our Basement Breathes Every Night at Midnight"
DESCRIPTION = """Every night at exactly midnight, our locked basement starts breathing. In... and out. Last night it got faster. And louder. And closer to the door...

A spooky story with a very silly ending. What's the weirdest sound in YOUR house at night? Tell me below!

Original story, voice, art and sound made from scratch."""
HASHTAGS = ["#shorts", "#scarystories", "#funny", "#storytime", "#plottwist"]
CAPTION_STYLE = "storybook"

LINES = [
    Line("h1", "My basement breathes.", section="HOOK", who="Narrator", speed=1.1, pause=0.3),
    Line("h2", "Every night, at exactly midnight.", section="TENSION", who="Narrator", pause=0.3),
    Line("l3", "In... and out. In... and out.", who="Narrator", speed=1.35, pause=0.4),
    Line("l4", "Nobody's allowed down there. Dad keeps it locked.", who="Narrator", pause=0.4),
    Line("l5", "But last night, the breathing got faster.", who="Narrator", pause=0.2),
    Line("l6", "And louder. And closer to the door.", who="Narrator", speed=1.1, pause=0.4),
    Line("l7", "So I grabbed a flashlight... and turned the key.", section="SCARY", who="Narrator", pause=0.5),
    Line("l8", "Something down there was running. Right at me.", who="Narrator", speed=1.05, pause=0.9),
    Line("r1", "Workout complete! Great job, buddy!", section="TWIST", who="Treadmill", voice="lessac",
         fx="robot", speed=0.95, pause=0.4),
    Line("l9", "It was Dad's old treadmill.", who="Narrator", pause=0.3),
    Line("l10", "It has a run-with-a-buddy mode. The buddy... breathes.", who="Narrator", pause=0.4),
    Line("l11", "Dad turned it on in 2019, locked the door... and forgot.", who="Narrator", pause=0.4),
    Line("l12", "It has run four thousand miles. It's in better shape than all of us.", who="Narrator",
         pause=0.4),
    Line("q", "What's the weirdest sound in your house at night? Tell me below!", section="QUESTION",
         who="Narrator", pause=0.3),
]

NIGHT_TOP, NIGHT_BOT = (14, 10, 38), (52, 30, 80)
WARM = (255, 196, 110)


# ------------------------------------------------------------------ breathing rhythm

def breath_period(t, tl):
    if t < tl.start("l5"):
        return 2.4
    if t < tl.start("l7"):
        return 1.3
    return 0.8


BREATHS = []   # (start, period)


def setup(tl):
    BREATHS.clear()
    t = 0.3
    stop = tl.start("r1") - 0.6
    while t < stop:
        p = breath_period(t, tl)
        BREATHS.append((t, p))
        t += p


def breath_level(t):
    """0..1 'chest' level of the basement breathing."""
    for s, p in BREATHS:
        if s <= t < s + p:
            x = (t - s) / p
            return math.sin(math.pi * x) ** 2
    return 0.0


def sound(mix, tl):
    s = sfx
    mix.add_music("drone", 0.0, tl.start("r1") - 0.3, gain=0.32, fo=0.2)
    for st, p in BREATHS:
        loud = 0.35 if st < tl.start("l5") else (0.55 if st < tl.start("l7") else 0.75)
        mix.add(s.breath(p * 0.5, True), st, loud)
        mix.add(s.breath(p * 0.5, False), st + p * 0.5, loud * 0.9)
    mix.add(s.bell(1.2, 520), 0.95, 0.12)          # far-off midnight chime
    mix.add(s.heartbeat(10, 100), tl.start("l6"), 0.5)
    mix.add(s.click(), tl.word_at("l7", "flashlight"), 0.9)
    mix.add(s.creak(1.2, 200), tl.word_at("l7", "key") + 0.2, 0.7)
    mix.add(s.whirr(tl.start("r1") - tl.start("l8") + 0.3, 90), tl.start("l8") - 0.3, 0.6)
    for i in range(8):
        mix.add(s.footstep(0.7), tl.start("l8") + i * 0.32, 0.5)
    mix.add(s.sting(), tl.end("l8") + 0.05, 1.0)
    for i in range(3):
        mix.add(s.beep(2200, 0.1), tl.start("r1") - 0.45 + i * 0.13, 0.6)
    mix.add(s.whirr(1.5, 60), tl.start("r1") - 0.4, 0.3)
    mix.add(s.slide_whistle(False, 0.6), tl.start("l9"), 0.35)
    mix.add_music("playful", tl.start("l9") - 0.2, tl.duration, gain=0.22)
    mix.add(s.ka_ching(), tl.word_at("l12", "thousand"), 0.45)
    mix.add(s.chime(), tl.start("q"), 0.4)


def key_moments(tl):
    return [("house window breathing", tl.start("h2") + 0.5),
            ("locked door", tl.start("l4") + 1.5),
            ("door shaking", tl.end("l6") - 0.2),
            ("flashlight stairs", tl.end("l7") - 0.3),
            ("red eyes rush", tl.end("l8") - 0.3),
            ("treadmill reveal", tl.start("r1") + 0.8),
            ("buddy mode", tl.start("l10") + 1.5),
            ("dad 2019", tl.start("l11") + 1.5),
            ("4000 miles", tl.start("l12") + 1.8),
            ("question", tl.start("q") + 1.2)]


# ------------------------------------------------------------------ scenes

def stars_layer():
    def fn(d, s, im):
        for i in range(90):
            x, y = hash01(i, 1) * W, hash01(i, 2) * 900
            r = 1 + 2.5 * hash01(i, 3)
            d.ellipse((s(x - r), s(y - r), s(x + r), s(y + r)), fill=(255, 250, 230, int(120 + 135 * hash01(i, 4))))
    return sprite("stars", W, 1000, fn, ss=2)


def house_bg():
    def fn(d, s, im):
        # hills
        d.ellipse((s(-400), s(1250), s(900), s(2300)), fill=(30, 22, 52))
        d.ellipse((s(300), s(1300), s(1600), s(2300)), fill=(26, 18, 46))
        # bare tree
        d.line((s(140), s(1500), s(170), s(880)), fill=(18, 12, 30), width=s(34))
        for a, l, y in ((-40, 220, 1000), (35, 200, 1100), (-25, 160, 1240), (50, 140, 940)):
            r = math.radians(a)
            d.line((s(160), s(y), s(160 + math.sin(r) * l), s(y - math.cos(r) * l)), fill=(18, 12, 30), width=s(14))
        # house
        hx, hy = 300, 820
        d.rectangle((s(hx), s(hy), s(hx + 560), s(hy + 560)), fill=(40, 30, 66))
        d.polygon([(s(hx - 60), s(hy + 10)), (s(hx + 280), s(hy - 300)), (s(hx + 620), s(hy + 10))], fill=(30, 20, 52))
        d.rectangle((s(hx + 400), s(hy - 220), s(hx + 470), s(hy - 60)), fill=(30, 20, 52))
        for wx, wy in ((hx + 70, hy + 90), (hx + 340, hy + 90)):
            d.rectangle((s(wx), s(wy), s(wx + 150), s(wy + 150)), fill=(22, 16, 40))
            d.line((s(wx + 75), s(wy), s(wx + 75), s(wy + 150)), fill=(40, 30, 66), width=s(8))
            d.line((s(wx), s(wy + 75), s(wx + 150), s(wy + 75)), fill=(40, 30, 66), width=s(8))
        d.rectangle((s(hx + 225), s(hy + 330), s(hx + 335), s(hy + 560)), fill=(26, 18, 44))
        # ground
        d.rectangle((0, s(hy + 560), s(W), s(H)), fill=(22, 16, 38))
        # basement window (dark glass, glow drawn live)
        d.rectangle((s(hx + 380), s(hy + 585), s(hx + 520), s(hy + 650)), fill=(12, 8, 20))
    return sprite("house", W, H, fn, ss=2)


def scene_house(t, tl):
    img = vgrad(W, H, NIGHT_TOP, NIGHT_BOT).copy()
    paste(img, stars_layer(), 0, 0, "lt", alpha=0.7 + 0.3 * math.sin(t * 2))
    moon = sprite("moon2", 220, 220, lambda d, s, im: d.ellipse((0, 0, s(220) - 1, s(220) - 1), fill=(250, 240, 200)))
    paste(img, radial(600, 600, (200, 180, 255), 300, 0.35), 820, 330)
    paste(img, moon, 820, 330)
    paste(img, house_bg(), 0, 0, "lt")
    b = breath_level(t)
    wx, wy = 300 + 450, 820 + 617
    paste(img, radial(700, 400, (255, 120, 60), 260, 0.25 + 0.6 * b), wx, wy)
    d = ImageDraw.Draw(img)
    c = (int(120 + 135 * b), int(60 + 80 * b), 40)
    d.rectangle((wx - 70, wy - 32, wx + 70, wy + 33), fill=c)
    d.line((wx, wy - 32, wx, wy + 33), fill=(30, 20, 40), width=6)
    # fog puffs drift out of the window on each exhale
    for st, p in BREATHS:
        if st + p * 0.5 <= t < st + p * 2.5:
            k = (t - st - p * 0.5) / (p * 2)
            paste(img, radial(300, 200, (220, 210, 255), 140, 0.4 * (1 - k)), wx + 40 + 200 * k, wy - 40 - 120 * k,
                  scale=0.6 + 1.2 * k)
    # big midnight clock in the sky during h2
    if tl.start("h2") - 0.2 <= t < tl.start("l4"):
        k = ease_back(prog(t, tl.start("h2") - 0.2, 0.4))
        def clockfn(d, s, im):
            d.ellipse((0, 0, s(300) - 1, s(300) - 1), fill=(250, 244, 225), outline=(60, 40, 90), width=s(14))
            d.line((s(150), s(150), s(150), s(40)), fill=(60, 40, 90), width=s(16))
            d.line((s(150), s(150), s(150), s(60)), fill=(60, 40, 90), width=s(24))
            d.ellipse((s(135), s(135), s(165), s(165)), fill=(200, 60, 60))
        paste(img, sprite("clock", 300, 300, clockfn), 290, 430, scale=k)
        paste(img, text_sprite("12:00", "serif", 70, fill=(250, 240, 220), stroke=5, stroke_fill=(30, 20, 50)),
              290, 640, alpha=k)
    return img


def hallway_bg():
    def fn(d, s, im):
        d.rectangle((0, 0, s(W), s(H)), fill=(70, 52, 70))
        for i in range(0, W, 90):
            d.rectangle((s(i), 0, s(i + 45), s(1480)), fill=(78, 58, 78))
        d.rectangle((0, s(1480), s(W), s(H)), fill=(70, 45, 35))
        for i in range(0, W + 200, 160):
            d.line((s(i), s(1480), s(i - 200), s(H)), fill=(58, 36, 28), width=s(6))
        d.rectangle((0, s(1460), s(W), s(1490)), fill=(50, 34, 40))
        # door frame + door
        d.rectangle((s(260), s(420), s(820), s(1480)), fill=(40, 26, 26))
    return sprite("hall", W, H, fn, ss=2)


def door_sprite():
    def fn(d, s, im):
        d.rectangle((0, 0, s(500), s(1030)), fill=(96, 60, 44))
        for x0, y0, x1, y1 in ((50, 50, 450, 470), (50, 540, 450, 980)):
            d.rectangle((s(x0), s(y0), s(x1), s(y1)), outline=(70, 42, 30), width=s(14))
        d.ellipse((s(400), s(500), s(450), s(550)), fill=(220, 190, 90))
        # padlock + chain
        d.line((s(330), s(560), s(470), s(520)), fill=(150, 150, 160), width=s(14))
        d.arc((s(360), s(560), s(440), s(660)), 180, 360, fill=(170, 170, 180), width=s(16))
        d.rounded_rectangle((s(345), s(605), s(455), s(700)), s(14), fill=(200, 170, 60))
        d.ellipse((s(390), s(630), s(410), s(650)), fill=(60, 40, 20))
        # dad's sticky note
        d.rectangle((s(120), s(180), s(380), s(400)), fill=(255, 236, 120))
        f1 = font("serifit", s(48))
        d.text((s(250), s(250)), "DO NOT", font=f1, fill=(200, 40, 40), anchor="mm")
        d.text((s(250), s(310)), "OPEN!", font=f1, fill=(200, 40, 40), anchor="mm")
        d.text((s(250), s(370)), "- Dad", font=font("serifit", s(34)), fill=(60, 40, 40), anchor="mm")
    return sprite("door", 500, 1030, fn, ss=2)


def scene_hall(t, tl):
    img = hallway_bg().convert("RGB")
    b = breath_level(t)
    st = tl.start("l6")
    sh = 0 if t < st else 6 + 10 * prog(t, st, 2.0)
    dx, dy = shake(t, sh * b, 3)
    # light leaking under the door
    paste(img, radial(900, 260, (255, 110, 50), 420, 0.35 + 0.6 * b), 540, 1480)
    d = ImageDraw.Draw(img)
    d.rectangle((285, 1460, 795, 1478), fill=(int(150 + 105 * b), int(70 + 60 * b), 40))
    paste(img, door_sprite(), 540 + dx, 945 + dy, "mm", rot=dx * 0.15)
    # wall lamp light pool
    paste(img, radial(500, 500, WARM, 250, 0.25), 140, 500)
    img = Image.blend(img, Image.new("RGB", (W, H), (10, 6, 20)), 0.35)
    paste(img, vignette(W, H, 0.9), 0, 0, "lt")
    return img


def treadmill(lit=True, eyes=False):
    """Front view of a treadmill. In the dark its silhouette looks like a horned creature."""
    key = ("tread", lit, eyes)
    def fn(d, s, im):
        body = (70, 74, 86) if lit else (6, 4, 10)
        dark = (40, 42, 50) if lit else (6, 4, 10)
        # deck in perspective
        d.polygon([(s(160), s(820)), (s(740), s(820)), (s(900), s(1000)), (s(0), s(1000))], fill=dark)
        d.polygon([(s(230), s(820)), (s(670), s(820)), (s(780), s(960)), (s(120), s(960))],
                  fill=(28, 28, 34) if lit else (6, 4, 10))
        # uprights
        d.polygon([(s(220), s(820)), (s(270), s(820)), (s(300), s(300)), (s(260), s(300))], fill=body)
        d.polygon([(s(630), s(820)), (s(680), s(820)), (s(640), s(300)), (s(600), s(300))], fill=body)
        # handles curling up like horns
        d.arc((s(100), s(150), s(330), s(420)), 180, 300, fill=body, width=s(34))
        d.arc((s(570), s(150), s(800), s(420)), 240, 360, fill=body, width=s(34))
        # console "head"
        d.rounded_rectangle((s(250), s(170), s(650), s(380)), s(40), fill=body)
        if lit:
            d.rounded_rectangle((s(290), s(205), s(610), s(305)), s(14), fill=(30, 60, 40))
            for i in range(5):
                d.ellipse((s(310 + i * 62), s(325), s(350 + i * 62), s(360)), fill=(200, 200, 210))
        if eyes and not lit:
            for x in (345, 555):
                d.ellipse((s(x - 22), s(235), s(x + 22), s(279)), fill=(255, 40, 40) if not lit else (255, 70, 70))
    return sprite(key, 900, 1000, fn, ss=2)


def scene_stairs(t, tl):
    img = Image.new("RGB", (W, H), (6, 4, 12))
    d = ImageDraw.Draw(img)
    # stairs going down, visible only in the beam
    beam = Image.new("L", (W, H), 0)
    bd = ImageDraw.Draw(beam)
    sway = math.sin(t * 1.7) * 90 + math.sin(t * 4.3) * 25
    bx = 540 + sway
    bd.polygon([(500, H), (580, H), (bx + 330, 450), (bx - 330, 450)], fill=150)
    bd.ellipse((bx - 330, 330, bx + 330, 600), fill=200)
    beam = beam.filter(ImageFilter.GaussianBlur(30))
    lit = Image.new("RGB", (W, H), (70, 60, 72))
    ld = ImageDraw.Draw(lit)
    for i in range(9):
        y = 1900 - i * 150
        w = 900 - i * 70
        ld.rectangle((540 - w / 2, y - 40, 540 + w / 2, y), fill=(110, 84, 70))
        ld.rectangle((540 - w / 2, y - 150, 540 + w / 2, y - 40), fill=(80, 60, 52))
    img = Image.composite(lit, img, beam)
    st = tl.start("l8")
    if t >= st:  # the thing rushes up out of the dark
        k = ease_in(prog(t, st, tl.end("l8") + 0.3 - st))
        th = treadmill(lit=False, eyes=True)
        sc = lerp(0.35, 2.2, k)
        sx, sy = shake(t, 4 + 20 * k, 1)
        paste(img, radial(500, 300, (255, 30, 30), 250, 0.4 + 0.4 * k), 540 + sx, lerp(520, 700, k) + sy, scale=sc)
        paste(img, th, 540 + sx, lerp(600, 1250, k) + sy, scale=sc)
    paste(img, vignette(W, H, 1.0, inner=0.2), 0, 0, "lt")
    if t > tl.end("l8") + 0.05:   # flash on the scare
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 1 - prog(t, tl.end("l8") + 0.05, 0.4))
    return img


def basement_bg():
    def fn(d, s, im):
        d.rectangle((0, 0, s(W), s(H)), fill=(150, 150, 160))
        for y in range(0, 1350, 110):
            off = 0 if (y // 110) % 2 else 110
            for x in range(-off, W, 220):
                d.rectangle((s(x + 4), s(y + 4), s(x + 216), s(y + 106)), fill=(160, 160, 170))
        d.rectangle((0, s(1350), s(W), s(H)), fill=(110, 112, 120))
        # boxes
        for x, y, w, h, lab in ((40, 1080, 260, 280, "XMAS"), (60, 870, 220, 210, "DAD'S\nSTUFF"),
                                (800, 1120, 240, 240, "2019\nTAXES")):
            d.rectangle((s(x), s(y), s(x + w), s(y + h)), fill=(190, 150, 100), outline=(150, 110, 70), width=s(6))
            d.text((s(x + w / 2), s(y + h / 2)), lab, font=font("sans", s(40)), fill=(90, 60, 40), anchor="mm",
                   align="center")
        # bare bulb
        d.line((s(540), 0, s(540), s(160)), fill=(40, 40, 40), width=s(6))
        d.ellipse((s(505), s(150), s(575), s(230)), fill=(255, 245, 190))
    return sprite("basement", W, H, fn, ss=2)


def scene_reveal(t, tl):
    img = basement_bg().convert("RGB")
    paste(img, radial(1400, 1400, (255, 240, 180), 700, 0.35), 540, 190)
    s0 = tl.start("r1")
    k = ease_back(prog(t, s0 - 0.2, 0.5), 1.2)
    th = treadmill(lit=True)
    paste(img, th, 540, 1300, "mb", scale=lerp(1.15, 1.0, k))
    d = ImageDraw.Draw(img)
    # LCD text on the console (console top-left at x=90+250..)
    ox, oy = 540 - 450, 1300 - 1000
    lcd = ("WORKOUT", "COMPLETE!") if t < tl.start("l10") else ("RUN WITH", "A BUDDY")
    if t >= tl.start("l12"):
        lcd = ("TOTAL", "MILES")
    f = font("mono", 46)
    d.text((ox + 450, oy + 230), lcd[0], font=f, fill=(140, 255, 160), anchor="mm")
    d.text((ox + 450, oy + 280), lcd[1], font=f, fill=(140, 255, 160), anchor="mm")
    # belt stripes still moving
    for i in range(6):
        ph = (t * 1.6 + i / 6) % 1
        y = oy + 830 + ph * 120
        wd = lerp(220, 330, ph)
        d.line((540 - wd, y, 540 + wd, y), fill=(55, 55, 62), width=5)
    # sweatband on the handle
    d.rounded_rectangle((ox + 140, oy + 230, ox + 210, oy + 280), 18, fill=(255, 80, 120))
    # "buddy" speaker breathing lines
    if tl.start("l10") <= t < tl.start("l11"):
        b = breath_level(t) if BREATHS else 0.5
        for i in range(3):
            r = 40 + i * 35 + 20 * math.sin(t * 6)
            d.arc((ox + 450 - r, oy + 160 - r, ox + 450 + r, oy + 160 + r), 215, 325, fill=(255, 220, 90), width=8)
        tag = text_sprite("BUDDY MODE: ON", "black", 70, fill=(255, 225, 60), stroke=8, stroke_fill=(40, 20, 50))
        paste(img, tag, 540, 230, scale=ease_back(prog(t, tl.start("l10"), 0.3)), rot=-4)
    if t >= tl.start("l12"):
        n = int(lerp(0, 4012, ease_out(prog(t, tl.start("l12"), 2.2))))
        num = text_sprite(f"{n:,}", "black", 170, fill=(255, 225, 60), stroke=12, stroke_fill=(40, 20, 50))
        paste(img, num, 540, 300, scale=1 + 0.04 * math.sin(t * 10))
        paste(img, text_sprite("MILES", "black", 80, fill=(255, 255, 255), stroke=8, stroke_fill=(40, 20, 50)),
              540, 440)
        # little gold medal on the console
        def medal(d, s, im):
            d.polygon([(s(30), 0), (s(60), 0), (s(75), s(70)), (s(45), s(90)), (s(15), s(70))], fill=(70, 120, 255))
            d.ellipse((s(5), s(70), s(85), s(150)), fill=(255, 205, 60), outline=(200, 140, 30), width=s(6))
        paste(img, sprite("medal", 90, 150, medal), 540, oy + 440, rot=math.sin(t * 3) * 10)
    if t < s0 + 0.3:   # lights flicking on
        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 0.7 * (1 - prog(t, s0 - 0.2, 0.5)))
    return img


def dad_sprite():
    def fn(d, s, im):
        d.rounded_rectangle((s(60), s(330), s(400), s(900)), s(80), fill=(90, 120, 200))   # sweater
        d.ellipse((s(80), s(40), s(380), s(360)), fill=(236, 190, 150))
        d.chord((s(80), s(20), s(380), s(220)), 180, 360, fill=(100, 70, 50))
        d.ellipse((s(150), s(170), s(185), s(205)), fill=(40, 30, 30))
        d.ellipse((s(275), s(170), s(310), s(205)), fill=(40, 30, 30))
        d.line((s(140), s(140), s(190), s(155)), fill=(100, 70, 50), width=s(10))
        d.line((s(320), s(140), s(270), s(155)), fill=(100, 70, 50), width=s(10))
        d.rectangle((s(170), s(250), s(290), s(275)), fill=(255, 255, 255))   # awkward grin
        d.arc((s(160), s(200), s(300), s(300)), 20, 160, fill=(120, 50, 50), width=s(8))
        d.ellipse((s(360), s(60), s(395), s(115)), fill=(120, 190, 255))     # sweat drop
        d.line((s(400), s(420), s(470), s(250)), fill=(90, 120, 200), width=s(60))   # hand rubbing head
        d.ellipse((s(440), s(200), s(510), s(270)), fill=(236, 190, 150))
    return sprite("dad", 520, 900, fn, ss=2)


def scene_dad(t, tl):
    img = vgrad(W, H, (90, 70, 110), (60, 40, 70)).copy()
    d = ImageDraw.Draw(img)
    # calendar 2019
    d.rectangle((640, 240, 960, 600), fill=(250, 248, 240), outline=(60, 40, 60), width=8)
    d.rectangle((640, 240, 960, 330), fill=(220, 60, 70))
    d.text((800, 285), "2019", font=font("black", 64), fill=(255, 255, 255), anchor="mm")
    for i in range(4):
        for j in range(4):
            d.rectangle((670 + j * 72, 360 + i * 58, 720 + j * 72, 400 + i * 58), fill=(220, 215, 210))
    # cobwebs on the calendar = it's been a while
    d.line((960, 600, 860, 520), fill=(230, 230, 240), width=3)
    d.line((960, 600, 900, 480), fill=(230, 230, 240), width=3)
    d.arc((880, 500, 1040, 680), 180, 270, fill=(230, 230, 240), width=3)
    bob = math.sin(t * 3) * 8
    paste(img, dad_sprite(), 400, 1380 + bob, "mb")
    # keys on a ring
    keys = sprite("keys", 160, 160, lambda d, s, im: (
        d.ellipse((s(10), s(10), s(80), s(80)), outline=(220, 200, 90), width=s(10)),
        d.rectangle((s(60), s(60), s(150), s(85)), fill=(200, 200, 210)),
        d.rectangle((s(120), s(85), s(135), s(110)), fill=(200, 200, 210))))
    paste(img, keys, 700, 1100, rot=math.sin(t * 5) * 20)
    paste(img, text_sprite("oops.", "serifit", 110, fill=(255, 240, 220), stroke=6, stroke_fill=(40, 20, 50)),
          780, 860, rot=8, scale=ease_back(prog(t, tl.word_at("l11", "forgot"), 0.3)))
    return img


SCENES = [  # (first line id, scene fn)
    ("h1", scene_house), ("l4", scene_hall), ("l7", scene_stairs),
    ("r1", scene_reveal), ("l11", scene_dad), ("l12", scene_reveal)]


def scene_at(t, tl):
    cur = SCENES[0]
    for i, (lid, fn) in enumerate(SCENES):
        if t >= tl.start(lid) - (0.25 if lid != "r1" else 0.2):
            cur = (i, lid, fn)
    return cur


def draw(t, tl, cap):
    i, lid, fn = scene_at(t, tl)
    img = fn(t, tl)
    # slow storybook push-in on every scene
    s0 = tl.start(lid)
    z = 1.0 + 0.06 * clamp((t - s0) / 8)
    if fn is scene_hall and t >= tl.start("l6"):
        z += 0.12 * ease_io(prog(t, tl.start("l6"), tl.end("l6") - tl.start("l6") + 0.5))
    if z > 1.001:
        cw, ch = W / z, H / z
        img = img.crop((int((W - cw) / 2), int((H - ch) / 2), int((W + cw) / 2), int((H + ch) / 2))).resize((W, H), Image.BILINEAR)
    # page-turn style fade from the previous scene
    if i > 0:
        k = prog(t, tl.start(lid) - (0.25 if lid != "r1" else 0.2), 0.3)
        if k < 1 and SCENES[i - 1][1] is not fn:
            prev = SCENES[i - 1][1](t, tl)
            img = Image.blend(prev, img, ease_io(k))
    if t >= tl.start("q") - 0.1:
        k = ease_out(prog(t, tl.start("q") - 0.1, 0.4))
        img = Image.blend(img, Image.new("RGB", (W, H), (20, 12, 30)), 0.68 * k)
        card = text_sprite("What do YOU hear\nat night?", "serif", 96, fill=(255, 225, 120), stroke=7,
                           stroke_fill=(30, 15, 40))
        paste(img, card, W / 2, 760, scale=lerp(0.6, 1, ease_back(k)), alpha=k)
        paste(img, text_sprite("↓ comments ↓", "serifit", 70, fill=(255, 255, 255), stroke=5,
                               stroke_fill=(30, 15, 40)), W / 2, 960 + 10 * math.sin(t * 6), alpha=k)
    cap.draw(img, t)
    return grain(img, t, 14)


if __name__ == "__main__":
    main(sys.modules[__name__], HERE)
