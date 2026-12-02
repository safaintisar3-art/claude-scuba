"""Narration: Piper TTS or the user's own recordings, plus word-level timing for captions.

Voice sources, in priority order, for each spoken line N (1-based, see script.txt):
  1. shorts/<story>/voiceover/NN.<wav|mp3|m4a|...>   one file per line
  2. shorts/<story>/voiceover.<wav|mp3|m4a|...>       one take of the whole script,
     with a clear pause (about a second) between lines; it is split at the longest pauses
  3. Piper TTS (offline)
"""
import hashlib
import os
import re
import subprocess
import wave
from dataclasses import dataclass, field

import numpy as np

SR = 44100
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VOICE_DIR = os.path.join(ROOT, "tools", "piper-voices")
VOICES = {
    "ryan": os.path.join(VOICE_DIR, "en-us-ryan-high", "en-us-ryan-high.onnx"),
    "lessac": os.path.join(VOICE_DIR, "en-us-lessac-medium", "en-us-lessac-medium.onnx"),
}
AUDIO_EXT = (".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".webm", ".opus")


@dataclass
class Line:
    """One spoken line (or a silent beat if text is empty)."""
    id: str
    text: str
    voice: str = "ryan"
    speed: float = 1.0          # >1 = slower (Piper length_scale)
    pause: float = 0.35         # silence after the line, seconds
    fx: str = ""                # voice effect: "", "deep", "robot", "whisper"
    caption: bool = True        # show as big caption
    hold: float = 0.0           # for silent beats: duration
    section: str = ""           # HOOK / TENSION / SCARY / TWIST / QUESTION (for script.txt)
    who: str = ""               # speaker label for script.txt


@dataclass
class Timed:
    line: Line
    start: float
    end: float
    words: list = field(default_factory=list)   # [(word, start, end)]


class Timeline:
    def __init__(self, items, duration):
        self.items = items
        self.duration = duration
        self.by_id = {it.line.id: it for it in items}

    def start(self, lid):
        return self.by_id[lid].start

    def end(self, lid):
        return self.by_id[lid].end

    def word(self, lid, i):
        return self.by_id[lid].words[i]

    def word_at(self, lid, needle):
        """Start time of the first word in line `lid` containing `needle` (case-insensitive)."""
        for w, s, e in self.by_id[lid].words:
            if needle.lower() in w.lower():
                return s
        return self.by_id[lid].start

    def since(self, lid, t):
        return t - self.by_id[lid].start

    def active(self, t):
        for it in self.items:
            if it.start <= t < it.end:
                return it
        return None


# ---------------------------------------------------------------- audio io

def load_audio(path):
    """Decode any audio file to mono float32 at SR via ffmpeg."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
        check=True, capture_output=True).stdout
    return np.frombuffer(out, dtype=np.float32).copy()


def save_wav(path, x, sr=SR):
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = x[:, None]
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


_loaded = {}


def piper_tts(text, voice, speed):
    from piper import PiperVoice, SynthesisConfig
    if voice not in _loaded:
        _loaded[voice] = PiperVoice.load(VOICES[voice])
    v = _loaded[voice]
    cfg = SynthesisConfig(length_scale=speed, noise_scale=0.6, noise_w_scale=0.7)
    parts = []
    sr = 22050
    for ch in v.synthesize(text, syn_config=cfg):
        sr = ch.sample_rate
        a = ch.audio_float_array.astype(np.float32)
        parts.append(trim(a, sr))
        parts.append(np.zeros(int(0.22 * sr), np.float32))
    a = np.concatenate(parts[:-1]) if parts else np.zeros(1, np.float32)
    # resample to SR with ffmpeg for quality
    tmp = subprocess.run(
        ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
         "-ar", str(SR), "-af", "aresample=resampler=soxr", "-f", "f32le", "-"],
        input=a.tobytes(), capture_output=True)
    if tmp.returncode != 0:  # soxr may be unavailable
        tmp = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "-",
             "-ar", str(SR), "-f", "f32le", "-"], input=a.tobytes(), capture_output=True, check=True)
    return np.frombuffer(tmp.stdout, np.float32).copy()


# ---------------------------------------------------------------- analysis

def rms_frames(x, sr=SR, win=0.02):
    n = int(sr * win)
    m = len(x) // n
    if m == 0:
        return np.zeros(1), n
    return np.sqrt((x[: m * n].reshape(m, n) ** 2).mean(1) + 1e-12), n


def speech_mask(x, sr=SR):
    r, n = rms_frames(x, sr)
    peak = np.percentile(r, 98) if len(r) else 0
    floor = np.percentile(r, 10) if len(r) else 0
    thr = max(peak * 0.06, floor * 2.5, 1e-4)
    return r > thr, n


def trim(x, sr=SR, pad=0.03):
    if len(x) == 0:
        return x
    m, n = speech_mask(x, sr)
    idx = np.where(m)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] * n - int(pad * sr))
    b = min(len(x), (idx[-1] + 1) * n + int(pad * sr))
    return x[a:b]


def gaps(x, sr=SR, min_gap=0.09):
    """Silent gaps inside x: list of (start_s, end_s)."""
    m, n = speech_mask(x, sr)
    out, i = [], 0
    while i < len(m):
        if not m[i]:
            j = i
            while j < len(m) and not m[j]:
                j += 1
            if i > 0 and j < len(m) and (j - i) * n / sr >= min_gap:
                out.append((i * n / sr, j * n / sr))
            i = j
        else:
            i += 1
    return out


def syllables(word):
    w = re.sub(r"[^a-z0-9]", "", word.lower())
    if not w:
        return 0.5
    if any(c.isdigit() for c in w):
        return 1.6 * sum(c.isdigit() for c in w) + 0.5
    groups = re.findall(r"[aeiouy]+", w)
    s = max(1, len(groups) - (1 if w.endswith("e") and len(groups) > 1 else 0))
    return s + 0.25


def word_timings(text, audio, start):
    """Estimate (word, start, end) for each word: split at real pauses, then by syllables."""
    words = text.split()
    dur = len(audio) / SR
    if not words:
        return []
    # phrases end at words carrying punctuation
    phrases, cur = [], []
    for w in words:
        cur.append(w)
        if re.search(r"[,.!?;:…—-]$", w) or w.endswith("..."):
            phrases.append(cur)
            cur = []
    if cur:
        phrases.append(cur)
    g = sorted(gaps(audio), key=lambda ab: ab[1] - ab[0], reverse=True)[: len(phrases) - 1]
    g = sorted(g)
    if len(g) == len(phrases) - 1:
        bounds = [(0.0, g[0][0] if g else dur)]
        for k in range(len(g)):
            bounds.append((g[k][1], g[k + 1][0] if k + 1 < len(g) else dur))
    else:  # fall back: allot time by syllables across everything
        tot = sum(sum(syllables(w) for w in p) for p in phrases)
        bounds, t = [], 0.0
        for p in phrases:
            d = dur * sum(syllables(w) for w in p) / tot
            bounds.append((t, t + d))
            t += d
    out = []
    for p, (a, b) in zip(phrases, bounds):
        tot = sum(syllables(w) for w in p)
        t = a
        for w in p:
            d = (b - a) * syllables(w) / tot
            out.append((w, start + t, start + t + d))
            t += d
    return out


# ---------------------------------------------------------------- effects

def resample_pitch(x, factor):
    """Pitch/speed change by resampling (factor<1 = deeper & slower)."""
    n = int(len(x) / factor)
    return np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype(np.float32)


def apply_fx(x, fx):
    if not fx:
        return x
    if fx == "deep":
        y = resample_pitch(x, 0.84)
        d = int(0.11 * SR)
        e = np.zeros(len(y) + 3 * d, np.float32)
        e[: len(y)] += y
        e[d: d + len(y)] += 0.35 * y
        e[2 * d: 2 * d + len(y)] += 0.15 * y
        return e
    if fx == "robot":
        t = np.arange(len(x)) / SR
        y = x * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 70 * t)))
        return (0.6 * x + 0.6 * y).astype(np.float32)
    if fx == "whisper":
        from scipy.signal import butter, lfilter
        b, a = butter(2, 900 / (SR / 2), "high")
        return (lfilter(b, a, x) * 1.4).astype(np.float32)
    if fx == "phone":
        from scipy.signal import butter, lfilter
        b, a = butter(2, [350 / (SR / 2), 3400 / (SR / 2)], "band")
        return (lfilter(b, a, x) * 1.5).astype(np.float32)
    raise ValueError(fx)


# ---------------------------------------------------------------- build narration

def find_audio(base):
    for ext in AUDIO_EXT:
        if os.path.exists(base + ext):
            return base + ext
    return None


def split_take(x, n):
    """Split one full take into n lines at its n-1 longest pauses."""
    g = sorted(gaps(x, min_gap=0.3), key=lambda ab: ab[1] - ab[0], reverse=True)[: n - 1]
    if len(g) < n - 1:
        raise SystemExit(f"voiceover take has {len(g) + 1} clear sections but the script has {n} "
                         "lines. Pause about one second between lines, or record one file per line.")
    cuts = [0] + [int((a + b) / 2 * SR) for a, b in sorted(g)] + [len(x)]
    return [trim(x[cuts[i]: cuts[i + 1]]) for i in range(n)]


def build_narration(lines, story_dir, lead_in=0.12, tail=0.6, use_own=True):
    """Return (Timeline, voice_track, sources) for the given lines."""
    cache = os.path.join(story_dir, "build", "tts")
    os.makedirs(cache, exist_ok=True)
    spoken = [ln for ln in lines if ln.text]
    own = {}
    take = find_audio(os.path.join(story_dir, "voiceover")) if use_own else None
    if take:
        for ln, seg in zip(spoken, split_take(load_audio(take), len(spoken))):
            own[ln.id] = seg
    if use_own:
        for i, ln in enumerate(spoken, 1):
            p = find_audio(os.path.join(story_dir, "voiceover", f"{i:02d}"))
            if p:
                own[ln.id] = trim(load_audio(p))
    clips, items, t, sources = [], [], lead_in, {}
    for ln in lines:
        if not ln.text:
            items.append(Timed(ln, t, t + ln.hold))
            t += ln.hold
            continue
        if ln.id in own:
            a = own[ln.id]
            sources[ln.id] = "own"
        else:
            key = hashlib.sha1(f"{ln.voice}|{ln.speed}|{ln.text}".encode()).hexdigest()[:16]
            p = os.path.join(cache, key + ".wav")
            if os.path.exists(p):
                a = load_audio(p)
            else:
                a = piper_tts(ln.text, ln.voice, ln.speed)
                save_wav(p, a)
            sources[ln.id] = "piper"
        a = apply_fx(a, ln.fx)
        a = a / (np.abs(a).max() + 1e-9) * 0.9
        clips.append((t, a))
        words = word_timings(ln.text, a, t)
        items.append(Timed(ln, t, t + len(a) / SR, words))
        t += len(a) / SR + ln.pause
    dur = t + tail
    track = np.zeros(int(dur * SR) + SR, np.float32)
    for st, a in clips:
        i = int(st * SR)
        track[i: i + len(a)] += a
    return Timeline(items, dur), track[: int(dur * SR)], sources
