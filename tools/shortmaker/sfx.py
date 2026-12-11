"""Original sound effects and music, synthesized from scratch with numpy. No samples."""
import numpy as np
from scipy.signal import butter, lfilter

SR = 44100
RNG = np.random.default_rng(7)


def T(d):
    return np.arange(int(d * SR)) / SR


def env(n, a=0.005, r=0.1, curve=4.0):
    """Attack + exponential-ish decay envelope of length n samples."""
    t = np.arange(n) / SR
    att = np.clip(t / max(a, 1e-4), 0, 1)
    dec = np.exp(-curve * np.clip(t - a, 0, None) / max(r, 1e-4))
    return att * dec


def fade(x, fi=0.01, fo=0.05):
    x = x.copy()
    a, b = int(fi * SR), int(fo * SR)
    if a:
        x[:a] *= np.linspace(0, 1, a)
    if b:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def lp(x, f, order=2):
    b, a = butter(order, min(f, SR / 2 - 100) / (SR / 2), "low")
    return lfilter(b, a, x)


def hp(x, f, order=2):
    b, a = butter(order, f / (SR / 2), "high")
    return lfilter(b, a, x)


def bp(x, lo, hi, order=2):
    b, a = butter(order, [lo / (SR / 2), min(hi, SR / 2 - 100) / (SR / 2)], "band")
    return lfilter(b, a, x)


def noise(d):
    return RNG.standard_normal(int(d * SR))


def osc(freq, d, shape="sine"):
    """freq may be a scalar or an array (sweep)."""
    n = int(d * SR)
    f = np.broadcast_to(np.asarray(freq, float), (n,)) if np.ndim(freq) else np.full(n, float(freq))
    ph = 2 * np.pi * np.cumsum(f) / SR
    if shape == "sine":
        return np.sin(ph)
    if shape == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    if shape == "saw":
        return 2 * ((ph / (2 * np.pi)) % 1) - 1
    if shape == "square":
        return np.sign(np.sin(ph))
    raise ValueError(shape)


def norm(x, peak=0.9):
    return (x / (np.abs(x).max() + 1e-9) * peak).astype(np.float32)


# ------------------------------------------------------------------ effects library

def pop():           # chat bubble appears
    t = T(0.09)
    return norm(osc(np.linspace(900, 1500, len(t)), 0.09) * env(len(t), 0.002, 0.04), 0.5)


def msg_in():        # incoming message: two-note blip
    a = osc(1320, 0.07) * env(int(0.07 * SR), 0.002, 0.04)
    b = osc(1760, 0.12) * env(int(0.12 * SR), 0.002, 0.06)
    return norm(np.concatenate([a, np.zeros(int(0.03 * SR)), b]), 0.5)


def buzz(d=0.5):     # phone vibrating on a table
    t = T(d)
    s = osc(165, d, "square") * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * t)))
    return norm(lp(s, 900) * fade(np.ones(len(t)), 0.01, 0.05), 0.55)


def footstep(heavy=1.0):
    d = 0.35
    t = T(d)
    thump = osc(np.linspace(95, 45, len(t)), d) * env(len(t), 0.003, 0.09)
    knock = lp(noise(d), 1400) * env(len(t), 0.001, 0.02)
    return norm(thump + 0.5 * knock, 0.8 * heavy)


def drag(d=0.8):     # something heavy dragged across boards
    t = T(d)
    s = bp(noise(d), 180, 900) * (0.6 + 0.4 * np.sin(2 * np.pi * 13 * t) ** 2)
    return norm(s * fade(np.ones(len(t)), 0.08, 0.2), 0.45)


def creak(d=1.4, f0=280):
    """Door creak: stick-slip pulse train with wandering rate through resonances."""
    n = int(d * SR)
    t = np.arange(n) / SR
    rate = f0 * (1 + 0.35 * np.sin(2 * np.pi * 0.9 * t) + 0.15 * np.sin(2 * np.pi * 3.1 * t))
    rate *= np.linspace(0.8, 1.2, n)
    ph = np.cumsum(rate) / SR
    pulses = (np.diff(np.floor(ph), prepend=0) > 0).astype(float)
    pulses *= 0.6 + 0.4 * RNG.random(n)
    s = bp(pulses, 400, 1800) + 0.6 * bp(pulses, 2200, 3400)
    return norm(s * fade(np.ones(n), 0.1, 0.3), 0.55)


