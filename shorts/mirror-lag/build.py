"""Don't Look in the Mirror After Midnight: narrated POV format (you are the camera)."""
import math
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from shortmaker import sfx  # noqa: E402
from shortmaker.build import main  # noqa: E402
from shortmaker.gfx import (W, H, clamp, ease_back, ease_io, ease_out, font, lerp, paste,  # noqa: E402
                            prog, radial, sprite, text_sprite, vignette, grain)
from shortmaker.voice import Line  # noqa: E402

SLUG = "mirror-lag"
FORMAT = "Narrated POV (first-person camera, second-person narration)"
TITLE = "POV: Your Reflection Stops Copying You at Midnight"
DESCRIPTION = """It's midnight. You wave at the mirror... and your reflection waves back half a second late. Then it stops copying you completely.

A funny-scary POV story. What song would YOUR reflection refuse to dance to? Comment below!

Original story, voice, art and sound made from scratch."""
HASHTAGS = ["#shorts", "#pov", "#scarystories", "#funny", "#mirror"]
CAPTION_STYLE = "pop"

LINES = [
    Line("h1", "Your reflection just blinked. You didn't.", section="HOOK", who="Narrator", pause=0.35),
    Line("l2", "It's midnight. You're brushing your teeth, with music playing on your phone.",
         section="TENSION", who="Narrator", pause=0.3),
    Line("l3", "You wave. It waves back... half a second late.", who="Narrator", pause=0.4),
    Line("l4", "You step left. It steps left... slowly.", who="Narrator", pause=0.4),
    Line("l5", "You stop. It doesn't.", who="Narrator", speed=1.1, pause=0.5),
    Line("l6", "It leans closer to the glass.", who="Narrator", speed=1.15, pause=0.4),
    Line("l7", "The lights flicker... and it whispers...", section="SCARY", who="Narrator", speed=1.15, pause=0.5),
    Line("r1", "Please. Change. The song.", who="Reflection", fx="deep", speed=1.2, pause=0.7),
    Line("l8", "For fourteen years, it has copied every dance move you've ever done.", section="TWIST",
         who="Narrator", pause=0.2),
    Line("l9", "The floss. The robot. That thing you did at the wedding.", who="Narrator", pause=0.4),
    Line("r2", "I can't do it anymore.", who="Reflection", fx="deep", speed=1.05, pause=0.4),
    Line("l10", "So now it picks the music. And honestly? It dances way better than you.",
         who="Narrator", pause=0.4),
    Line("q", "What song would your reflection refuse to dance to? Comment below!", section="QUESTION",
         who="Narrator", pause=0.3),
]

MX0, MY0, MX1, MY1 = 150, 250, 930, 1160   # mirror glass rect
MW, MH = MX1 - MX0, MY1 - MY0
SS = 2  # supersampling for the mirror scene

SKIN, HOOD, HAIR = (238, 196, 164), (64, 150, 170), (70, 48, 40)


def setup(tl):
    pass


def sound(mix, tl):
    s = sfx
    mix.add_music("drone_high", 0.0, tl.start("l2"), gain=0.18)
    mix.add(s.chime((1975.5, 1568.0), 0.12), tl.word_at("h1", "blinked"), 0.3)
    # "your" song on the phone: tinny playful music, cut off when the reflection stops
    mix.add_music("playful", tl.start("l2"), tl.start("l5") + 0.1, gain=0.12, fo=0.05)
    mix.add(s.scribble(1.4), tl.word_at("l2", "brushing"), 0.25)
    mix.add(s.slide_whistle(False, 0.5), tl.start("l5") + 0.05, 0.35)  # music winds down
    mix.add_music("drone", tl.start("l5"), tl.start("l8"), gain=0.3)
    mix.add(s.heartbeat(7, 84), tl.start("l6"), 0.55)
    mix.add(s.flicker(1.4), tl.word_at("l7", "flicker"), 0.7)
    mix.add(s.whoosh(0.5), tl.start("r1") - 0.4, 0.5)
    mix.add(s.sting(), tl.start("r1") - 0.05, 0.6)
    mix.add(s.click(), tl.start("l8") - 0.15, 0.8)
    for w in ("floss", "robot", "wedding"):
        mix.add(s.pop(), tl.word_at("l9", w), 0.5)
    mix.add(s.boing(), tl.end("r2") + 0.05, 0.5)
    mix.add_music("playful", tl.start("l10"), tl.duration, gain=0.26)
    mix.add(s.chime(), tl.start("q"), 0.35)


