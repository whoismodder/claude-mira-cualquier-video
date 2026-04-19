#!/bin/bash
# download.sh — Descarga video + audio + metadata con yt-dlp
# Uso: bash download.sh <URL> [output_dir]
# Output: video.mp4, audio.mp3, metadata.json, subs (si hay)

set -euo pipefail

URL="${1:?Uso: download.sh <URL> [output_dir]}"
OUTPUT_DIR="${2:-/tmp/aprender-video}"

# Crear directorio de trabajo
mkdir -p "$OUTPUT_DIR"

echo ">>> Extrayendo metadata..."
yt-dlp --dump-json --no-download "$URL" 2>/dev/null > "$OUTPUT_DIR/metadata.json"

# Extraer info clave
TITLE=$(python3 -c "import json,sys; d=json.load(open('$OUTPUT_DIR/metadata.json')); print(d.get('title','unknown'))" 2>/dev/null || echo "unknown")
DURATION=$(python3 -c "import json,sys; d=json.load(open('$OUTPUT_DIR/metadata.json')); print(d.get('duration',0))" 2>/dev/null || echo "0")
VIDEO_ID=$(python3 -c "import json,sys; d=json.load(open('$OUTPUT_DIR/metadata.json')); print(d.get('id','unknown'))" 2>/dev/null || echo "unknown")

echo ">>> Video: $TITLE"
echo ">>> Duracion: ${DURATION}s"
echo ">>> ID: $VIDEO_ID"

# Detectar plataforma para cookies
PLATFORM="generic"
if [[ "$URL" == *"youtube.com"* ]] || [[ "$URL" == *"youtu.be"* ]]; then
    PLATFORM="youtube"
elif [[ "$URL" == *"x.com"* ]] || [[ "$URL" == *"twitter.com"* ]]; then
    PLATFORM="twitter"
elif [[ "$URL" == *"instagram.com"* ]]; then
    PLATFORM="instagram"
elif [[ "$URL" == *"tiktok.com"* ]]; then
    PLATFORM="tiktok"
fi

echo ">>> Plataforma: $PLATFORM"

# Armar opciones de yt-dlp
YTDLP_OPTS=(
    -o "$OUTPUT_DIR/video.%(ext)s"
    --format "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
    --merge-output-format mp4
    --no-playlist
)

# Cookies para plataformas que lo necesitan
if [[ "$PLATFORM" == "twitter" ]] || [[ "$PLATFORM" == "instagram" ]]; then
    # Intentar con cookies de Firefox primero, Chrome segundo
    if command -v firefox &>/dev/null || [ -d "$HOME/Library/Application Support/Firefox" ]; then
        YTDLP_OPTS+=(--cookies-from-browser firefox)
    elif command -v google-chrome &>/dev/null || [ -d "$HOME/Library/Application Support/Google/Chrome" ]; then
        YTDLP_OPTS+=(--cookies-from-browser chrome)
    fi
fi

# Subtitulos (YouTube principalmente)
if [[ "$PLATFORM" == "youtube" ]]; then
    YTDLP_OPTS+=(
        --write-subs
        --write-auto-subs
        --sub-langs "en,es,zh"
        --sub-format json3
        --convert-subs srt
    )
fi

echo ">>> Descargando video..."
yt-dlp "${YTDLP_OPTS[@]}" "$URL" 2>&1

# Extraer audio separado para whisper (mp3 mono 16kHz)
VIDEO_FILE=$(find "$OUTPUT_DIR" -name "video.*" -not -name "*.json" -not -name "*.srt" -not -name "*.vtt" | head -1)
if [ -n "$VIDEO_FILE" ]; then
    echo ">>> Extrayendo audio..."
    ffmpeg -i "$VIDEO_FILE" -vn -acodec libmp3lame -ar 16000 -ac 1 -q:a 4 "$OUTPUT_DIR/audio.mp3" -y 2>/dev/null
    echo ">>> Audio extraido: $OUTPUT_DIR/audio.mp3"
fi

# Resumen final
echo "=== DESCARGA COMPLETA ==="
echo "DIR: $OUTPUT_DIR"
echo "PLATFORM: $PLATFORM"
echo "TITLE: $TITLE"
echo "DURATION: $DURATION"
echo "VIDEO_ID: $VIDEO_ID"
ls -lh "$OUTPUT_DIR/"
