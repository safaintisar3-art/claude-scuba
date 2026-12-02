# Long ambient videos (10 hours)

Each video is synthesized from scratch: no downloaded or copyrighted audio or images.
Each one gets its own folder with its own `src/` scripts, `build.sh`, thumbnail and
`youtube.txt` (title, description, tags). Rendered video and intermediate files are in
`build/` and `*.mp4`, which git ignores because they are far too large for the repo.
Rebuild them with `bash long/<name>/build.sh`.

Shared recipe:
- Audio: a 20–30 min loop that is periodic by design (circular FFT noise shaping,
  whole-cycle modulation, wrapped event tails). The PCM loop is concatenated to 10 h
  and encoded once, so the loop points have no encoder seam. Target is -20 LUFS with
  true peak under -1 dBTP.
- Video: a scene drawn in code, with a short segment that loops exactly. The segment
  is encoded once and repeated with the concat demuxer using `-c copy`.

## Series: keep every video clearly different

| # | Folder | Sound | Scene | Palette |
|---|--------|-------|-------|---------|
| 01 | `rain-01` | steady rain on a window: hiss, droplet ticks, sill drips | dark room at night, rainy window, blurred city bokeh, warm table lamp | navy + amber |
| 02 | planned | rain on a tent: duller, lower patter on fabric, no glass ticks | inside a tent, lantern glow on canvas, forest silhouettes | green + lantern yellow |
| 03 | planned | thunderstorm: heavier rain + distant rolling thunder (soft, no sharp cracks) | stormy sky over hills, occasional faint lightning glow | slate blue + violet |
| 04 | planned | brown noise: deep, smooth | minimal: slow drifting gradient / abstract dunes | warm browns |
| 05 | planned | pink noise | minimal soft geometric waves | dusty pink + grey |
| 06 | planned | box fan: motor hum + air whoosh, slight blade rhythm | dim bedroom, fan silhouette against window blinds | cool grey + moonlight |
| 07 | planned | ocean waves: slow swells, soft shore wash | moonlit beach, horizon line, gentle shimmer | teal + silver |

Rules for new videos: use a different scene, colour palette and thumbnail layout and colour
from earlier ones. Use a new random seed. Don't reuse a title pattern word-for-word.
