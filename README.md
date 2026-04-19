# claude-mira-cualquier-video

**Hacé que Claude Code vea videos de YouTube por vos.**

Le pegás un link de YouTube (o TikTok, Instagram, X, Twitch, y 1500+ sitios más), y Claude te lo resume, te arma un mini-curso, te saca flashcards, o lo que le pidas.

No mira el video como un humano — lo escucha. Pero es más inteligente que eso: detecta cuándo el que habla dice cosas como *"miren esto"*, *"as you can see"*, *"este gráfico"* — y justo ahí saca una captura del video. Así entiende también la parte visual, sin tener que mirar el video entero frame por frame.

---

## Ejemplo de uso

Después de instalarla, abrís Claude Code y le decís cosas como:

```
mirá este video https://youtube.com/watch?v=...
```

```
aprendé de este video y armame un mini-curso
https://youtu.be/...
```

```
transcribí este video de Instagram y resumime
https://instagram.com/reel/...
```

```
qué dice este video sobre X
https://...
```

Claude se encarga del resto: descarga, transcribe, detecta los momentos importantes, saca capturas, y te arma un resumen con imágenes.

---

## Cómo la instalás (5 minutos)

### 1. Instalás la skill en Claude Code

**Opción A — con un solo comando (recomendada):**

```bash
npx skills add whoismodder/claude-mira-cualquier-video -a claude-code -g
```

Eso es todo. El comando usa el [CLI de skills.sh](https://skills.sh/) para descargar e instalar la skill en `~/.claude/skills/` automáticamente.

**Opción B — clonando el repo a mano:**

```bash
git clone https://github.com/whoismodder/claude-mira-cualquier-video.git /tmp/claude-video-tmp
mv /tmp/claude-video-tmp/skills/aprender-video ~/.claude/skills/
rm -rf /tmp/claude-video-tmp
```

### 2. Instalás las herramientas que necesita

No te preocupes si no sabés qué elegir — **apenas abras Claude Code y uses la skill, Claude te va a detectar el sistema operativo y te va a decir el comando exacto que tenés que correr vos.**

Igual, si querés adelantarte:

**Mac con chip Apple (M1, M2, M3, M4):**
```bash
brew install yt-dlp ffmpeg python3
pip3 install mlx-whisper
```

**Mac con chip Intel:**
```bash
brew install yt-dlp ffmpeg python3
pip3 install openai-whisper
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update && sudo apt install -y ffmpeg python3-pip
pip3 install yt-dlp openai-whisper
```

**Windows:**
Windows puro no soporta bien los scripts bash de la skill. Instalá **WSL2** (es Linux adentro de Windows, gratis y oficial de Microsoft) y después seguí los pasos de Linux:
```powershell
wsl --install
```
Cuando reinicies, abrís Ubuntu desde el menú de inicio y ahí corrés los comandos de Linux.

### 3. (Opcional pero recomendado) Groq API para videos largos

Para videos de más de 30 minutos conviene usar Groq (es rapidísimo y cuesta como 4 centavos por hora de video).

1. Entrás a https://console.groq.com y creás una API key gratis.
2. La guardás en tu shell:

```bash
echo 'export GROQ_API_KEY="tu-api-key-aca"' >> ~/.zshrc
source ~/.zshrc
```

Si no hacés este paso, funciona igual pero usando tu compu para transcribir (más lento en videos largos).

### 4. Listo

Abrís Claude Code y probás:

```
/aprender-video
```

O directamente:

```
mirá este video https://www.youtube.com/watch?v=dQw4w9WgXcQ
```

---

## Qué podés pedirle después

Una vez que Claude procesó el video, le podés pedir cualquier cosa:

| Le decís… | Y te arma… |
|-----------|------------|
| "resumime" | Resumen ejecutivo con los puntos clave y timestamps |
| "haceme un mini-curso" | Paso a paso con imágenes, explicaciones simples, ejemplos |
| "flashcards" | Preguntas y respuestas para estudiar |
| "qué dijo sobre X" | Busca en el transcript y te responde |
| "profundizá en la sección 3" | Extrae más capturas de esa parte y te lo explica en detalle |
| "transcribime todo a español" | Traducción completa del video al español |
| "haceme un HTML con timeline" | Página web interactiva con texto, timestamps y frames embebidos |
| "convertí este video en código Python de trading" | Código funcional basado en lo que se explica (estrategia, indicador, bot, etc.) |

---

## Cómo funciona por adentro (para curiosos)

1. **Descarga** el video con `yt-dlp` (funciona con 1500+ plataformas).
2. **Transcribe** el audio con Whisper (local en tu Mac, o Groq si es largo).
3. **Lee el transcript** y detecta frases deícticas en español, inglés o chino: *"miren esto"*, *"this chart shows"*, *"可以看到"*, etc.
4. **Extrae capturas (frames)** del video solo en esos momentos, no a intervalos ciegos.
5. **Arma una timeline** con texto + imágenes intercaladas.
6. **Te pregunta** qué querés hacer con eso: resumen, curso, deep dive.

La clave es el paso 3-4: en vez de sacar 200 capturas ciegas cada 30 segundos, saca 20-50 capturas con propósito, solo donde el que habla está mostrando algo importante.

---

## Plataformas soportadas

Cualquiera que soporte yt-dlp, entre otras:

- YouTube
- X / Twitter
- Instagram (Reels, posts)
- TikTok
- Twitch (VODs y clips)
- Vimeo
- Facebook
- LinkedIn
- Reddit
- Y [muchas más](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md)

---

## Preguntas frecuentes

**¿Sirve para videos en otros idiomas?**
Sí. Whisper detecta 95+ idiomas automáticamente. Funciona muy bien con español, inglés, portugués, chino, francés, alemán.

**¿Tiene que estar subtitulado el video?**
No. Si el video tiene subtítulos los usa (más rápido), y si no los tiene, los genera con Whisper.

**¿Cuánto tarda?**
- Videos cortos (< 5 min): 30 segundos a 1 minuto.
- Videos medianos (5-30 min): 2 a 5 minutos.
- Videos largos (1 hora+): 3 a 10 minutos con Groq, o más sin Groq.

**¿Cuánto cuesta?**
Gratis si usás solo tu compu. Con Groq API, aproximadamente **$0.04 por hora de video transcrito** (4 centavos de dólar).

**¿Guarda algo en la nube?**
No. Todo se procesa localmente. Solo el audio va a Groq si usás esa opción, y Groq no guarda nada tampoco.

---

## Troubleshooting

**"command not found: yt-dlp"** → no instalaste las dependencias. Mirá el paso 2.

**"no module named mlx_whisper"** → solo funciona en Mac con chip Apple Silicon (M1/M2/M3/M4). Si estás en Mac Intel, Linux o WSL, instalá en su lugar: `pip3 install openai-whisper`.

**Estoy en Windows y no funciona nada** → los scripts son bash. Instalá WSL2 (mirá el paso 2 de instalación).

**No descarga videos de Instagram/X** → abrí el video en Firefox primero (para que queden tus cookies). El script las usa automáticamente.

**Videos muy largos crashean** → configurá `GROQ_API_KEY` (paso 3 de instalación), es mucho más estable para videos de hora+.

---

## Licencia

MIT. Usá, modificá, compartí.
