"""The Thing in the Group Chat: text-message story format."""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from shortmaker import sfx  # noqa: E402
from shortmaker.build import main  # noqa: E402
from shortmaker.gfx import (W, H, clamp, ease_back, ease_out, font, hash01, lerp, paste,  # noqa: E402
                            prog, radial, sprite, text_sprite, vignette, wrap)
from shortmaker.voice import Line  # noqa: E402

SLUG = "group-chat-3am"
FORMAT = "Text-message story (phone chat UI, narrated)"
TITLE = "An Unknown Number Joined Our Group Chat at 3 AM..."
DESCRIPTION = """At 3:07 AM an unknown number joined our group chat. It said it was in the house. Then it said it was coming up the stairs...

A spooky-funny story with a twist you won't see coming. Who in YOUR family texts like this? Tell me in the comments!

New funny-scary stories every week. Original story, voice, art and sound made from scratch."""
HASHTAGS = ["#shorts", "#scarystories", "#funny", "#textstory", "#plottwist"]
CAPTION_STYLE = "chat"

GRANNY = "lessac"
LINES = [
    Line("n1", "Never text back an unknown number at 3 AM.", section="HOOK", who="Narrator", pause=0.25),
    Line("n2", "Last night, one joined our group chat.", section="TENSION", who="Narrator", pause=0.5),
    Line("u1", "hello.", voice=GRANNY, speed=1.35, fx="phone", who="Unknown Number", pause=0.5),
    Line("u2", "I am in the house.", voice=GRANNY, speed=1.35, fx="phone", who="Unknown Number", pause=0.45),
    Line("m1", "Jordan, this is not funny.", voice="lessac", speed=0.9, who="Maya", pause=0.3),
    Line("j1", "It's not me!!", voice="ryan", speed=0.85, who="Jordan", pause=0.5),
    Line("n3", "Then my phone buzzed again.", who="Narrator", pause=0.4),
    Line("u3", "I am coming up the stairs.", voice=GRANNY, speed=1.35, fx="phone", who="Unknown Number", pause=0.3),
    Line("n4", "And I heard it. Footsteps. Slow ones.", who="Narrator", speed=1.1, pause=1.6),
    Line("u4", "I am outside your door.", voice=GRANNY, speed=1.45, fx="phone", who="Unknown Number", pause=0.5),
    Line("n5", "Then my door creaked open...", section="SCARY", who="Narrator", speed=1.15, pause=0.4),
    Line("ring", "", hold=2.2),
    Line("n6", "It was Grandma.", section="TWIST", who="Narrator", pause=0.2),
    Line("n7", "Video calling me. From two feet away.", who="Narrator", pause=0.5),
    Line("g1", "I learned texting!", voice=GRANNY, speed=0.95, who="Grandma", pause=0.3),
    Line("g2", "Also, we are out of milk.", voice=GRANNY, speed=1.0, who="Grandma", pause=0.5),
    Line("n8", "She's been in the chat ever since. She answers everything with a thumbs up.",
         who="Narrator", pause=0.5),
    Line("q", "Who in your family texts like Grandma? Tell me in the comments!", section="QUESTION",
         who="Narrator", pause=0.3),
]
CAPTION_ONLY = {"n1", "n2", "n3", "n4", "n5", "n6", "n7", "n8", "q"}

PEOPLE = {
    "unknown": ("Unknown Number", (255, 96, 96), "?"),
    "maya": ("Maya", (255, 128, 178), "M"),
    "jordan": ("Jordan", (110, 222, 150), "J"),
    "grandma": ("Grandma", (196, 150, 255), "G"),
    "sys": ("", (150, 150, 160), ""),
}
MSGS = [  # (line id, sender, text) ; sender 'sys' = system notice
    ("n2", "sys", "Unknown Number joined the chat"),
    ("u1", "unknown", "hello."),
    ("u2", "unknown", "I am in the house."),
    ("m1", "maya", "jordan this is NOT funny"),
    ("j1", "jordan", "it's not me!!"),
    ("u3", "unknown", "I am coming up the stairs."),
    ("u4", "unknown", "I am outside your door."),
    ("g1", "sys", "Unknown Number is now Grandma"),
    ("g1", "grandma", "I LEARNED TEXTING!!!"),
    ("g2", "grandma", "also we are out of milk"),
    ("n8", "maya", "lol hi grandma"),
    ("n8", "grandma", "\U0001F44D"),   # drawn as a thumbs-up sprite
    ("n8", "jordan", "grandma can u get us pizza"),
    ("n8", "grandma", "\U0001F44D"),
]