def sting(d=2.2):    # scary hit: dissonant cluster + low boom + noise burst
    n = int(d * SR)
    s = np.zeros(n)
    for f in (233.1, 246.9, 349.2, 370.0, 493.9, 523.3):
        s += osc(f * (1 + 0.003 * RNG.standard_normal()), d, "saw")
    s = lp(s, 2500) * env(n, 0.01, 0.9, 2.5)
    boom = osc(np.linspace(70, 32, n), d) * env(n, 0.005, 0.6, 3)
    burst = hp(noise(d), 1500) * env(n, 0.001, 0.15)
    return norm(0.35 * s + boom + 0.25 * burst, 0.95)


def whoosh(d=0.6, up=True):
    n = int(d * SR)
    x = noise(d)
    k = np.linspace(0, 1, n) if up else np.linspace(1, 0, n)
    out = (1 - k) * lp(x, 500) + k * bp(x, 1200, 5000)
    w = np.sin(np.linspace(0, np.pi, n)) ** 2
    return norm(out * w, 0.5)


def heartbeat(n=4, bpm=80, d_extra=0.0):
    beat = 60 / bpm
    total = n * beat + 0.4 + d_extra
    out = np.zeros(int(total * SR))
    for i in range(n):
        for off, amp in ((0.0, 1.0), (0.18, 0.7)):
            d = 0.25
            m = int(d * SR)
            s = osc(np.linspace(60, 38, m), d) * env(m, 0.004, 0.08) * amp
            k = int((i * beat + off) * SR)
            out[k:k + m] += s[: len(out) - k]
    return norm(out, 0.85)


def breath(d=1.6, inhale=True):
    n = int(d * SR)
    x = bp(noise(d), 500, 2600) + 0.5 * bp(noise(d), 1100, 1500)
    t = np.linspace(0, 1, n)
    shape = np.sin(np.pi * t) ** (1.5 if inhale else 0.8) * (t if inhale else (1 - t) * 0.6 + 0.4)
    return norm(x * shape, 0.5)


def beep(f=2000, d=0.12):
    n = int(d * SR)
    return norm(osc(f, d, "square") * fade(np.ones(n), 0.003, 0.01), 0.3)


def whirr(d=3.0, f=110):     # motor hum
    n = int(d * SR)
    t = np.arange(n) / SR
    s = osc(f, d, "saw") + 0.5 * osc(f * 2.01, d, "saw")
    s = lp(s, 900) * (0.8 + 0.2 * np.sin(2 * np.pi * 6 * t))
    return norm(s * fade(np.ones(n), 0.3, 0.3), 0.35)


def boing():
    d = 0.7
    n = int(d * SR)
    t = np.arange(n) / SR
    f = 180 + 260 * np.exp(-t * 6) + 25 * np.sin(2 * np.pi * 14 * t) * np.exp(-t * 3)
    return norm(osc(f, d) * env(n, 0.003, 0.45, 3), 0.6)


def slide_whistle(up=True, d=0.7):
    n = int(d * SR)
    t = np.linspace(0, 1, n)
    f = (500 + 1100 * t) if up else (1600 - 1100 * t)
    f = f * (1 + 0.01 * np.sin(2 * np.pi * 6 * np.arange(n) / SR))
    s = osc(f, d) + 0.05 * bp(noise(d), 1000, 4000)
    return norm(s * fade(np.ones(n), 0.05, 0.1), 0.45)


def flicker(d=0.8):  # electrical buzz/crackle
    n = int(d * SR)
    t = np.arange(n) / SR
    hum = osc(120, d, "saw") * 0.3
    gate = (RNG.random(n // 600 + 1) > 0.45).repeat(600)[:n]
    crackle = hp(noise(d), 3000) * (RNG.random(n) > 0.995) * 3
    return norm(lp(hum, 2000) * gate + crackle, 0.4)


def click():
    n = int(0.03 * SR)
    return norm(hp(noise(0.03), 2000) * env(n, 0.0005, 0.008), 0.5)


def static(d=0.4):
    n = int(d * SR)
    return norm(bp(noise(d), 800, 8000) * fade(np.ones(n), 0.005, 0.05), 0.35)


def scribble(d=0.6):  # pencil on paper
    n = int(d * SR)
    t = np.arange(n) / SR
    s = bp(noise(d), 2500, 7000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 7 * t)))
    return norm(s * fade(np.ones(n), 0.02, 0.05), 0.25)


def bell(d=1.6, f=880):  # school-ish electric bell
    n = int(d * SR)
    t = np.arange(n) / SR
    s = sum(osc(f * k, d) / k for k in (1, 2.76, 5.4))
    s *= 0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 22 * t))
    return norm(s * fade(np.ones(n), 0.01, 0.3), 0.35)


