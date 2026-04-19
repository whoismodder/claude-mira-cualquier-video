#!/usr/bin/env python3
"""
transcribe_groq.py — Transcripcion via Groq API (whisper-large-v3-turbo)
Usa curl para las requests (más confiable que urllib para multipart).
"""

import sys
import os
import json
import subprocess
import tempfile
import glob
import time

MODELO = "whisper-large-v3-turbo"
MAX_FILE_SIZE = 24 * 1024 * 1024
CHUNK_DURATION = 600  # 10 min
RATE_LIMIT_DELAY = 3.5
RATE_LIMIT_WAIT = 240  # 4 min cuando pega rate limit de audio/hora


def get_audio_duration(audio_path: str) -> float:
    cmd = ["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", audio_path]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def split_audio(audio_path: str, chunk_dir: str) -> list:
    os.makedirs(chunk_dir, exist_ok=True)
    cmd = ["ffmpeg", "-i", audio_path,
           "-f", "segment", "-segment_time", str(CHUNK_DURATION),
           "-vn", "-acodec", "libmp3lame", "-ar", "16000", "-ac", "1",
           "-b:a", "64k", "-reset_timestamps", "1",
           os.path.join(chunk_dir, "chunk_%03d.mp3"), "-y"]
    subprocess.run(cmd, capture_output=True, check=True)
    return sorted(glob.glob(os.path.join(chunk_dir, "chunk_*.mp3")))


def transcribe_chunk_groq(audio_path: str, api_key: str, retries: int = 10) -> list:
    """Transcribe un chunk via Groq API usando curl."""
    for attempt in range(retries):
        cmd = [
            "curl", "-s",
            "-X", "POST", "https://api.groq.com/openai/v1/audio/transcriptions",
            "-H", f"Authorization: Bearer {api_key}",
            "-F", f"file=@{audio_path}",
            "-F", f"model={MODELO}",
            "-F", "response_format=verbose_json",
            "-F", "timestamp_granularities[]=segment"
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)

        if result.returncode != 0:
            print(f"  curl error (attempt {attempt+1}): {result.stderr[:200]}")
            if attempt < retries - 1:
                time.sleep(5)
                continue
            raise Exception(f"curl failed after {retries} attempts")

        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError:
            print(f"  JSON parse error (attempt {attempt+1}): {result.stdout[:200]}")
            if attempt < retries - 1:
                time.sleep(5)
                continue
            raise

        if "error" in data:
            error_msg = data["error"].get("message", str(data["error"]))
            print(f"  Groq error (attempt {attempt+1}): {error_msg}")
            if "rate_limit" in error_msg.lower() or "Rate limit" in error_msg or "429" in str(data):
                # Extraer tiempo de espera del mensaje si es posible
                import re
                wait_match = re.search(r'(\d+)m(\d+)', error_msg)
                if wait_match:
                    wait_secs = int(wait_match.group(1)) * 60 + int(wait_match.group(2)) + 10
                else:
                    wait_secs = RATE_LIMIT_WAIT
                print(f"    ⏳ Rate limit — esperando {wait_secs}s...")
                time.sleep(wait_secs)
                continue
            if attempt < retries - 1:
                time.sleep(5)
                continue
            raise Exception(f"Groq API error: {error_msg}")

        segments = []
        for seg in data.get("segments", []):
            segments.append({
                "start": round(seg.get("start", 0), 2),
                "end": round(seg.get("end", 0), 2),
                "text": seg.get("text", "").strip()
            })
        return segments

    return []


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 transcribe_groq.py <audio_path> [output_path]")
        sys.exit(1)

    audio_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(audio_path), "transcript.json")

    api_key = os.environ.get("GROQ_API_KEY", "")
    if not api_key:
        print("Error: GROQ_API_KEY no configurada")
        sys.exit(1)

    if not os.path.exists(audio_path):
        print(f"Error: archivo no encontrado: {audio_path}")
        sys.exit(1)

    duration = get_audio_duration(audio_path)
    file_size = os.path.getsize(audio_path)

    print(f">>> Duracion: {duration:.0f}s ({duration/60:.1f} min)")
    print(f">>> Tamaño: {file_size / 1024 / 1024:.1f} MB")
    print(f">>> Modelo: {MODELO} (Groq)")
    print(f">>> Costo estimado: ${(duration/3600) * 0.04:.3f}")

    all_segments = []
    chunk_dir = os.path.join(os.path.dirname(audio_path), "chunks")

    if file_size > MAX_FILE_SIZE:
        print(f">>> Archivo grande ({file_size/1024/1024:.0f}MB) — spliteando en chunks de {CHUNK_DURATION//60} min...")
        chunks = split_audio(audio_path, chunk_dir)
        print(f">>> {len(chunks)} chunks creados")

        offset = 0.0
        for i, chunk_path in enumerate(chunks):
            chunk_duration = get_audio_duration(chunk_path)
            chunk_size = os.path.getsize(chunk_path)
            print(f">>> Chunk {i+1}/{len(chunks)}: {chunk_duration:.0f}s, {chunk_size/1024/1024:.1f}MB")

            segments = transcribe_chunk_groq(chunk_path, api_key)

            for seg in segments:
                seg["start"] = round(seg["start"] + offset, 2)
                seg["end"] = round(seg["end"] + offset, 2)
                all_segments.append(seg)

            offset += chunk_duration
            print(f"    → {len(segments)} segmentos, offset ahora: {offset:.0f}s")

            if i < len(chunks) - 1:
                time.sleep(RATE_LIMIT_DELAY)
    else:
        print(">>> Enviando a Groq...")
        all_segments = transcribe_chunk_groq(audio_path, api_key)

    output_data = {
        "duration": round(duration, 2),
        "model": MODELO,
        "method": "groq-api",
        "cost_usd": round((duration / 3600) * 0.04, 4),
        "segments": all_segments,
        "total_segments": len(all_segments)
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f">>> Transcripcion completa: {len(all_segments)} segmentos")
    print(f">>> Costo: ${output_data['cost_usd']}")
    print(f">>> Guardado en: {output_path}")


if __name__ == "__main__":
    main()