def key_moments(tl):
    return [("blink", tl.word_at("h1", "blinked") + 0.1),
            ("wave lag", tl.word_at("l3", "back") + 0.2),
            ("leans closer", tl.end("l6")),
            ("lights out whisper", tl.start("r1") + 0.6),
            ("arms crossed", tl.start("l8") + 1.0),
            ("robot pose", tl.word_at("l9", "robot") + 0.2),
            ("dancing + playlist", tl.start("l10") + 2.5),
            ("question", tl.start("q") + 1.2)]


# ------------------------------------------------------------------ poses

def base_pose():
    return dict(x=0.0, y=0.0, scale=1.0, la=(8, 4), ra=(8, 4), eyes="open", mouth="flat", brows="none",
                shades=False, brush=False, tilt=0.0, look=0.0, foam=False)


def you_pose(t, tl):
    p = base_pose()
    if tl.start("l2") <= t < tl.start("l3"):
        p["ra"] = (-25, -150 + 12 * math.sin(t * 25))
        p["brush"] = True
        p["foam"] = True
    wt = tl.word_at("l3", "wave")
    if wt <= t < wt + 1.6:
        p["ra"] = (140, 165 + 28 * math.sin((t - wt) * 12))
        p["mouth"] = "smile"
    st = tl.word_at("l4", "left")
    p["x"] = -110 * ease_io(prog(t, st - 0.4, 0.35))
    return p


def refl_pose(t, tl):
    if t < tl.start("l3"):
        p = you_pose(t, tl)
        if tl.word_at("h1", "blinked") <= t < tl.word_at("h1", "blinked") + 0.22:
            p["eyes"] = "closed"
        return p
    if t < tl.start("l5"):
        p = you_pose(t - 0.55, tl)
        st = tl.word_at("l4", "left")
        p["x"] = -110 * ease_io(prog(t, st + 0.2, 1.6))
        p["mouth"] = "flat"
        return p
    p = base_pose()
    p["x"] = -110
    if t < tl.start("l6"):    # keeps swaying when you stop
        k = t - tl.start("l5")
        p["x"] += 40 * math.sin(k * 3.2)
        p["la"] = (20 + 15 * math.sin(k * 3.2), 10)
        p["ra"] = (20 - 15 * math.sin(k * 3.2), 10)
        p["tilt"] = 6 * math.sin(k * 3.2)
        p["look"] = 1
        return p
    if t < tl.start("l8") - 0.15:   # leans closer, then the whisper in the dark
        k = ease_io(prog(t, tl.start("l6"), 1.6))
        p["x"] = lerp(-110, 0, k)
        p["scale"] = lerp(1.0, 1.75, k)
        p["y"] = lerp(0, 120, k)
        p["eyes"] = "wide"
        if t >= tl.start("r1"):
            p["eyes"] = "glow"
            p["mouth"] = "o" if (t * 6) % 1 < 0.5 else "flat"
        return p
    if t < tl.start("l9"):   # arms crossed, unimpressed
        p.update(x=0, la=(-30, -95), ra=(-30, -95), brows="angry", mouth="frown")
        return p
    if t < tl.start("r2"):   # forced dance moves
        w1, w2, w3 = (tl.word_at("l9", w) for w in ("floss", "robot", "wedding"))
        p.update(x=0, brows="sad", mouth="flat")
        if t < w2:
            s = math.sin((t - w1) * 14)
            p["la"] = (35 * s, 20 * s)
            p["ra"] = (-35 * s, -20 * s)
            p["x"] = 30 * s
        elif t < w3:
            s = 1 if (t * 4) % 1 < 0.5 else -1
            p["la"] = (90, 90 + 90 * s)
            p["ra"] = (90, 90 - 90 * s)
            p["tilt"] = 8 * s
        else:
            k = t - w3
            p["la"] = (150 + 25 * math.sin(k * 17), 175 + 40 * math.sin(k * 23))
            p["ra"] = (150 + 25 * math.sin(k * 19), 175 + 40 * math.sin(k * 13))
            p["x"] = 50 * math.sin(k * 9)
            p["mouth"] = "o"
        return p
    if t < tl.start("l10"):  # slump
        p.update(x=0, la=(2, 0), ra=(2, 0), brows="sad", mouth="frown", tilt=-12, y=30)
        return p
    # dancing with sunglasses
    k = t - tl.start("l10")
    b = math.sin(k * 2 * math.pi * 128 / 60 / 2)
    p.update(x=60 * b, y=-20 * abs(b), shades=True, mouth="grin", tilt=8 * b,
             la=(150 + 20 * b, 170 - 20 * b), ra=(150 - 20 * b, 170 + 20 * b))
    return p


