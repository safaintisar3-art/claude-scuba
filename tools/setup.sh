#!/usr/bin/env bash
# One-time setup for making Shorts: Python packages, ffmpeg check, Piper voices.
# Run from the repo root:  bash tools/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if ! command -v ffmpeg >/dev/null; then
  echo "ffmpeg is missing. Install it (Ubuntu: sudo apt-get install -y ffmpeg, Mac: brew install ffmpeg)."
  exit 1
fi
python3 -m pip install --quiet piper-tts numpy pillow scipy

VOICES=tools/piper-voices
mkdir -p "$VOICES"
for v in en-us-ryan-high en-us-lessac-medium; do
  if [ ! -f "$VOICES/$v/$v.onnx" ]; then
    echo "downloading voice $v ..."
    curl -sSL -o "$VOICES/$v.tar.gz" "https://github.com/rhasspy/piper/releases/download/v0.0.2/voice-$v.tar.gz"
    mkdir -p "$VOICES/$v" && tar xzf "$VOICES/$v.tar.gz" -C "$VOICES/$v" && rm "$VOICES/$v.tar.gz"
  fi
done
echo "ready. Build a Short with:  python3 shorts/<story>/build.py"