BG = (11, 11, 15)
CHAT_TOP, CHAT_BOTTOM = 300, 1185
BUB_FONT = 56


# ------------------------------------------------------------------ timeline helpers
APPEAR = []


def setup(tl):
    APPEAR.clear()
    seen = {}
    for lid, who, text in MSGS:
        k = seen.get(lid, 0)
        seen[lid] = k + 1
        t = tl.start(lid) + (0.0 if lid != "n8" else 0.9 * k + 1.2)
        if lid == "g1" and who == "grandma":
            t += 0.25
        APPEAR.append((t, who, text))


def sound(mix, tl):
    s = sfx
    mix.add(s.buzz(0.6), 0.0, 0.7)
    mix.add(s.msg_in(), 0.05, 0.6)
    mix.add_music("pulse", 0.0, tl.start("n5") + 0.3, gain=0.2)
    for t, who, text in APPEAR:
        if who == "sys":
            mix.add(s.pop(), t, 0.5)
        else:
            mix.add(s.msg_in(), t - 0.04, 0.55)
    mix.add(s.buzz(0.5), tl.start("n3"), 0.7)
    t = tl.word_at("n4", "Footsteps")
    for i in range(5):
        mix.add(s.footstep(1.0), t + 0.15 + i * 0.62, 0.9)
    mix.add(s.heartbeat(6, 92), tl.start("u4") - 0.5, 0.6)
    mix.add(s.creak(1.6), tl.start("n5") + 0.3, 0.9)
    mix.add(s.sting(), tl.end("n5") + 0.05, 1.0)
    rs = tl.start("ring") + 0.5
    for i in range(3):
        mix.add(s.chime((1318.5, 1046.5, 1568.0, 1318.5), 0.13), rs + i * 0.75, 0.55)
    mix.add(s.whoosh(0.4), tl.start("n6") - 0.25, 0.5)
    mix.add(s.boing(), tl.start("n6") + 0.05, 0.6)
    mix.add_music("playful", tl.start("n6"), tl.duration, gain=0.24)
    mix.add(s.chime(), tl.start("q"), 0.4)


def key_moments(tl):
    return [("lock screen + caption", tl.start("n1") + 1.0),
            ("chat filling", tl.end("j1") - 0.1),
            ("stairs / full chat", tl.start("n4") + 1.0),
            ("door glitch", tl.end("n5") + 0.15),
            ("incoming call", tl.start("ring") + 1.2),
            ("grandma reveal", tl.start("n6") + 0.6),
            ("renamed chat", tl.end("g2")),
            ("thumbs up spam", tl.end("n8") - 0.2),
            ("question", tl.start("q") + 1.5)]


# ------------------------------------------------------------------ drawing pieces

def avatar(letter, col, r=34):
    def fn(d, s, im):
        d.ellipse((0, 0, s(2 * r) - 1, s(2 * r) - 1), fill=col)
        f = font("black", s(r))
        d.text((s(r), s(r)), letter, font=f, fill=(20, 20, 26), anchor="mm")
    return sprite(("av", letter, col, r), 2 * r, 2 * r, fn)


def thumbs(size=120):
    def fn(d, s, im):
        y = (255, 200, 60)
        o = (150, 95, 20)
        # fist
        d.rounded_rectangle((s(30), s(52), s(100), s(110)), s(14), fill=y, outline=o, width=s(4))
        for i in range(3):
            d.line((s(62), s(68 + i * 14), s(98), s(68 + i * 14)), fill=o, width=s(4))
        # thumb
        d.rounded_rectangle((s(42), s(10), s(66), s(64)), s(12), fill=y, outline=o, width=s(4))
        # cuff
        d.rectangle((s(10), s(56), s(30), s(108)), fill=(90, 140, 255), outline=(40, 70, 160), width=s(4))
    return sprite("thumb", size, size, fn)


