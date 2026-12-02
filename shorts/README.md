# Funny-scary Shorts

Every Short here is original: the story, voice, art, music and sound effects are all made by code (no clips, samples or copyrighted characters). They're kid-friendly: no gore, no swearing.

| Folder | Story | Format | Length |
|---|---|---|---|
| `group-chat-3am/` | An unknown number joins the group chat... it's Grandma | Text-message story | 39 s |
| `mirror-lag/` | Your reflection stops copying you... it hates your music | Narrated POV | 37 s |
| `basement-breathing/` | The locked basement breathes... it's Dad's treadmill | Illustrated storybook scenes | 39 s |
| `substitute-teacher/` | The sub has no reflection... he's a vampire who warns you about quizzes | Notebook doodles | 38 s |
| `attic-footsteps/` | Footsteps in the attic at 2 AM... the cat runs a sock shop | Night-vision security cam | 34 s |

## What's in each folder

- `<story>.mp4`: the finished Short (1080x1920, 30 fps)
- `upload.txt`: title, description and hashtags to paste into YouTube
- `script.txt`: the script, with timestamps and HOOK / TENSION / SCARY / TWIST / QUESTION sections
- `captions.srt`: subtitles (optional upload: YouTube Studio > Subtitles)
- `preview-frames.png`: the busiest frames, checked before the render
- `build.py`: the story, visuals and sound in code

## Posting

1. Open YouTube on your phone or YouTube Studio on a computer.
2. Upload the `.mp4`. Vertical videos under 60 s automatically count as Shorts.
3. Paste the title and description from `upload.txt`.
4. Under audience, choose "No, it's not made for kids" if your audience is teens (COPPA setting); choose "Yes" only if you're aiming at under-13s, which turns off comments.
5. Pin a comment that repeats the ending question to get replies going.

## Use your own voice

Read `script.txt`. Record either:

- **one file per numbered line**: `shorts/<story>/voiceover/01.m4a`, `02.m4a`, ... (wav/mp3/m4a all work; skipped lines keep the computer voice), or
- **one take of everything**, pausing about a second between lines, saved as `shorts/<story>/voiceover.m4a`.

Then rebuild: `python3 shorts/<story>/build.py`. Captions, visuals and sound effects re-time themselves to your voice. Voice effects (deep reflection voice, robot treadmill, etc.) are applied automatically.

## Rebuilding / making changes

```bash
bash tools/setup.sh                                   # once: packages + offline Piper voices
python3 shorts/<story>/build.py --preview-only        # just the check frames (a few seconds)
python3 shorts/<story>/build.py                       # full render (~1-2 min)
python3 shorts/<story>/build.py --piper               # ignore your recording, use the computer voice
```

To change words, edit the `LINES` list in that story's `build.py`. The engine is in `tools/shortmaker/`: `voice.py` (narration + caption timing), `sfx.py` (synthesized sounds and music), `gfx.py` (drawing + captions), `build.py` (render pipeline).