# ------------------------------------------------------------------ drawing

def limb(d, x, y, side, a1, a2, L1, L2, w, col, hand=True):
    r1, r2 = math.radians(a1), math.radians(a2)
    ex, ey = x + side * math.sin(r1) * L1, y + math.cos(r1) * L1
    hx, hy = ex + side * math.sin(r2) * L2, ey + math.cos(r2) * L2
    d.line((x, y, ex, ey), fill=col, width=int(w))
    d.line((ex, ey, hx, hy), fill=col, width=int(w))
    for px, py in ((x, y), (ex, ey)):
        d.ellipse((px - w / 2, py - w / 2, px + w / 2, py + w / 2), fill=col)
    if hand:
        r = w * 0.62
        d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=SKIN)
    return hx, hy


def person(d, cx, cy, p, S):
    """Draw the figure. cx, cy = neck position (in supersampled px), S = scale factor."""
    def s(v):
        return v * S
    # torso (hoodie)
    d.rounded_rectangle((cx - s(150), cy + s(10), cx + s(150), cy + s(560)), s(90), fill=HOOD)
    d.polygon([(cx - s(40), cy + s(20)), (cx + s(40), cy + s(20)), (cx, cy + s(90))], fill=(44, 115, 132))
    d.line((cx - s(25), cy + s(60), cx - s(30), cy + s(190)), fill=(230, 230, 230), width=int(s(8)))
    d.line((cx + s(25), cy + s(60), cx + s(30), cy + s(190)), fill=(230, 230, 230), width=int(s(8)))
    d.rounded_rectangle((cx - s(90), cy + s(280), cx + s(90), cy + s(380)), s(30), fill=(54, 132, 150))
    # arms
    hands = []
    for side, a in ((-1, p["la"]), (1, p["ra"])):
        hands.append(limb(d, cx + side * s(125), cy + s(60), side, a[0], a[1], s(150), s(140), s(62), HOOD))
    if p["brush"]:
        hx, hy = hands[1]
        d.line((hx, hy, hx - s(70), hy - s(10)), fill=(90, 200, 255), width=int(s(16)))
    return hands