def bubble(who, text):
    key = ("bub", who, text)
    if key in _BUB:
        return _BUB[key]
    name, col, letter = PEOPLE[who]
    if who == "sys":
        img = text_sprite(text, "semi", 34, fill=(160, 160, 172))
        box = Image.new("RGBA", (img.width + 40, img.height + 10), (0, 0, 0, 0))
        d = ImageDraw.Draw(box)
        d.rounded_rectangle((0, 0, box.width - 1, box.height - 1), 26, fill=(30, 30, 38))
        box.paste(img, (20, 5), img)
        _BUB[key] = box
        return box
    if text == "\U0001F44D":
        body = thumbs(130)
        bw, bh = body.width + 20, body.height + 10
        lines = None
    else:
        lines = wrap(text, "semi", BUB_FONT, 640)
        f = font("semi", BUB_FONT)
        bw = int(max(f.getlength(l) for l in lines)) + 64
        bh = len(lines) * 72 + 44
    name_h = 50
    nw = int(font("bold", 36).getlength(name)) + 20
    img = Image.new("RGBA", (max(bw + 100, nw + 100), bh + name_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    img.paste(avatar(letter, col), (0, name_h + bh - 68), avatar(letter, col))
    d.text((100, 2), name, font=font("bold", 36), fill=col)
    if lines:
        fill = (52, 22, 26) if who == "unknown" else (40, 40, 50)
        d.rounded_rectangle((84, name_h, 84 + bw, name_h + bh), 36, fill=fill)
        for i, l in enumerate(lines):
            d.text((84 + 32, name_h + 18 + i * 72), l, font=font("semi", BUB_FONT), fill=(242, 242, 248))
    else:
        img.paste(body, (100, name_h), body)
    _BUB[key] = img
    return img


_BUB = {}


def status_bar(d, clock="3:07", dark=True):
    col = (235, 235, 240)
    d.text((70, 36), clock, font=font("bold", 40), fill=col)
    # signal bars
    for i in range(4):
        d.rounded_rectangle((820 + i * 18, 70 - i * 9, 832 + i * 18, 76), 3, fill=col)
    # battery (low, of course)
    d.rounded_rectangle((910, 44, 990, 78), 10, outline=col, width=4)
    d.rectangle((993, 54, 999, 68), fill=col)
    d.rounded_rectangle((917, 51, 935, 71), 4, fill=(255, 80, 80))


def header(img, t, tl):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 250), fill=(22, 22, 28))
    status_bar(d)
    d.line((70, 175, 50, 155), fill=(120, 170, 255), width=7)
    d.line((70, 135, 50, 155), fill=(120, 170, 255), width=7)
    # group avatar: three little heads
    for i, c in enumerate([(255, 128, 178), (110, 222, 150), (110, 170, 255)]):
        d.ellipse((110 + i * 30, 125, 170 + i * 30, 185), fill=c, outline=(22, 22, 28), width=4)
    d.text((240, 120), "the squad", font=font("black", 46), fill=(245, 245, 250))
    members = "Maya, Jordan, You"
    if t >= tl.start("n2"):
        members += ", Unknown Number" if t < tl.start("g1") else ", Grandma"
    d.text((240, 178), members, font=font("semi", 30), fill=(150, 150, 165))
    d.line((0, 250, W, 250), fill=(40, 40, 48), width=2)


def chat(img, t, tl, scroll_extra=0.0):
    d = ImageDraw.Draw(img)
    visible = [(a, who, text) for a, who, text in APPEAR if a <= t]
    # typing indicator before unknown/grandma messages
    typing = None
    for a, who, text in APPEAR:
        if who in ("unknown",) and a - 0.9 <= t < a:
            typing = who
    y = CHAT_BOTTOM - (90 if typing else 0)
    items = []
    for a, who, text in reversed(visible):
        b = bubble(who, text)
        k = ease_out(prog(t, a, 0.22))
        h = (b.height + 26) * k
        y -= h
        items.append((a, who, b, y, k))
        if y < CHAT_TOP - 300:
            break
    for a, who, b, yy, k in items:
        if who == "sys":
            paste(img, b, W / 2, yy + b.height / 2, "mm", scale=lerp(0.9, 1, k), alpha=k)
        else:
            paste(img, b, 40, yy, "lt", scale=lerp(0.85, 1, ease_back(prog(t, a, 0.25))), alpha=clamp(k * 2))
    if typing:
        bx, by = 124, CHAT_BOTTOM - 80
        d.rounded_rectangle((bx, by, bx + 150, by + 70), 34, fill=(52, 22, 26))
        for i in range(3):
            ph = (t * 3 - i * 0.25) % 1
            yy = by + 35 - 10 * max(0, math.sin(ph * math.pi * 2))
            d.ellipse((bx + 32 + i * 34 - 10, yy - 10, bx + 32 + i * 34 + 10, yy + 10), fill=(220, 160, 160))
    # top fade so bubbles slide under header
    img.paste((11, 11, 15), (0, 250, W, CHAT_TOP - 30))