def chime(notes=(1046.5, 1318.5, 1568.0), gap=0.09):
    out = np.zeros(int((gap * len(notes) + 1.0) * SR))
    for i, f in enumerate(notes):
        d = 0.9
        m = int(d * SR)
        s = (osc(f, d) + 0.3 * osc(f * 2, d)) * env(m, 0.002, 0.35)
        k = int(i * gap * SR)
        out[k:k + m] += s
    return norm(out, 0.5)


def ka_ching():
    out = np.zeros(int(1.2 * SR))
    rattle = bp(noise(0.15), 2000, 6000) * env(int(0.15 * SR), 0.001, 0.05)
    out[: len(rattle)] += rattle
    c = chime((2093, 2637), 0.07)
    k = int(0.12 * SR)
    out[k:k + len(c)] += c[: len(out) - k]
    return norm(out, 0.55)


def meow(d=0.75, f0=520):
    """Cartoon meow: sawtooth with rising-falling pitch, through moving formants."""
    n = int(d * SR)
    t = np.linspace(0, 1, n)
    f = f0 * (0.85 + 0.5 * np.sin(np.pi * t ** 0.8)) * (1 + 0.02 * np.sin(2 * np.pi * 7 * t * d))
    src = osc(f, d, "saw")
    out = np.zeros(n)
    seg = 1024
    for i in range(0, n, seg):
        k = i / n
        f1 = 700 + 700 * np.sin(np.pi * k)  # "mi-AO-w"
        f2 = 1700 - 600 * k
        chunk = src[i:i + seg]
        out[i:i + seg] = bp(chunk, f1 * 0.7, f1 * 1.3, 1) + 0.6 * bp(chunk, f2 * 0.8, f2 * 1.2, 1)
    return norm(out * np.sin(np.pi * t) ** 0.6, 0.5)


def typing(d=1.0):
    out = np.zeros(int(d * SR))
    t = 0.0
    while t < d - 0.05:
        k = int(t * SR)
        c = click() * (0.4 + 0.4 * RNG.random())
        out[k:k + len(c)] += c[: len(out) - k]
        t += 0.06 + 0.09 * RNG.random()
    return norm(out, 0.3)


def drone(d, base=55.0, bright=500):
    n = int(d * SR)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for f, a in ((base, 1), (base * 1.005, 0.8), (base * 1.5, 0.35), (base * 2.003, 0.3)):
        s += a * osc(f, d, "saw")
    s = lp(s, bright) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.13 * t))
    s += 0.15 * lp(noise(d), 300)
    return norm(fade(s, 1.0, 1.5), 0.5)


# ------------------------------------------------------------------ music

NOTE = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}


def hz(name):
    """'A4' -> 440 Hz; 'C#5' etc."""
    pitch, octave = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((NOTE[pitch] + 12 * (octave + 1) - 69) / 12)


def music_box_note(f, d=1.2):
    n = int(d * SR)
    s = osc(f, d) + 0.25 * osc(f * 3.01, d) + 0.1 * osc(f * 5.4, d)
    return s * env(n, 0.002, 0.5, 3)


def pluck(f, d=0.35):  # pizzicato-ish
    n = int(d * SR)
    s = osc(f, d, "tri") + 0.3 * osc(f * 2, d)
    return lp(s, 3000) * env(n, 0.003, 0.12, 3)


def bass_note(f, d=0.4):
    n = int(d * SR)
    return lp(osc(f, d, "tri") + 0.4 * osc(f, d, "square"), 600) * env(n, 0.005, 0.2, 2)


def sequence(events, dur):
    out = np.zeros(int(dur * SR) + SR * 2)
    for t, s in events:
        k = int(t * SR)
        if k >= len(out):
            continue
        out[k:k + len(s)] += s[: len(out) - k]
    return out[: int(dur * SR)]