def head(d, cx, cy, p, S, glow_layer=None):
    def s(v):
        return v * S
    hy = cy - s(150)
    d.rounded_rectangle((cx - s(30), cy - s(40), cx + s(30), cy + s(30)), s(10), fill=SKIN)
    d.ellipse((cx - s(135), hy - s(150), cx + s(135), hy + s(150)), fill=SKIN)
    # ears
    for side in (-1, 1):
        d.ellipse((cx + side * s(135) - s(25), hy - s(20), cx + side * s(135) + s(25), hy + s(45)), fill=SKIN)
    # messy midnight hair
    d.chord((cx - s(145), hy - s(170), cx + s(145), hy + s(60)), 180, 360, fill=HAIR)
    for i, (dx, r) in enumerate([(-100, 50), (-40, 60), (30, 55), (95, 48), (0, 45)]):
        d.ellipse((cx + s(dx - r), hy - s(150) - s(r * 0.8), cx + s(dx + r), hy - s(150) + s(r * 0.9)), fill=HAIR)
    ey = hy + s(10)
    look = p["look"] * s(12)
    for side in (-1, 1):
        ex = cx + side * s(55)
        if p["shades"]:
            continue
        if p["eyes"] == "closed":
            d.line((ex - s(28), ey, ex + s(28), ey), fill=(40, 30, 30), width=int(s(8)))
        elif p["eyes"] == "glow":
            d.ellipse((ex - s(30), ey - s(34), ex + s(30), ey + s(34)), fill=(10, 10, 10))
        else:
            r = s(34) if p["eyes"] == "wide" else s(28)
            d.ellipse((ex - r * 0.85, ey - r, ex + r * 0.85, ey + r), fill=(255, 255, 255))
            pr = s(14) if p["eyes"] == "wide" else s(16)
            d.ellipse((ex - pr + look, ey - pr, ex + pr + look, ey + pr), fill=(35, 30, 40))
        if p["brows"] == "angry":
            d.line((ex - side * s(40), ey - s(62), ex + side * s(30), ey - s(42)), fill=HAIR, width=int(s(14)))
        elif p["brows"] == "sad":
            d.line((ex - side * s(40), ey - s(42), ex + side * s(30), ey - s(60)), fill=HAIR, width=int(s(14)))
    if p["shades"]:
        d.rounded_rectangle((cx - s(120), ey - s(35), cx - s(10), ey + s(35)), s(18), fill=(20, 20, 30))
        d.rounded_rectangle((cx + s(10), ey - s(35), cx + s(120), ey + s(35)), s(18), fill=(20, 20, 30))
        d.line((cx - s(10), ey - s(15), cx + s(10), ey - s(15)), fill=(20, 20, 30), width=int(s(10)))
        d.line((cx - s(95), ey - s(20), cx - s(60), ey - s(20)), fill=(140, 200, 255), width=int(s(8)))
    my = hy + s(85)
    m = p["mouth"]
    if p["foam"]:
        for i in range(6):
            d.ellipse((cx - s(50) + s(i * 18), my - s(12) + s((i % 2) * 8), cx - s(20) + s(i * 18),
                       my + s(18) + s((i % 2) * 8)), fill=(250, 250, 255))
    elif m == "smile":
        d.arc((cx - s(50), my - s(40), cx + s(50), my + s(25)), 20, 160, fill=(90, 40, 40), width=int(s(9)))
    elif m == "grin":
        d.chord((cx - s(60), my - s(35), cx + s(60), my + s(40)), 0, 180, fill=(110, 30, 40))
        d.rectangle((cx - s(45), my + s(2), cx + s(45), my + s(14)), fill=(255, 255, 255))
    elif m == "o":
        d.ellipse((cx - s(18), my - s(10), cx + s(18), my + s(28)), fill=(60, 20, 30))
    elif m == "frown":
        d.arc((cx - s(45), my, cx + s(45), my + s(50)), 200, 340, fill=(90, 40, 40), width=int(s(9)))
    else:
        d.line((cx - s(35), my + s(5), cx + s(35), my + s(5)), fill=(90, 40, 40), width=int(s(9)))


def mirror_scene(t, tl, p, dark):
    w, h = MW * SS, MH * SS
    img = Image.new("RGB", (w, h), (186, 206, 214))
    d = ImageDraw.Draw(img)
    # reflected bathroom behind you: tiles, door, towel
    for yy in range(0, h, 90 * SS):
        d.line((0, yy, w, yy), fill=(168, 190, 200), width=3 * SS)
    for xx in range(0, w, 90 * SS):
        d.line((xx, 0, xx, h), fill=(168, 190, 200), width=3 * SS)
    d.rectangle((520 * SS, 80 * SS, 760 * SS, h), fill=(150, 110, 90))
    d.ellipse((540 * SS, 520 * SS, 565 * SS, 545 * SS), fill=(230, 200, 120))
    d.rectangle((40 * SS, 160 * SS, 180 * SS, 470 * SS), fill=(230, 110, 120))
    d.rectangle((40 * SS, 160 * SS, 180 * SS, 190 * SS), fill=(200, 80, 95))
    if tl.start("l10") <= t:  # disco lights in the mirror world
        for i in range(5):
            a = t * 2 + i * 1.3
            c = [(255, 80, 160), (80, 200, 255), (255, 230, 60), (120, 255, 140), (190, 110, 255)][i]
            x = (math.sin(a) * 0.5 + 0.5) * w
            y = (math.cos(a * 1.3) * 0.5 + 0.5) * h * 0.6
            g = radial(300, 300, c, 150, 0.55)
            img.paste(g, (int(x - 150), int(y - 150)), g)
    S = SS * p["scale"]
    cx = (MW / 2 + p["x"]) * SS
    cy = (540 + p["y"]) * SS + (p["scale"] - 1) * 200 * SS
    person(d, cx, cy, p, S)
    head(d, cx, cy, p, S)
    if p["tilt"]:
        pass
    if tl.start("l10") <= t:   # the reflection's playlist
        ph = Image.new("RGBA", (300 * SS, 170 * SS), (0, 0, 0, 0))
        pd = ImageDraw.Draw(ph)
        pd.rounded_rectangle((0, 0, ph.width - 1, ph.height - 1), 24 * SS, fill=(25, 25, 35, 235))
        pd.text((20 * SS, 18 * SS), "NOW PLAYING", font=font("bold", 24 * SS), fill=(140, 220, 160))
        pd.text((20 * SS, 58 * SS), "Reflection's", font=font("black", 38 * SS), fill=(255, 255, 255))
        pd.text((20 * SS, 104 * SS), "Bangers  vol. 1", font=font("black", 38 * SS), fill=(255, 225, 60))
        img.paste(ph, (int(w - ph.width - 30 * SS), int(40 * SS)), ph)
    img = img.resize((MW, MH), Image.BILINEAR)
    if dark > 0:
        img = Image.blend(img, Image.new("RGB", img.size, (5, 6, 10)), dark)
    if p["eyes"] == "glow" and dark > 0.5:
        S1 = p["scale"]
        hx = MW / 2 + p["x"]
        hy = 540 + p["y"] + (p["scale"] - 1) * 200 - 140 * S1
        for side in (-1, 1):
            gx = hx + side * 55 * S1
            paste(img, radial(240, 240, (255, 240, 120), 120, 0.9), gx, hy, "mm")
            paste(img, radial(80, 80, (255, 255, 230), 40, 1.0, 0.6), gx, hy, "mm")
    return img


