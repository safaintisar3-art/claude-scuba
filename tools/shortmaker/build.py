"""Build a Short: narration -> sound mix -> preview frames -> full render -> script & upload text.

A story module defines:
  SLUG, TITLE, DESCRIPTION, HASHTAGS, FORMAT
  LINES: list[Line]
  setup(tl)                    -> optional, precompute things from the timeline
  sound(mix, tl)               -> add sound effects / music to the Mixer
  draw(t, tl, cap) -> PIL.Image RGB 1080x1920  (cap is the Captioner; the story places captions)
  CAPTION_STYLE                -> key in gfx.CAPTION_STYLES
  key_moments(tl) -> list[(label, t)]   the busiest frames, saved for checking before the render

Usage:  python3 shorts/<story>/build.py [--preview-only] [--piper]
  --preview-only  save the key-moment frames and contact sheet, skip the full render
  --piper         ignore any recorded voiceover and use the Piper voice
"""
import argparse
import multiprocessing as mp
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from . import gfx, voice
from .sfx import Mixer

_S = {}


def _frame(i):
    t = i / gfx.FPS
    img = _S["mod"].draw(t, _S["tl"], _S["cap"])
    if img.size != (gfx.W, gfx.H):
        raise ValueError(f"frame size {img.size}")
    return img.convert("RGB").tobytes()


def fmt_srt(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_texts(mod, story_dir, tl, sources):
    spoken = [it for it in tl.items if it.line.text]
    # script.txt
    out = [mod.TITLE.upper(), f"Format: {mod.FORMAT}", f"Length: {tl.duration:.1f} s", ""]
    sec = None
    for n, it in enumerate(spoken, 1):
        ln = it.line
        if ln.section and ln.section != sec:
            sec = ln.section
            out += ["", f"[{sec}]"]
        who = f"{ln.who}: " if ln.who else ""
        fx = f"   (voice effect: {ln.fx})" if ln.fx else ""
        out.append(f"{n:02d}. [{it.start:5.1f}s] {who}{ln.text}{fx}")
    out += ["", "",
            "RECORD YOUR OWN VOICEOVER (optional)",
            "------------------------------------",
            "Option A: record one file per numbered line above and save them as",
            f"  shorts/{mod.SLUG}/voiceover/01.wav, 02.wav, ...  (mp3/m4a also work).",
            "  Any line you skip keeps the computer voice.",
            "Option B: record the whole script in one take, pausing about one second",
            f"  between numbered lines, and save it as shorts/{mod.SLUG}/voiceover.wav (or .m4a/.mp3).",
            f"Then run:  python3 shorts/{mod.SLUG}/build.py",
            "The video's timing, captions and sound effects follow your recording.",
            "Voice effects listed above are applied automatically.",
            "To go back to the computer voice:  python3 shorts/{}/build.py --piper".format(mod.SLUG)]
    with open(os.path.join(story_dir, "script.txt"), "w") as f:
        f.write("\n".join(out) + "\n")
    # upload.txt
    tags = " ".join(mod.HASHTAGS)
    with open(os.path.join(story_dir, "upload.txt"), "w") as f:
        f.write(f"TITLE\n{mod.TITLE}\n\nDESCRIPTION\n{mod.DESCRIPTION.strip()}\n\n{tags}\n\n"
                f"HASHTAGS\n{tags}\n")
    # captions.srt (upload as subtitles for accessibility)
    srt, k = [], 1
    for it in spoken:
        if not it.line.caption and not getattr(mod, "SRT_ALL", True):
            continue
        srt += [str(k), f"{fmt_srt(it.start)} --> {fmt_srt(it.end + 0.2)}", it.line.text, ""]
        k += 1
    with open(os.path.join(story_dir, "captions.srt"), "w") as f:
        f.write("\n".join(srt))


def contact_sheet(paths, labels, out):
    th_w, th_h = 270, 480
    cols = min(4, len(paths))
    rows = (len(paths) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (th_w + 10) + 10, rows * (th_h + 44) + 10), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (p, lab) in enumerate(zip(paths, labels)):
        im = Image.open(p).resize((th_w, th_h), Image.LANCZOS)
        x, y = 10 + (i % cols) * (th_w + 10), 10 + (i // cols) * (th_h + 44)
        sheet.paste(im, (x, y))
        d.text((x, y + th_h + 6), lab[:38], fill=(255, 255, 255), font=gfx.font("bold", 18))
    sheet.save(out)


def main(mod, story_dir):
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-only", action="store_true")
    ap.add_argument("--piper", action="store_true", help="ignore recorded voiceover")
    ap.add_argument("--frames", default="", help="extra preview times, comma-separated seconds")
    args = ap.parse_args()
    t0 = time.time()
    os.makedirs(os.path.join(story_dir, "build"), exist_ok=True)

    tl, vtrack, sources = voice.build_narration(mod.LINES, story_dir, use_own=not args.piper)
    own = sum(1 for v in sources.values() if v == "own")
    print(f"narration: {tl.duration:.1f}s, {len(sources)} lines ({own} recorded by you, "
          f"{len(sources) - own} Piper)")
    if not 30 <= tl.duration <= 60:
        print(f"WARNING: duration {tl.duration:.1f}s is outside 30-60s")

    if hasattr(mod, "setup"):
        mod.setup(tl)
    mix = Mixer(tl.duration)
    mod.sound(mix, tl)
    audio = mix.render(vtrack)
    wav = os.path.join(story_dir, "build", "audio.wav")
    voice.save_wav(wav, audio)

    cap = gfx.Captioner(tl, getattr(mod, "CAPTION_STYLE", "pop"),
                        only=getattr(mod, "CAPTION_ONLY", None), y=getattr(mod, "CAPTION_Y", None))
    _S.update(mod=mod, tl=tl, cap=cap)

    # preview frames of the busiest moments
    pdir = os.path.join(story_dir, "build", "preview")
    os.makedirs(pdir, exist_ok=True)
    for f in os.listdir(pdir):
        os.remove(os.path.join(pdir, f))
    moments = [("hook t=0.0", 0.0)] + list(mod.key_moments(tl))
    moments += [(f"t={x}", float(x)) for x in args.frames.split(",") if x]
    paths, labels = [], []
    for lab, t in moments:
        t = min(max(0, t), tl.duration - 0.05)
        p = os.path.join(pdir, f"{t:06.2f}.png")
        Image.frombytes("RGB", (gfx.W, gfx.H), _frame(int(round(t * gfx.FPS)))).save(p)
        paths.append(p)
        labels.append(f"{t:.1f}s {lab}")
    contact_sheet(paths, labels, os.path.join(pdir, "contact.png"))
    contact_sheet(paths, labels, os.path.join(story_dir, "preview-frames.png"))
    write_texts(mod, story_dir, tl, sources)
    print(f"preview frames: {pdir}")
    if args.preview_only:
        return

    out = os.path.join(story_dir, f"{mod.SLUG}.mp4")
    n = int(tl.duration * gfx.FPS)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{gfx.W}x{gfx.H}", "-r", str(gfx.FPS), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M",
           "-pix_fmt", "yuv420p",
           "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    ctx = mp.get_context("fork")
    with ctx.Pool(max(1, os.cpu_count())) as pool:
        for i, buf in enumerate(pool.imap(_frame, range(n), chunksize=6)):
            ff.stdin.write(buf)
            if i % 150 == 0:
                print(f"  frame {i}/{n}", flush=True)
    ff.stdin.close()
    if ff.wait() != 0:
        sys.exit("ffmpeg failed")
    print(f"done: {out}  ({time.time() - t0:.0f}s)")