def music_spooky_box(dur, bpm=84, seed_shift=0):
    """Minor-key music box arpeggios over a soft pad: creepy-cute."""
    beat = 60 / bpm
    prog = [("A3", "C4", "E4"), ("F3", "A3", "C4"), ("D3", "F3", "A3"), ("E3", "G#3", "B3")]
    ev, t, i = [], 0.0, seed_shift
    pattern = [0, 1, 2, 1, 2, 1, 0, 2]
    while t < dur:
        chord = prog[(i // 8) % 4]
        k = pattern[i % 8]
        f = hz(chord[k][:-1] + str(int(chord[k][-1]) + 2))
        ev.append((t, music_box_note(f) * 0.5))
        if i % 8 == 0:
            ev.append((t, bass_note(hz(chord[0]) / 2, beat * 4) * 0.6))
        t += beat / 2
        i += 1
    return fade(norm(sequence(ev, dur), 0.6), 0.5, 1.0)


def music_playful(dur, bpm=128):
    """Bouncy major-key pizzicato for the funny twist."""
    beat = 60 / bpm
    bass = ["C3", "G2", "A2", "E2", "F2", "C3", "F2", "G2"]
    mel = ["E5", "G5", "C6", "G5", "A5", "G5", "E5", "D5",
           "C5", "E5", "G5", "E5", "F5", "E5", "D5", "G4"]
    ev, t, i = [], 0.0, 0
    while t < dur:
        if i % 2 == 0:
            ev.append((t, bass_note(hz(bass[(i // 2) % len(bass)]), beat * 0.9) * 0.7))
        if i % 4 != 3:
            ev.append((t, pluck(hz(mel[i % len(mel)])) * 0.45))
        if i % 2 == 1:
            ev.append((t, hp(noise(0.05), 6000) * env(int(0.05 * SR), 0.001, 0.015) * 0.25))
        t += beat / 2
        i += 1
    return fade(norm(sequence(ev, dur), 0.6), 0.02, 0.8)


def music_pulse(dur, bpm=96, root="D2"):
    """Tense low ostinato with ticking."""
    beat = 60 / bpm
    ev, t, i = [], 0.0, 0
    f = hz(root)
    while t < dur:
        ev.append((t, bass_note(f * (1.06 if (i // 8) % 2 else 1), beat * 0.45) * 0.8))
        ev.append((t + beat / 2, hp(noise(0.03), 4000) * env(int(0.03 * SR), 0.001, 0.01) * 0.3))
        t += beat
        i += 1
    return fade(norm(sequence(ev, dur) + 0.25 * drone(dur, f, 300)[: int(dur * SR)], 0.6), 0.3, 0.8)


def music_lofi(dur, bpm=88):
    """Soft, slightly wobbly electric-piano loop (for chill/POV openings)."""
    beat = 60 / bpm
    chords = [("A3", "C4", "E4", "G4"), ("F3", "A3", "C4", "E4"), ("C3", "E3", "G3", "B3"), ("G3", "B3", "D4", "F#4")]
    ev, t, i = [], 0.0, 0
    while t < dur:
        ch = chords[i % 4]
        for j, nme in enumerate(ch):
            d = beat * 4
            n = int(d * SR)
            s = (osc(hz(nme), d) + 0.2 * osc(hz(nme) * 2, d)) * env(n, 0.01, 1.4, 2) * 0.25
            ev.append((t + j * 0.02, s))
        ev.append((t, bass_note(hz(ch[0]) / 2, beat * 2) * 0.6))
        for b in range(4):
            ev.append((t + b * beat, osc(np.linspace(110, 50, 4000), 4000 / SR) * env(4000, 0.002, 0.05) * (0.5 if b % 2 == 0 else 0)))
            ev.append((t + b * beat + beat / 2, hp(noise(0.04), 7000) * env(int(0.04 * SR), 0.001, 0.01) * 0.2))
        t += beat * 4
        i += 1
    return fade(norm(lp(sequence(ev, dur), 4500), 0.55), 0.3, 1.0)


MUSIC = {"spooky_box": music_spooky_box, "playful": music_playful,
         "pulse": music_pulse, "lofi": music_lofi,
         "drone": lambda d: drone(d), "drone_high": lambda d: drone(d, 82.4, 900)}


# ------------------------------------------------------------------ mixer

class Mixer:
    def __init__(self, dur):
        self.n = int(dur * SR)
        self.fx = np.zeros(self.n + SR * 4)
        self.music = np.zeros(self.n + SR * 4)

    def add(self, sound, t, gain=1.0):
        k = int(max(0, t) * SR)
        if k >= self.n:
            return
        self.fx[k:k + len(sound)] += gain * sound[: len(self.fx) - k]

    def add_music(self, style, t0, t1, gain=0.25, fi=0.3, fo=0.8):
        d = max(0.1, t1 - t0)
        m = MUSIC[style](d + 0.01)[: int(d * SR)]
        m = fade(m, fi, fo)
        k = int(t0 * SR)
        self.music[k:k + len(m)] += gain * m[: len(self.music) - k]

    def render(self, voice):
        v = np.zeros(self.n)
        v[: min(self.n, len(voice))] = voice[: self.n]
        # duck music under the narration
        e = np.abs(v)
        e = lp(e, 4)
        e = np.clip(e / (e.max() + 1e-9) * 3, 0, 1)
        duck = 1 - 0.55 * e
        mix = v * 1.0 + self.fx[: self.n] * 0.8 + self.music[: self.n] * duck
        return (mix / (np.abs(mix).max() + 1e-9) * 0.95).astype(np.float32)