def input_bar(img, t):
    d = ImageDraw.Draw(img)
    d.rectangle((0, CHAT_BOTTOM + 15, W, 1300), fill=(18, 18, 24))
    d.rounded_rectangle((40, CHAT_BOTTOM + 40, 880, CHAT_BOTTOM + 110), 35, outline=(60, 60, 72), width=3)
    d.text((80, CHAT_BOTTOM + 56), "Message", font=font("semi", 36), fill=(110, 110, 125))
    d.ellipse((910, CHAT_BOTTOM + 38, 1040, CHAT_BOTTOM + 112), fill=(40, 110, 255))
    d.polygon([(950, CHAT_BOTTOM + 55), (1010, CHAT_BOTTOM + 75), (950, CHAT_BOTTOM + 95)], fill=(255, 255, 255))


def lock_screen(t, tl):
    img = Image.new("RGB", (W, H), (8, 10, 22))
    # night-sky wallpaper with a moon
    g = radial(900, 900, (70, 90, 200), 450, 0.5)
    paste(img, g, W / 2, 650)
    moon = sprite("moon", 260, 260, lambda d, s, im: (
        d.ellipse((0, 0, s(260) - 1, s(260) - 1), fill=(240, 236, 210)),
        d.ellipse((s(40), s(-20), s(300), s(240)), fill=(0, 0, 0, 0))))
    paste(img, moon, 820, 1120)
    d = ImageDraw.Draw(img)
    status_bar(d)
    d.text((W / 2, 420), "3:07", font=font("display", 250), fill=(240, 240, 250), anchor="mm")
    d.text((W / 2, 580), "Friday, very late", font=font("semi", 44), fill=(200, 200, 220), anchor="mm")
    # notification drops in
    k = ease_back(prog(t, -0.12, 0.3))
    ny = lerp(560, 760, k)
    card = Image.new("RGBA", (960, 190), (0, 0, 0, 0))
    cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((0, 0, 959, 189), 40, fill=(40, 40, 52, 235))
    cd.rounded_rectangle((30, 30, 100, 100), 18, fill=(70, 200, 110))
    cd.rounded_rectangle((46, 48, 84, 76), 8, fill=(255, 255, 255))
    cd.polygon([(52, 74), (52, 90), (66, 76)], fill=(255, 255, 255))
    cd.text((125, 30), "the squad", font=font("bold", 36), fill=(245, 245, 250))
    cd.text((880, 34), "now", font=font("semi", 30), fill=(160, 160, 175))
    cd.text((125, 88), "Unknown Number: hello.", font=font("semi", 48), fill=(255, 140, 140))
    paste(img, card, W / 2, ny, "mt")
    # pulse ring so the eye goes to the card
    if 0.2 < t < tl.end("n1"):
        a = 0.5 * (1 - (t * 1.5 % 1))
        dd = ImageDraw.Draw(img)
        r = 30 + 60 * (t * 1.5 % 1)
        dd.ellipse((W / 2 - 480 - r, ny - r, W / 2 + 480 + r, ny + 190 + r), outline=(255, 90, 90),
                   width=max(1, int(6 * a * 2)))
    return img


