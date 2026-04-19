---
name: aprender-video
description: "Aprender de cualquier video: descarga, transcribe, detecta momentos visuales en el transcript, extrae frames inteligentes y arma una timeline interactiva. Triggers: mirá este video, aprendé de este video, transcribí este video, resumime este video, qué dice este video, estudiá este video, aprender-video"
allowed-tools: Bash, Read, Write, Edit, Agent, WebFetch
---

# Aprender Video — Pipeline Video a Conocimiento

## Qué hace

Recibe un video de cualquier plataforma (YouTube, X, Instagram, TikTok, 1500+ sitios), lo procesa completo, y genera una timeline intercalada texto+frames donde los frames se extraen SOLO cuando el transcript indica que hay algo visual importante. Después el usuario puede pedir resumen, mini-curso, flashcards, deep dive en secciones, etc.

## Concepto clave: Transcript-Guided Frame Extraction

NO extraemos frames a intervalos fijos. Leemos el transcript y detectamos CUÁNDO el speaker referencia algo visual ("miren esto", "as you can see", "este gráfico muestra"). Solo ahí extraemos frames. 20-50 frames con propósito > 200 frames ciegos.

## Directorio de trabajo

Todo se guarda en `/tmp/aprender-video/` durante el procesamiento.
El resultado final va a `workspace/video_[nombre]_[fecha].md` en el proyecto actual.

## Scripts disponibles

```
~/.claude/skills/aprender-video/scripts/
├── download.sh           # Descarga video + audio + metadata
├── transcribe_local.py   # mlx-whisper (< 30 min, $0)
├── transcribe_groq.py    # Groq API (> 30 min, $0.04/hr)
├── extract_frames.py     # ffmpeg en timestamps específicos
└── detect_cues.py        # Pre-filtro regex de frases visuales
```

---

## PIPELINE COMPLETO

### FASE 0 — Detectar entorno y dependencias

ANTES de tocar nada, corré estos checks en paralelo y parseá el resultado:

```bash
uname -s              # Darwin (Mac) / Linux / MINGW (Windows Git Bash)
uname -m              # arm64 (Apple Silicon) / x86_64 (Intel/AMD)
which yt-dlp          # debe existir
which ffmpeg          # debe existir
which python3         # debe existir
python3 -c "import mlx_whisper" 2>/dev/null && echo "mlx-whisper OK" || echo "mlx-whisper MISSING"
python3 -c "import whisper" 2>/dev/null && echo "openai-whisper OK" || echo "openai-whisper MISSING"
echo "GROQ_API_KEY: ${GROQ_API_KEY:+SET}${GROQ_API_KEY:-NOT_SET}"
```

**Decidí qué método de transcripción usar según OS + arquitectura:**

| Sistema | Método preferido | Fallback |
|---------|------------------|----------|
| Mac Apple Silicon (arm64) | mlx-whisper local | openai-whisper local |
| Mac Intel (x86_64) | openai-whisper local | Groq (si hay key) |
| Linux | openai-whisper local | Groq (si hay key) |
| Windows (MINGW/Cygwin/WSL) | openai-whisper local | Groq (si hay key) |
| Cualquiera con video > 30 min | Groq (si hay key) | Local con split |

**Si falta alguna dependencia**, NO sigas. Mostrale al usuario el comando exacto según su OS:

**macOS:**
```bash
brew install yt-dlp ffmpeg python3
# Apple Silicon:
pip3 install mlx-whisper
# Intel:
pip3 install openai-whisper
```

**Linux (Debian/Ubuntu):**
```bash
sudo apt update && sudo apt install -y ffmpeg python3-pip
pip3 install yt-dlp openai-whisper
```

**Linux (Fedora/Arch):** usar `dnf` o `pacman` respectivamente.

**Windows:** recomendarle que use **WSL2 con Ubuntu** (más simple que Git Bash). Pasos:
```powershell
wsl --install
```
Después dentro de WSL seguir las instrucciones de Linux.

**Si `transcribe_local.py` no sirve para el OS/arch del usuario** (ej: Mac Intel sin mlx), saltá a Groq si hay `GROQ_API_KEY`, o avisá al usuario antes de seguir.

### FASE 1 — Descargar

```bash
bash ~/.claude/skills/aprender-video/scripts/download.sh "URL" /tmp/aprender-video
```

Lee la salida para obtener:
- `DURATION`: duración en segundos
- `PLATFORM`: youtube/twitter/instagram/tiktok/generic
- `TITLE`: título del video

Verificá que existan:
- `/tmp/aprender-video/video.mp4` (o similar)
- `/tmp/aprender-video/audio.mp3`
- `/tmp/aprender-video/metadata.json`

Si hay subtítulos descargados (`.srt`), usarlos como transcript y SALTAR Fase 2.

### FASE 2 — Transcribir

**Elegir método según duración:**