def foreground_hand(img, t, tl, p, dark):
    """Your own hand at the bottom-right of the frame (you are the camera)."""
    wave = p["ra"][0] > 100
    brushing = p["brush"]
    if wave:
        k = math.sin(t * 12)
        x, y, rot = 830 + 30 * k, 1500, 20 * k
    elif brushing:
        x, y, rot = 860 + 10 * math.sin(t * 25), 1640, -25
    else:
        x, y, rot = 900, 1700, -10
    def fn(d, s, im):
        d.rounded_rectangle((s(90), s(240), s(250), s(520)), s(40), fill=(60, 140, 160))
        d.rounded_rectangle((s(60), s(80), s(280), s(300)), s(90), fill=SKIN)
        for i in range(4):
            d.rounded_rectangle((s(70 + i * 52), s(0 + abs(i - 1.5) * 18), s(116 + i * 52), s(150)), s(23), fill=SKIN)
        d.rounded_rectangle((s(0), s(150), s(110), s(205)), s(27), fill=SKIN)
    hand = sprite("hand", 300, 520, fn)
    paste(img, hand, x, y, "mt", rot=rot, alpha=1.0 - 0.85 * dark)
    if brushing and not wave:
        b = sprite("brush", 60, 420, lambda d, s, im: (
            d.rounded_rectangle((s(15), s(60), s(45), s(420)), s(14), fill=(90, 200, 255)),
            d.rounded_rectangle((s(5), 0, s(55), s(80)), s(10), fill=(250, 250, 255))))
        paste(img, b, x - 120, y - 150, "mm", rot=-35)


