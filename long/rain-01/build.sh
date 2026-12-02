#!/usr/bin/env bash
# Build "10 Hours of Rain on a Window" from scratch.
#   pip install numpy scipy pyloudnorm soundfile pillow ; needs ffmpeg
# Outputs (in this folder): rain-01_10h.mp4, rain-01_preview_1min.mp4, thumbnail.jpg
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build

LOOP_S=1500          # 25-minute seamless audio loop
SEG_S=30             # 30-second seamless video segment
TOTAL_S=36000        # 10 hours
LOOPS=$((TOTAL_S / LOOP_S))      # 24
SEGS=$((TOTAL_S / SEG_S))        # 1200

# 1) synthesize audio loop and draw/encode the video segment
[ -f build/rain_loop_25min.wav ] || python3 src/make_audio.py --seconds $LOOP_S --out build/rain_loop_25min.wav
[ -f build/segment_30s.mp4 ] || python3 src/make_video.py --seconds $SEG_S --fps 24 --out build/segment_30s.mp4 --still build/still.png
python3 src/make_thumbnail.py build/still.png thumbnail.jpg

# 2) concat lists (the files repeat back to back with no gap)
: > build/audio_list.txt; for _ in $(seq $LOOPS); do echo "file 'rain_loop_25min.wav'" >> build/audio_list.txt; done
: > build/video_list.txt; for _ in $(seq $SEGS);  do echo "file 'segment_30s.mp4'"   >> build/video_list.txt; done

# 3) 10-hour audio: the PCM loop is joined sample-exactly, then encoded once as one
#    continuous AAC stream (so there is no encoder seam at the loop points)
ffmpeg -y -hide_banner -loglevel error -stats -f concat -safe 0 -i build/audio_list.txt \
  -c:a aac -b:a 160k -ar 48000 build/audio_10h.m4a

# 4) 10-hour video: repeat the encoded segment with stream copy (no re-encode), mux audio
ffmpeg -y -hide_banner -loglevel error -stats -f concat -safe 0 -i build/video_list.txt \
  -i build/audio_10h.m4a -map 0:v -map 1:a -c copy -t $TOTAL_S -movflags +faststart rain-01_10h.mp4

# 5) 1-minute preview. Starts 30 s before the end of the audio loop, so the
#    loop point is at 0:30 in the preview - listen there for any seam.
ffmpeg -y -hide_banner -loglevel error -stream_loop 1 -i build/segment_30s.mp4 \
  -ss $((LOOP_S - 30)) -f concat -safe 0 -i build/audio_list.txt \
  -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -t 60 -movflags +faststart rain-01_preview_1min.mp4

ls -l rain-01_10h.mp4 rain-01_preview_1min.mp4 thumbnail.jpg
ffprobe -v error -show_entries format=duration,size -of default=nw=1 rain-01_10h.mp4
