#!/usr/bin/env python3
"""
detect_cues.py — Pre-filtro de frases deicticas (visual cues) en transcript
Uso: python3 detect_cues.py <transcript.json> [output_path]

Busca frases que indican que el speaker esta mostrando algo visual.
Output: JSON con timestamps marcados por confianza.
Este es un PRE-FILTRO rapido — Claude despues refina con su inteligencia.
"""

import sys
import os
import json
import re

# Frases deicticas por idioma y nivel de confianza
# HIGH = referencia directa a algo visual
# MEDIUM = posible referencia visual

PATTERNS = {
    "high": [
        # English - direct visual references
        r"\b(look at|looking at)\b",
        r"\bas you can see\b",
        r"\b(on the screen|on screen)\b",
        r"\bthis (chart|graph|diagram|slide|image|picture|screenshot|table|figure)\b",
        r"\b(here'?s|here is) (the|my|our|a) (code|chart|graph|screen|slide|result|output|demo)\b",
        r"\blet me show you\b",
        r"\b(watch|see) (this|what happens|here)\b",
        r"\b(this is what|that'?s what) (it|the) look",
        r"\bon the (left|right|top|bottom)\b",
        r"\b(click|clicking|clicked) (on|here)\b",
        r"\b(open|opening|opened) (the|this|my)\b",
        # Spanish - direct visual references
        r"\b(miren|mir[aá])\b.*\b(esto|ac[aá]|aqu[ií])\b",
        r"\bfij[eé]nse\b",
        r"\bcomo (pueden|pods) ver\b",
        r"\b(ac[aá]|aqu[ií]) (se ve|tenemos|est[aá])\b",
        r"\ben (la|esta) pantalla\b",
        r"\beste (gr[aá]fico|diagrama|c[oó]digo|slide|cuadro)\b",
        r"\bvean (esto|ac[aá])\b",
        # Chinese - direct visual references
        r"[\u4f60\u4eec]*\u770b[\u8fd9\u8fd9\u91cc\u6b64]",  # 看这/看这里
        r"\u53ef\u4ee5\u770b\u5230",  # 可以看到
        r"\u5c4f\u5e55\u4e0a",  # 屏幕上
        r"\u8fd9\u4e2a[\u56fe\u8868\u4ee3\u7801\u9875\u9762]",  # 这个图/表/代码/页面
    ],
    "medium": [
        # English - possible visual context
        r"\b(notice|noticed) (how|that|the)\b",
        r"\b(right here|over here|down here|up here)\b",
        r"\bif (you|we) (look|zoom)\b",
        r"\b(this|that) (shows|displays|demonstrates|illustrates)\b",
        r"\bthe (output|result|error|log|console) (shows|says|is)\b",
        r"\b(I'?m|we'?re|I am) (going to|gonna) (show|demonstrate|open|pull up)\b",
        r"\b(scroll|scrolling) (down|up|to)\b",
        r"\b(highlight|highlighting|highlighted)\b",
        r"\b(zoom|zooming) (in|into|on)\b",
        # Spanish - possible visual context
        r"\b(not[eé]n|noten) (que|como|c[oó]mo)\b",
        r"\b(ac[aá] abajo|ac[aá] arriba|por ac[aá])\b",
        r"\bsi (miran|ven|observan)\b",
        r"\b(muestra|muestre|mostr[aá])\b",
        r"\bel (resultado|output|error|log)\b.{0,20}\b(muestra|dice|es)\b",
        r"\bvoy a (mostrar|abrir|ense[nñ]ar)\b",
    ]
}


def detect_visual_cues(transcript_path: str) -> list:
    """Analiza transcript y marca segmentos con cues visuales."""
    with open(transcript_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    segments = data.get("segments", [])
    results = []

    for seg in segments:
        text = seg.get("text", "").lower()
        start = seg.get("start", 0)
        end = seg.get("end", 0)

        confidence = None
        matched_pattern = None

        # Buscar high confidence primero
        for pattern in PATTERNS["high"]:
            if re.search(pattern, text, re.IGNORECASE):
                confidence = "high"
                matched_pattern = pattern
                break

        # Si no hay high, buscar medium
        if not confidence:
            for pattern in PATTERNS["medium"]:
                if re.search(pattern, text, re.IGNORECASE):
                    confidence = "medium"
                    matched_pattern = pattern
                    break

        if confidence:
            results.append({
                "ts": round(start, 2),
                "end": round(end, 2),
                "confidence": confidence,
                "text": seg.get("text", "").strip(),
                "reason": f"visual_cue ({confidence}): matched pattern",
                "pattern": matched_pattern
            })

    return results


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 detect_cues.py <transcript.json> [output_path]")
        sys.exit(1)

    transcript_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(
        os.path.dirname(transcript_path), "visual_cues.json"
    )

    if not os.path.exists(transcript_path):
        print(f"Error: archivo no encontrado: {transcript_path}")
        sys.exit(1)

    print(f">>> Analizando transcript para cues visuales...")
    cues = detect_visual_cues(transcript_path)

    high = sum(1 for c in cues if c["confidence"] == "high")
    medium = sum(1 for c in cues if c["confidence"] == "medium")

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(cues, f, ensure_ascii=False, indent=2)

    print(f">>> Encontrados: {len(cues)} cues ({high} high, {medium} medium)")
    print(f">>> Guardado en: {output_path}")

    # Mostrar resumen
    for cue in cues[:20]:  # Primeros 20
        ts_min = int(cue["ts"] // 60)
        ts_sec = int(cue["ts"] % 60)
        print(f"  [{ts_min:02d}:{ts_sec:02d}] [{cue['confidence']}] {cue['text'][:80]}")

    if len(cues) > 20:
        print(f"  ... y {len(cues) - 20} mas")


if __name__ == "__main__":
    main()