def bathroom(t, tl, dark):
    img = Image.new("RGB", (W, H), (205, 220, 226))
    d = ImageDraw.Draw(img)
    for yy in range(0, H, 108):
        d.line((0, yy, W, yy), fill=(188, 205, 212), width=4)
    for xx in range(0, W, 108):
        d.line((xx, 0, xx, H), fill=(188, 205, 212), width=4)
    # mirror frame
    d.rounded_rectangle((MX0 - 34, MY0 - 34, MX1 + 34, MY1 + 34), 46, fill=(120, 84, 60))
    d.rounded_rectangle((MX0 - 14, MY0 - 14, MX1 + 14, MY1 + 14), 30, fill=(92, 62, 44))
    # lamp above
    d.rounded_rectangle((380, 150, 700, 205), 25, fill=(240, 240, 230))
    # counter + sink (foreground)
    d.rectangle((0, 1240, W, H), fill=(236, 232, 226))
    d.rectangle((0, 1240, W, 1275), fill=(214, 208, 200))
    d.ellipse((300, 1330, 780, 1520), fill=(214, 220, 226))
    d.ellipse((330, 1350, 750, 1500), fill=(190, 200, 208))
    d.rounded_rectangle((515, 1250, 565, 1360), 18, fill=(170, 176, 184))
    # phone playing music, leaning on the wall
    pl = Image.new("RGBA", (130, 230), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pl)
    pd.rounded_rectangle((0, 0, 129, 229), 22, fill=(25, 25, 32))
    pd.rounded_rectangle((9, 10, 120, 219), 16, fill=(60, 40, 110) if t < tl.start("l5") else (30, 30, 40))
    paste(img, pl, 90, 1290, "mb", rot=6)
    if tl.start("l2") <= t < tl.start("l5"):
        for i in range(3):
            ph = (t * 0.7 + i / 3) % 1
            note = text_sprite("♪", "sans", 70, fill=(120, 80, 220))
            paste(img, note, 100 + 40 * math.sin(ph * 6 + i), 1150 - ph * 260, "mm", alpha=1 - ph)
    mirror = mirror_scene(t, tl, refl_pose(t, tl), dark)
    img.paste(mirror, (MX0, MY0))
    # glass sheen
    sheen = sprite("sheen", MW, MH, lambda d, s, im: d.polygon(
        [(s(MW * 0.55), 0), (s(MW * 0.7), 0), (s(MW * 0.35), s(MH)), (s(MW * 0.2), s(MH))], fill=(255, 255, 255, 34)))
    paste(img, sheen, MX0, MY0, "lt", alpha=1 - dark)
    if dark > 0:
        k = dark * 0.92
        full = Image.new("RGB", (W, H), (4, 5, 9))
        mask = Image.new("L", (W, H), int(255 * k))
        ImageDraw.Draw(mask).rectangle((MX0, MY0, MX1, MY1), fill=0)
        img = Image.composite(full, img, mask)
    foreground_hand(img, t, tl, you_pose(t, tl), dark)
    return img


def darkness(t, tl):
    ft = tl.word_at("l7", "flicker")
    if t < ft:
        return 0.0
    if t < tl.start("r1") - 0.1:
        return 0.85 if math.sin((t - ft) * 37) * math.sin((t - ft) * 11) > 0.1 else 0.2
    if t < tl.start("l8") - 0.15:
        return 0.93
    return 0.0


def draw(t, tl, cap):
    dark = darkness(t, tl)
    img = bathroom(t, tl, dark)
    if tl.start("l6") <= t < tl.start("l8"):
        paste(img, vignette(W, H, 0.8, (0, 0, 0)), 0, 0, "lt")
    # POV sticker
    sticker = text_sprite("POV: it's midnight and your\nreflection has opinions", "black", 50,
                          fill=(20, 20, 20), spacing=2)
    box = Image.new("RGBA", (sticker.width + 40, sticker.height + 20), (0, 0, 0, 0))
    ImageDraw.Draw(box).rounded_rectangle((0, 0, box.width - 1, box.height - 1), 24, fill=(255, 255, 255, 240))
    box.paste(sticker, (20, 10), sticker)
    paste(img, box, W / 2, 110, "mt", alpha=0.25 if dark > 0.5 else 1.0)
    if tl.start("l9") <= t < tl.start("r2"):   # dance-move labels
        for wd in ("floss", "robot", "wedding"):
            wt = tl.word_at("l9", wd)
            nxt = {"floss": tl.word_at("l9", "robot"), "robot": tl.word_at("l9", "wedding"),
                   "wedding": tl.start("r2")}[wd]
            if wt <= t < nxt:
                lab = {"floss": "THE FLOSS", "robot": "THE ROBOT", "wedding": "THE WEDDING"}[wd]
                k = ease_back(prog(t, wt, 0.2))
                paste(img, text_sprite(lab, "black", 90, fill=(255, 90, 140), stroke=9), W / 2, 420, "mm",
                      scale=k, rot=-5)
    if t >= tl.start("q") - 0.1:
        k = ease_out(prog(t, tl.start("q") - 0.1, 0.35))
        card = text_sprite("WHAT SONG?\nCOMMENT ↓", "black", 110, fill=(255, 225, 60), stroke=10)
        paste(img, card, W / 2, 720, "mm", scale=lerp(0.5, 1, ease_back(k)), alpha=k)
    cap.draw(img, t)
    return grain(img, t, 10)


if __name__ == "__main__":
    main(sys.modules[__name__], HERE)
