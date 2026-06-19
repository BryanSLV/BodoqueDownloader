# BodoqueDownloader
Downloader para vídeos de youtube, tiktok, X y 1000+, basado en yt-dlp. Programa experimental utilizado para proyectos en los que necesites cambiar rápido la ubicación de descarga.
# 🎬 Descargador de Videos — Guía completa

App de escritorio para Windows que descarga videos y audio de YouTube,
TikTok, X/Twitter, Instagram, Facebook, Vimeo y más de 1000 plataformas.

---

## 📁 Estructura del proyecto

```
videodl/
├── app.py        ← Código de la aplicación
├── build.py      ← Script para compilar el .exe
├── README.md
└── bin/
    └── ffmpeg.exe  ← Debes colocarlo tú (ver paso 2)
```

---

## 🛠️ Cómo compilar el .exe

### Requisitos previos

- **Windows 10/11**
- **Python 3.10 o superior** → https://www.python.org/downloads/
  - Durante la instalación marca ✅ "Add Python to PATH"

---

### Paso 1 — Descargar el código

Guarda los archivos `app.py` y `build.py` en una carpeta llamada `videodl`.

---

### Paso 2 — Descargar ffmpeg

ffmpeg es el motor que une video y audio, y convierte a MP3.

1. Ve a: https://www.gyan.dev/ffmpeg/builds/
2. Descarga **"ffmpeg-release-essentials.zip"**
3. Descomprime el zip
4. Dentro encontrarás una carpeta `bin/` con `ffmpeg.exe`
5. Copia **solo** `ffmpeg.exe` a la carpeta `videodl/bin/`

La estructura debe quedar así:
```
videodl/
├── app.py
├── build.py
└── bin/
    └── ffmpeg.exe   ✅
```

---

### Paso 3 — Compilar

Abre una terminal (cmd o PowerShell) en la carpeta `videodl` y ejecuta:

```cmd
python build.py
```

El script automáticamente:
- Instala todas las dependencias (customtkinter, yt-dlp, pyinstaller...)
- Empaqueta todo en un solo `.exe`
- El resultado queda en `videodl/dist/DescargadorVideos.exe`

⏱️ La primera compilación tarda ~2-5 minutos.

---

### Paso 4 — Distribuir

El archivo `dist/DescargadorVideos.exe` es completamente autónomo:

- ✅ No requiere instalar Python
- ✅ No requiere instalar ffmpeg
- ✅ No requiere instalar ninguna librería
- ✅ El usuario solo hace **doble clic** y funciona

Tamaño esperado del .exe: entre **60 y 90 MB**
(incluye Python, yt-dlp, ffmpeg y la interfaz gráfica)

---

## 🖥️ Uso de la aplicación

1. Pega la URL del video en el campo superior
2. Haz clic en **"Vista previa"** para ver el título y miniatura (opcional)
3. Elige **Video completo** o **Solo audio (MP3)**
4. Si eliges video, selecciona la calidad deseada
5. Elige la carpeta donde se guardarán los archivos
6. Haz clic en **"⬇ Descargar"**

---

## ❓ Problemas comunes

### La app se abre y se cierra inmediatamente
→ Haz clic derecho en el .exe → "Ejecutar como administrador"

### Error "No se puede verificar el editor"
→ Windows SmartScreen puede bloquear apps nuevas.
→ Haz clic en "Más información" → "Ejecutar de todas formas"

### Instagram o Facebook no descarga
→ Estas plataformas requieren sesión iniciada para algunos videos.
→ Funciona bien con videos públicos.

### Video descargado sin sonido
→ Asegúrate de que `ffmpeg.exe` se incluyó correctamente en `bin/`
→ Vuelve a compilar con `python build.py`

---