def glitch(img, t, amount):
    if amount <= 0:
        return img
    a = np.asarray(img).copy()
    rows = a.shape[0]
    n = int(6 + 14 * amount)
    for i in range(n):
        y0 = int(hash01(i, int(t * 30)) * rows)
        h = int(20 + 120 * hash01(i + 9, int(t * 30)))
        dx = int((hash01(i + 3, int(t * 30)) - 0.5) * 220 * amount)
        a[y0:y0 + h] = np.roll(a[y0:y0 + h], dx, axis=1)
    a[..., 0] = np.roll(a[..., 0], int(12 * amount), axis=1)
    return Image.fromarray(a)


def grandma_face(size=1000):
    def fn(d, s, im):
        skin, shade = (246, 205, 175), (225, 170, 140)
        hair = (225, 225, 232)
        # hair puffs behind
        for cx, cy, r in [(160, 300, 150), (840, 300, 150), (300, 170, 160), (700, 170, 160),
                          (500, 130, 170), (120, 470, 120), (880, 470, 120)]:
            d.ellipse((s(cx - r), s(cy - r), s(cx + r), s(cy + r)), fill=hair)
        # face (seen from slightly below: wide jaw)
        d.ellipse((s(150), s(180), s(850), s(1000)), fill=skin)
        d.ellipse((s(220), s(620), s(780), s(1010)), fill=skin)
        # cheeks
        d.ellipse((s(210), s(600), s(370), s(720)), fill=(250, 160, 160))
        d.ellipse((s(630), s(600), s(790), s(720)), fill=(250, 160, 160))
        # glasses
        for cx in (360, 640):
            d.ellipse((s(cx - 125), s(380), s(cx + 125), s(600)), fill=(255, 255, 255), outline=(120, 60, 160), width=s(16))
            d.ellipse((s(cx - 45), s(445), s(cx + 45), s(545)), fill=(50, 40, 60))
            d.ellipse((s(cx - 25), s(460), s(cx), s(485)), fill=(255, 255, 255))
        d.line((s(485), s(480), s(515), s(480)), fill=(120, 60, 160), width=s(14))
        # nose from below: two nostrils
        d.ellipse((s(430), s(580), s(570), s(700)), fill=shade)
        d.ellipse((s(458), s(650), s(490), s(678)), fill=(150, 90, 80))
        d.ellipse((s(510), s(650), s(542), s(678)), fill=(150, 90, 80))
        # giant proud grin
        d.chord((s(320), s(660), s(680), s(900)), 0, 180, fill=(120, 30, 40))
        d.rectangle((s(360), s(780), s(640), s(815)), fill=(255, 255, 255))
        d.chord((s(400), s(830), s(600), s(905)), 180, 360, fill=(230, 100, 110))
        # pearl necklace hint at the bottom
        for i in range(9):
            x = 250 + i * 62
            d.ellipse((s(x), s(960), s(x + 50), s(1000)), fill=(250, 250, 255))
    return sprite("granny", size, size, fn, ss=2)


def call_screen(t, tl):
    img = Image.new("RGB", (W, H), (18, 14, 30))
    g = radial(1100, 1100, (120, 80, 200), 550, 0.45)
    paste(img, g, W / 2, 700)
    d = ImageDraw.Draw(img)
    status_bar(d)
    rt = tl.start("ring")
    # pulsing caller circle
    for i in range(3):
        ph = (t - rt) * 0.8 - i * 0.33
        ph %= 1
        r = 160 + 220 * ph
        d.ellipse((W / 2 - r, 620 - r, W / 2 + r, 620 + r), outline=(200, 160, 255), width=max(1, int(10 * (1 - ph))))
    d.ellipse((W / 2 - 150, 470, W / 2 + 150, 770), fill=(60, 50, 80))
    d.text((W / 2, 620), "?", font=font("black", 200), fill=(255, 110, 110), anchor="mm")
    d.text((W / 2, 900), "Unknown Number", font=font("black", 72), fill=(250, 250, 255), anchor="mm")
    d.text((W / 2, 985), "incoming video call...", font=font("semi", 44), fill=(190, 180, 210), anchor="mm")
    # buttons
    d.ellipse((180, 1500, 360, 1680), fill=(230, 60, 60))
    d.ellipse((720, 1500, 900, 1680), fill=(60, 200, 100))
    d.text((270, 1590), "X", font=font("black", 80), fill=(255, 255, 255), anchor="mm")
    d.text((810, 1590), "OK", font=font("black", 64), fill=(255, 255, 255), anchor="mm")
    return img


