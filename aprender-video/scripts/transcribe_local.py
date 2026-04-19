#!/usr/bin/env python3
"""
transcribe_local.py — Transcripcion local con mlx-whisper
Uso: python3 transcribe_local.py <audio_path> [output_path]

Para archivos >30 min: splitea en chunks de 20 min para evitar OOM.
NO usa word_timestamps (memory leak en archivos largos).
Output: JSON con [{start, end, text}, ...]
"""

import sys
import os
import json
import subprocess
import tempfile
import glob

MODELO = "mlx-community/whisper-large-v3-turbo"
CHUNK_DURATION = 1200  # 20 minutos en segundos
MAX_DURATION_LOCAL = 1800  # 30 min — arriba de esto, considerar splitear


def get_audio_duration(audio_path: str) -> float:
    """Obtiene duracion del audio en segundos via ffprobe."""
    cmd = [
        "ffprobe", "-v", "quiet", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", audio_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return float(result.stdout.strip())


def split_audio(audio_path: str, chunk_dir: str, chunk_duration: int = CHUNK_DURATION) -> list:
    """Splitea audio en chunks de N segundos. Retorna lista de paths."""
    os.makedirs(chunk_dir, exist_ok=True)

    cmd = [
        "ffmpeg", "-i", audio_path,
        "-f", "segment", "-segment_time", str(chunk_duration),
        "-c", "copy", "-reset_timestamps", "1",
        os.path.join(chunk_dir, "chunk_%03d.mp3"),
        "-y"
    ]
    subprocess.run(cmd, capture_output=True, check=True)

    chunks = sorted(glob.glob(os.path.join(chunk_dir, "chunk_*.mp3")))
    return chunks


def transcribe_audio(audio_path: str) -> list:
    """Transcribe un archivo de audio con mlx-whisper. Retorna segmentos."""
    import mlx_whisper

    result = mlx_whisper.transcribe(
        audio_path,
        path_or_hf_repo=MODELO,
        word_timestamps=False,  # Evitar memory leak en archivos largos
        verbose=False
    )

    segments = []
    for seg in result.get("segments", []):
        segments.append({
            "start": round(seg["start"], 2),
            "end": round(seg["end"], 2),
            "text": seg["text"].strip()
        })

    return segments


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 transcribe_local.py <audio_path> [output_path]")
        sys.exit(1)

    audio_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(audio_path), "transcript.json"
    )

    if not os.path.exists(audio_path):
        print(f"Error: archivo no encontrado: {audio_path}")
        sys.exit(1)

    duration = get_audio_duration(audio_path)
    print(f">>> Duracion del audio: {duration:.0f}s ({duration/60:.1f} min)")
    print(f">>> Modelo: {MODELO}")

    all_segments = []

    if duration > MAX_DURATION_LOCAL:
        # Splitear en chunks para evitar OOM
        print(f">>> Audio largo ({duration/60:.0f} min) — spliteando en chunks de {CHUNK_DURATION//60} min...")

        chunk_dir = tempfile.mkdtemp(prefix="whisper_chunks_")
        chunks = split_audio(audio_path, chunk_dir)
        print(f">>> {len(chunks)} chunks creados")

        offset = 0.0
        for i, chunk_path in enumerate(chunks):
            chunk_duration = get_audio_duration(chunk_path)
            print(f">>> Transcribiendo chunk {i+1}/{len(chunks)} ({chunk_duration:.0f}s)...")

            segments = transcribe_audio(chunk_path)

            # Ajustar timestamps con offset
            for seg in segments:
                seg["start"] = round(seg["start"] + offset, 2)
                seg["end"] = round(seg["end"] + offset, 2)
                all_segments.append(seg)

            offset += chunk_duration

        # Limpiar chunks temporales
        import shutil
        shutil.rmtree(chunk_dir, ignore_errors=True)
    else:
        print(f">>> Transcribiendo audio completo...")
        all_segments = transcribe_audio(audio_path)

    # Guardar resultado
    output_data = {
        "duration": round(duration, 2),
        "model": MODELO,
        "method": "mlx-whisper-local",
        "segments": all_segments,
        "total_segments": len(all_segments)
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output_data, f, ensure_ascii=False, indent=2)

    print(f">>> Transcripcion completa: {len(all_segments)} segmentos")
    print(f">>> Guardado en: {output_path}")


if __name__ == "__main__":
    main()
