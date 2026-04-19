#!/usr/bin/env python3
"""
extract_frames.py — Extrae frames de un video en timestamps especificos
Uso: python3 extract_frames.py <video_path> <timestamps_json> [--resolution 640x480] [--output_dir frames/]

timestamps_json: archivo JSON con [{ts: float, reason: str}, ...]
Output: frames/ con frame_NNNN.jpg + frames_index.json
"""

import sys
import os
import json
import subprocess
import argparse


def extract_frame(video_path: str, timestamp: float, output_path: str, resolution: str = "640x480") -> bool:
    """Extrae un frame en un timestamp especifico con ffmpeg."""
    width, height = resolution.split("x")

    cmd = [
        "ffmpeg",
        "-ss", str(timestamp),      # Input seeking (rapido, busca keyframe mas cercano)
        "-i", video_path,
        "-frames:v", "1",            # Solo 1 frame
        "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        "-q:v", "2",                 # Calidad JPEG alta
        "-y",                        # Overwrite
        output_path
    ]

    result = subprocess.run(cmd, capture_output=True, timeout=30)
    return result.returncode == 0


def format_timestamp(seconds: float) -> str:
    """Convierte segundos a formato HH:MM:SS."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def main():
    parser = argparse.ArgumentParser(description="Extrae frames en timestamps especificos")
    parser.add_argument("video_path", help="Path al archivo de video")
    parser.add_argument("timestamps_json", help="JSON con timestamps [{ts, reason}, ...]")
    parser.add_argument("--resolution", default="640x480", help="Resolucion de frames (default: 640x480)")
    parser.add_argument("--output_dir", default=None, help="Directorio de salida (default: junto al video)")
    args = parser.parse_args()

    if not os.path.exists(args.video_path):
        print(f"Error: video no encontrado: {args.video_path}")
        sys.exit(1)

    # Leer timestamps
    with open(args.timestamps_json, "r") as f:
        timestamps = json.load(f)

    if not timestamps:
        print("No hay timestamps para extraer")
        sys.exit(0)

    # Directorio de salida
    output_dir = args.output_dir or os.path.join(os.path.dirname(args.video_path), "frames")
    os.makedirs(output_dir, exist_ok=True)

    print(f">>> Extrayendo {len(timestamps)} frames a {args.resolution}...")

    index = []
    for i, entry in enumerate(timestamps):
        ts = entry["ts"] if isinstance(entry, dict) else entry
        reason = entry.get("reason", "") if isinstance(entry, dict) else ""

        filename = f"frame_{i:04d}.jpg"
        output_path = os.path.join(output_dir, filename)

        success = extract_frame(args.video_path, ts, output_path, args.resolution)

        if success:
            index.append({
                "index": i,
                "timestamp": ts,
                "timestamp_fmt": format_timestamp(ts),
                "reason": reason,
                "path": output_path,
                "filename": filename
            })
            print(f"  [{format_timestamp(ts)}] {filename} — {reason}")
        else:
            print(f"  [{format_timestamp(ts)}] FALLO — {reason}")

    # Guardar indice
    index_path = os.path.join(output_dir, "frames_index.json")
    with open(index_path, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False, indent=2)

    print(f">>> {len(index)}/{len(timestamps)} frames extraidos")
    print(f">>> Indice: {index_path}")


if __name__ == "__main__":
    main()