| Duración | Método | Comando |
|----------|--------|---------|
| < 30 min | mlx-whisper local | `python3 ~/.claude/skills/aprender-video/scripts/transcribe_local.py /tmp/aprender-video/audio.mp3` |
| ≥ 30 min | Groq API | `python3 ~/.claude/skills/aprender-video/scripts/transcribe_groq.py /tmp/aprender-video/audio.mp3` |
| ≥ 30 min sin GROQ_API_KEY | mlx-whisper local (splitea auto) | Mismo que < 30 min, splitea en chunks de 20 min |

Output: `/tmp/aprender-video/transcript.json`

### FASE 3 — Detectar momentos visuales

**Paso 3a — Pre-filtro regex:**
```bash
python3 ~/.claude/skills/aprender-video/scripts/detect_cues.py /tmp/aprender-video/transcript.json
```
Output: `/tmp/aprender-video/visual_cues.json` con timestamps pre-marcados.

**Paso 3b — Refinamiento Claude (TU trabajo):**

Lee `/tmp/aprender-video/transcript.json` completo.
Para cada segmento, decidí:

- **`visual_required`**: el speaker está mostrando algo que NECESITA ser visto para entender. Extraer frame.
- **`topic_change`**: cambió el tema significativamente. Extraer frame como contexto.
- **`text_only`**: es explicación verbal pura. No extraer frame.

**Criterios para `visual_required`:**
1. Usa frases deícticas (consultá `reference/visual_cues.md` si necesitás)
2. Describe algo en pantalla (gráfico, código, UI, slide)
3. Hace una demo o walkthrough
4. Muestra un resultado, output, error

**Criterios para `topic_change`:**
1. Introduce un tema nuevo
2. Cambia de sección explícitamente
3. Empieza una nueva parte del tutorial/charla
4. Hay un silencio largo seguido de nuevo contenido

Crear un JSON con los timestamps:
```json
[
  {"ts": 45.5, "reason": "topic_change: introduce order flow"},
  {"ts": 92.3, "reason": "visual_required: muestra gráfico de velas"},
  {"ts": 155.0, "reason": "visual_required: 'miren este indicador'"}
]
```

Guardar en `/tmp/aprender-video/timestamps_to_extract.json`

### FASE 4 — Extraer frames

```bash
python3 ~/.claude/skills/aprender-video/scripts/extract_frames.py \
  /tmp/aprender-video/video.mp4 \
  /tmp/aprender-video/timestamps_to_extract.json \
  --resolution 640x480
```

Output: `/tmp/aprender-video/frames/` con `frame_0001.jpg`, etc.

### FASE 5 — Generar outline

Lee el transcript + mirá los frames extraídos (con Read tool en los .jpg).

Armá un outline estructurado para el usuario:

```
## Outline: [TÍTULO DEL VIDEO]
Duración: X min | Plataforma: Y | Idioma: Z

### Secciones:
1. [00:00 - 02:30] Introducción — presenta el tema de...
2. [02:31 - 12:00] Setup del indicador — muestra cómo configurar... (4 frames)
3. [12:01 - 25:00] Backtest en vivo — ejecuta trades en... (8 frames)
4. [25:01 - 30:00] Conclusiones — resume los puntos clave...

¿En cuál querés profundizar? ¿O querés un resumen completo?
```

### FASE 6 — Deep dive (según lo que pida el usuario)

Según el pedido:

| Pedido | Qué hacer |
|--------|-----------|
| "resumime" | Resumen ejecutivo con puntos clave y timestamps |
| "haceme un mini-curso" | Paso a paso con frames, explicaciones simples, ejemplos |
| "flashcards" | Conceptos clave en formato pregunta/respuesta |
| "qué dijo sobre X" | Buscar en transcript y responder con contexto |
| "profundizá en sección N" | Re-extraer frames densos (cada 15-30s) de esa sección, análisis detallado |
| "transcribime todo a español" | Traducción completa del video al español |
| "haceme un HTML" | Página web interactiva con timeline, texto y frames embebidos |
| "convertí esto en código Python" | Código funcional basado en lo que se explica (ej: estrategia de trading) |

### FASE 7 — Guardar

Guardar resultado en el proyecto actual:
```
workspace/video_[nombre_sanitizado]_[YYYY-MM-DD].md
```

Con la timeline completa: secciones, texto, frames referenciados, resumen.

---

## FLUJO RÁPIDO (videos < 5 min)

Para videos cortos de X, Instagram, TikTok:

1. Descargar
2. Transcribir local (siempre, es rápido)
3. NO hacer outline ni pedir secciones
4. Ir directo: leer transcript, mirar 3-5 frames clave, resumir
5. Responder al toque

---

## NOTAS TÉCNICAS

- **OOM en mlx-whisper**: archivos >1GB pueden crashear. El script local splitea automáticamente en chunks de 20 min.
- **Cookies para X/IG**: el script de descarga intenta usar cookies de Firefox. Si falla, decirle al usuario que abra el video en Firefox primero.
- **Groq API key**: debe estar en `GROQ_API_KEY` env var. Si no está configurada y el video es largo, usar local con split.
- **Resolución de frames**: 640x480 (~410 tokens c/u) para overview. Si el usuario pide deep dive, re-extraer a 1280x720.
- **Idioma**: Whisper detecta idioma automáticamente. Funciona bien con inglés, español, chino, y 95+ idiomas más.