def video_call(t, tl):
    s0 = tl.start("n6")
    img = Image.new("RGB", (W, H), (70, 60, 50))
    # warm hallway behind grandma
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, H), fill=(92, 74, 60))
    d.rectangle((640, 0, 1080, 1100), fill=(120, 96, 76))
    d.rectangle((690, 80, 1030, 1100), fill=(70, 50, 40))
    d.ellipse((960, 560, 995, 595), fill=(230, 200, 100))
    k = ease_back(prog(t, s0 - 0.05, 0.45), 1.3)
    bob = math.sin(t * 2.4) * 12
    sc = lerp(1.6, 1.05, k)
    paste(img, grandma_face(1000), W / 2 + math.sin(t * 1.7) * 15, 900 + bob, "mm", scale=sc, rot=math.sin(t * 1.3) * 3)
    # self view: you, in the dark, terrified
    sv = Image.new("RGBA", (280, 400), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sv)
    sd.rounded_rectangle((0, 0, 279, 399), 30, fill=(16, 16, 26), outline=(255, 255, 255), width=5)
    sd.ellipse((70, 110, 210, 260), fill=(60, 60, 80))
    sd.rectangle((50, 260, 230, 399), fill=(40, 40, 70))
    sd.ellipse((100, 160, 130, 195), fill=(255, 255, 255))
    sd.ellipse((150, 160, 180, 195), fill=(255, 255, 255))
    sd.ellipse((128, 215, 152, 245), fill=(20, 20, 30))
    paste(img, sv, 1040, 300, "rt")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 60, 470, 150), 45, fill=(0, 0, 0))
    d.ellipse((70, 88, 104, 122), fill=(255, 60, 60))
    d.text((125, 78), "Grandma  0:0" + str(int(clamp(t - s0, 0, 9))), font=font("bold", 44), fill=(255, 255, 255))
    return img


def draw(t, tl, cap):
    if t < tl.start("n2"):
        img = lock_screen(t, tl)
    elif t < tl.start("ring"):
        img = Image.new("RGB", (W, H), BG)
        chat(img, t, tl)
        header(img, t, tl)
        input_bar(img, t)
        # the scare: screen darkens and glitches as the door opens
        if t >= tl.start("n5"):
            k = prog(t, tl.start("n5"), tl.end("n5") - tl.start("n5"))
            img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.75 * k)
            paste(img, vignette(W, H, 1.0, (60, 0, 0)), 0, 0, "lt", alpha=k)
            if t > tl.end("n5") - 0.1:
                img = glitch(img, t, 1.0)
        elif t >= tl.start("u4"):
            paste(img, vignette(W, H, 0.9, (90, 0, 0)), 0, 0, "lt", alpha=0.5 + 0.2 * math.sin(t * 9))
    elif t < tl.start("n6") - 0.05:
        img = call_screen(t, tl)
        if t < tl.start("ring") + 0.25:
            img = glitch(img, t, 1.0)
    elif t < tl.end("n7") + 0.2:
        img = video_call(t, tl)
    else:
        img = Image.new("RGB", (W, H), BG)
        chat(img, t, tl)
        header(img, t, tl)
        input_bar(img, t)
        if t >= tl.start("q") - 0.1:
            k = ease_out(prog(t, tl.start("q") - 0.1, 0.4))
            img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), 0.55 * k)
            card = text_sprite("COMMENT\nBELOW", "black", 120, fill=(255, 225, 60), stroke=10,
                               stroke_fill=(0, 0, 0))
            paste(img, card, W / 2, 700, "mm", scale=lerp(0.5, 1, ease_back(k)) * (1 + 0.03 * math.sin(t * 6)),
                  alpha=k)
            arrow = sprite("arrow", 160, 200, lambda d, s, im: d.polygon(
                [(s(50), 0), (s(110), 0), (s(110), s(110)), (s(160), s(110)), (s(80), s(200)), (0, s(110)), (s(50), s(110))],
                fill=(255, 225, 60)))
            paste(img, arrow, W / 2, 940 + 18 * math.sin(t * 7), "mm", alpha=k)
    cap.draw(img, t)
    return img


if __name__ == "__main__":
    main(sys.modules[__name__], HERE)
