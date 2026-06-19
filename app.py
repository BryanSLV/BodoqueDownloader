import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import threading
import os
import sys
import urllib.request
import zipfile as zf
import logging
import traceback
import subprocess
import json
import multiprocessing
from io import BytesIO

import yt_dlp
from PIL import Image

# ── Tema oscuro ──────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# ── Versión ───────────────────────────────────────────────────
VERSION = "1.0.2"

# ── Colores ───────────────────────────────────────────────────
BG       = "#0f0f11"
CARD_BG  = "#131317"  # muy sutil, casi transparente
SURFACE  = "#18181c"
SURFACE2 = "#222228"
BORDER   = "#2e2e38"
ACCENT   = "#7c6af7"
MUTED    = "#888799"
SUCCESS  = "#34d399"
ERROR    = "#f87171"
TEXT     = "#f0eeff"

# ── Carpeta permanente de la app ──────────────────────────────
APP_DIR    = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "BodoqueDownloader")

# ── Log (se guarda en AppData\DescargadorVideos\fetchr.log) ──
os.makedirs(APP_DIR, exist_ok=True)
LOG_FILE = os.path.join(APP_DIR, "bodoque.log")
logging.basicConfig(
    filename=LOG_FILE,
    level=logging.DEBUG,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    encoding="utf-8",
)
log = logging.getLogger("bodoque")

def log_exception(exc_type, exc_value, exc_tb):
    """Captura cualquier excepción no manejada y la escribe en el log."""
    log.critical("Excepción no manejada:\n" + "".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    sys.__excepthook__(exc_type, exc_value, exc_tb)

sys.excepthook = log_exception
log.info("=== Bodoque Downloader iniciando ===")
FFMPEG_DIR = os.path.join(APP_DIR, "bin")
FFMPEG_EXE = os.path.join(FFMPEG_DIR, "ffmpeg.exe")

FFMPEG_URL = (
    "https://github.com/GyanD/codexffmpeg/releases/download/7.1.1/"
    "ffmpeg-7.1.1-essentials_build.zip"
)


def ffmpeg_path():
    """Devuelve la ruta a ffmpeg instalado en AppData."""
    return FFMPEG_EXE


def ffmpeg_is_installed():
    return os.path.exists(FFMPEG_EXE)


def install_ffmpeg(progress_cb=None):
    """
    Descarga ffmpeg desde GitHub y lo instala en AppData.
    progress_cb(msg: str) se llama con actualizaciones de estado.
    """
    import ssl

    os.makedirs(FFMPEG_DIR, exist_ok=True)

    def report(msg):
        if progress_cb:
            progress_cb(msg)

    report("Descargando ffmpeg…")
    log.info(f"Descargando ffmpeg desde: {FFMPEG_URL}")

    # Contexto SSL que tolera certificados no verificables
    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode    = ssl.CERT_NONE

    # Descarga con progreso — primer intento normal, fallback sin SSL
    chunks = []
    try:
        log.info("Intentando descarga con SSL normal...")
        req = urllib.request.urlopen(FFMPEG_URL, timeout=60)
        log.info("Descarga SSL normal OK")
    except Exception as ssl_err:
        log.warning(f"SSL normal falló: {ssl_err} — reintentando sin verificación")
        req = urllib.request.urlopen(FFMPEG_URL, timeout=60, context=ssl_ctx)
        log.info("Descarga sin SSL OK")

    total = int(req.headers.get("Content-Length", 0))
    log.info(f"Tamaño del archivo: {total / 1024 / 1024:.1f} MB")
    downloaded = 0
    while True:
        chunk = req.read(65536)
        if not chunk:
            break
        chunks.append(chunk)
        downloaded += len(chunk)
        if total:
            pct = int(downloaded / total * 100)
            report(f"Descargando ffmpeg… {pct}%")

    log.info("Descarga completa, extrayendo ffmpeg.exe...")
    report("Extrayendo ffmpeg…")
    data = b"".join(chunks)
    with zf.ZipFile(BytesIO(data)) as zipf:
        for name in zipf.namelist():
            if name.endswith("ffmpeg.exe"):
                with zipf.open(name) as src, open(FFMPEG_EXE, "wb") as dst:
                    dst.write(src.read())
                log.info(f"ffmpeg.exe extraído en: {FFMPEG_EXE}")
                break

    report("ffmpeg instalado correctamente ✅")
    log.info("ffmpeg instalado correctamente")




def update_ytdlp(progress_cb=None):
    """
    Actualiza yt-dlp descargando el wheel directamente desde PyPI.
    Deshabilitado temporalmente para evitar el loop de relanzamiento.
    """
    log.info("update_ytdlp: deshabilitado temporalmente")
    return

    import ssl, zipfile as zf

    def report(msg):
        if progress_cb:
            progress_cb(msg)
        log.info(f"update_ytdlp: {msg}")

    try:
        report("Buscando actualizaciones de yt-dlp…")

        current = yt_dlp.version.__version__
        log.info(f"yt-dlp actual: {current}")

        # Consultar última versión en PyPI
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode    = ssl.CERT_NONE

        def fetch(url):
            try:
                return urllib.request.urlopen(url, timeout=10).read()
            except Exception:
                return urllib.request.urlopen(url, timeout=10, context=ssl_ctx).read()

        data   = json.loads(fetch("https://pypi.org/pypi/yt-dlp/json").decode())
        latest = data["info"]["version"]
        log.info(f"yt-dlp más reciente: {latest}")

        if latest == current:
            report(f"yt-dlp ya está actualizado ({current})")
            return

        report(f"Actualizando yt-dlp {current} → {latest}…")

        # Buscar el wheel universal (.whl) para la versión más reciente
        wheel_url = None
        for file_info in data["releases"].get(latest, []):
            fname = file_info["filename"]
            if fname.endswith(".whl") and "py3" in fname:
                wheel_url = file_info["url"]
                break

        if not wheel_url:
            log.warning("No se encontró wheel para la versión más reciente")
            report("Actualización omitida (no se encontró paquete)")
            return

        log.info(f"Descargando wheel: {wheel_url}")
        wheel_data = fetch(wheel_url)

        # Un .whl es un zip — extraer directamente en ytdlp_pkg
        pkg_dir = os.path.join(APP_DIR, "ytdlp_pkg")
        os.makedirs(pkg_dir, exist_ok=True)

        with zf.ZipFile(BytesIO(wheel_data)) as z:
            z.extractall(pkg_dir)

        log.info(f"yt-dlp extraído en: {pkg_dir}")

        # Priorizar la versión nueva en el path
        if pkg_dir not in sys.path:
            sys.path.insert(0, pkg_dir)

        # Recargar módulo
        import importlib
        import yt_dlp as _ydlp
        importlib.reload(_ydlp)

        report(f"yt-dlp actualizado a {latest} ✅")
        log.info(f"yt-dlp actualizado correctamente a {latest}")

    except Exception as e:
        log.warning(f"No se pudo actualizar yt-dlp: {e}")
        report("Actualización omitida (sin conexión)")

# ══════════════════════════════════════════════════════════════
class UpdateCheckScreen(ctk.CTkToplevel):
    """Pantalla de verificación de actualizaciones de yt-dlp."""

    def __init__(self, on_done):
        super().__init__()
        self.on_done = on_done
        self.title("Buscando actualizaciones")
        self.geometry("420x220")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.grab_set()

        ctk.CTkLabel(self, text="🔄", font=("Segoe UI", 28), text_color=ACCENT).pack(pady=(20, 4))
        ctk.CTkLabel(self, text="Buscando actualizaciones",
                     font=("Segoe UI", 14, "bold"), text_color=TEXT).pack()
        ctk.CTkLabel(self,
                     text="Verificando versión de yt-dlp…",
                     font=("Segoe UI", 10), text_color=MUTED).pack(pady=(6, 16))

        self.status_lbl = ctk.CTkLabel(self, text="",
                                        font=("Segoe UI", 10), text_color=TEXT)
        self.status_lbl.pack()

        self.bar = ctk.CTkProgressBar(self, width=320, height=6, corner_radius=3,
                                       progress_color=ACCENT, fg_color=SURFACE2)
        self.bar.set(0)
        self.bar.pack(pady=(10, 0))
        self.bar.configure(mode="indeterminate")
        self.bar.start()

        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        try:
            log.info("UpdateCheckScreen: verificando actualización de yt-dlp")
            
            # Obtener versión actual
            current = yt_dlp.version.__version__
            self.after(0, lambda: self.status_lbl.configure(text=f"Versión actual: {current}"))
            
            # Consultar última versión en PyPI
            import ssl
            ssl_ctx = ssl.create_default_context()
            ssl_ctx.check_hostname = False
            ssl_ctx.verify_mode = ssl.CERT_NONE
            
            def fetch(url):
                try:
                    return urllib.request.urlopen(url, timeout=10).read()
                except Exception:
                    return urllib.request.urlopen(url, timeout=10, context=ssl_ctx).read()
            
            data = json.loads(fetch("https://pypi.org/pypi/yt-dlp/json").decode())
            latest = data["info"]["version"]
            
            log.info(f"UpdateCheckScreen: última versión en PyPI: {latest}")
            
            if latest == current:
                self.after(0, lambda: self.status_lbl.configure(text="yt-dlp ya está actualizado ✓"))
                self.after(800, self._done)
                return
            
            # Hay actualización disponible
            log.info(f"UpdateCheckScreen: descargando yt-dlp {latest}")
            self.after(0, lambda: self.status_lbl.configure(text=f"Descargando {latest}…"))
            
            # Buscar el wheel
            wheel_url = None
            for file_info in data["releases"].get(latest, []):
                fname = file_info["filename"]
                if fname.endswith(".whl") and "py3" in fname:
                    wheel_url = file_info["url"]
                    break
            
            if not wheel_url:
                log.warning("UpdateCheckScreen: no se encontró wheel")
                self.after(0, lambda: self.status_lbl.configure(text="No se encontró paquete"))
                self.after(1200, self._done)
                return
            
            # Descargar y extraer
            wheel_data = fetch(wheel_url)
            pkg_dir = os.path.join(APP_DIR, "ytdlp_pkg")
            os.makedirs(pkg_dir, exist_ok=True)
            
            with zf.ZipFile(BytesIO(wheel_data)) as z:
                z.extractall(pkg_dir)
            
            log.info(f"UpdateCheckScreen: yt-dlp actualizado a {latest}")
            self.after(0, lambda: self.status_lbl.configure(text=f"Actualizado a {latest} ✓"))
            self.after(800, self._done)
            
        except Exception as e:
            log.warning(f"UpdateCheckScreen: error en actualización: {e}")
            self.after(0, lambda: self.status_lbl.configure(
                text=f"No se pudo actualizar (sin conexión)",
                text_color=MUTED
            ))
            self.after(1200, self._done)

    def _done(self):
        self.bar.stop()
        self.destroy()
        self.on_done()

# ══════════════════════════════════════════════════════════════
class SetupScreen(ctk.CTkToplevel):
    """Pantalla de primer arranque: descarga e instala ffmpeg."""

    def __init__(self, on_done):
        super().__init__()
        self.on_done = on_done
        self.title("Configuración inicial")
        self.geometry("460x280")
        self.resizable(False, False)
        self.configure(fg_color=BG)
        self.grab_set()

        ctk.CTkLabel(self, text="▶", font=("Segoe UI", 32), text_color=ACCENT).pack(pady=(28, 4))
        ctk.CTkLabel(self, text="Configuración inicial",
                     font=("Segoe UI", 16, "bold"), text_color=TEXT).pack()
        ctk.CTkLabel(self,
                     text="Descargando ffmpeg (necesario para convertir audio/video).\nEsto solo ocurre una vez.",
                     font=("Segoe UI", 11), text_color=MUTED, justify="center").pack(pady=(6, 16))

        self.status_lbl = ctk.CTkLabel(self, text="Iniciando…",
                                        font=("Segoe UI", 11), text_color=TEXT)
        self.status_lbl.pack()

        self.bar = ctk.CTkProgressBar(self, width=360, height=8, corner_radius=4,
                                       progress_color=ACCENT, fg_color=SURFACE2)
        self.bar.set(0)
        self.bar.pack(pady=(10, 0))
        self.bar.configure(mode="indeterminate")
        self.bar.start()

        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        log.info("SetupScreen: iniciando instalación de ffmpeg")
        try:
            install_ffmpeg(progress_cb=lambda m: self.after(0, self.status_lbl.configure, {"text": m}))
            update_ytdlp(progress_cb=lambda m: self.after(0, self.status_lbl.configure, {"text": m}))
            self.after(0, self._done)
        except Exception as e:
            log.error(f"SetupScreen: error al instalar ffmpeg: {e}", exc_info=True)
            self.after(0, self._error, str(e))

    def _done(self):
        self.bar.stop()
        self.bar.configure(mode="determinate")
        self.bar.set(1)
        self.status_lbl.configure(text="¡Listo! Abriendo la aplicación…", text_color=SUCCESS)
        self.after(1200, lambda: (self.destroy(), self.on_done()))

    def _error(self, msg):
        self.bar.stop()
        self.status_lbl.configure(
            text=f"Error al descargar ffmpeg:\n{msg[:100]}\n\nVerifica tu conexión a internet.\nLog: {LOG_FILE}",
            text_color=ERROR
        )


# ══════════════════════════════════════════════════════════════
class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        log.info("App.__init__: construyendo ventana principal")
        self.title(f"Bodoque Downloader v{VERSION}")
        self.geometry("680x780")
        self.minsize(600, 700)
        self.configure(fg_color=BG)

        # Icono de la ventana (barra de título y miniatura de Windows)
        try:
            base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            ico  = os.path.join(base, "icon.ico")
            if os.path.exists(ico):
                self.iconbitmap(ico)
                log.info(f"Icono cargado: {ico}")
            else:
                log.warning(f"Icono no encontrado en: {ico}")
        except Exception as e:
            log.warning(f"No se pudo cargar el icono: {e}")

        self._mode    = "video"   # "video" | "audio"
        self._quality = "best"
        self._job_running = False
        self._thumb_img   = None

        self._build_ui()

        # Si ffmpeg no está instalado, mostrar pantalla de setup
        if not ffmpeg_is_installed():
            self.withdraw()   # ocultar ventana principal hasta que esté listo
            self.after(200, self._run_setup)
        else:
            # ffmpeg ya instalado: mostrar pantalla de actualización de yt-dlp
            self.withdraw()
            self.after(200, self._run_update_check)

    def _run_setup(self):
        SetupScreen(on_done=lambda: (self.deiconify(), self._run_update_check()))

    def _run_update_check(self):
        """Mostrar pantalla de actualización de yt-dlp."""
        UpdateCheckScreen(on_done=lambda: self.deiconify())

    def _silent_update(self):
        """Actualiza yt-dlp en segundo plano sin molestar al usuario."""
        update_ytdlp()

    # ── Construcción de la UI ─────────────────────────────────
    def _build_ui(self):
        # Grid de la ventana raíz: una sola fila con el scrollframe
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Scrollable main frame
        self.main = ctk.CTkScrollableFrame(self, fg_color=BG,
                                            scrollbar_button_color=SURFACE2)
        self.main.grid(row=0, column=0, sticky="nsew")

        self._header()
        self._url_card()
        self._options_card()
        self._folder_card()
        self._download_btn()
        self._progress_section()
        self._history_section()
        self._footer()

        # Colocar la imagen de fondo con place() directamente sobre la ventana
        self.after(200, self._place_bg_image)

    def _place_bg_image(self):
        """
        Coloca img.png en la esquina inferior izquierda de la ventana raíz
        con place(), detrás de todos los widgets.
        """
        try:
            base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            img_path = os.path.join(base, "img.png")
            if not os.path.exists(img_path):
                log.warning(f"img.png no encontrado en: {img_path}")
                return

            log.info(f"Cargando img.png desde: {img_path}")
            pil_img = Image.open(img_path).convert("RGBA")
            log.info(f"Imagen cargada: {pil_img.size}")

            display_size = 280
            pil_img = pil_img.resize((display_size, display_size), Image.LANCZOS)

            # Aplicar transparencia real al 25% vía canal alfa
            alpha = pil_img.split()[3]
            alpha = alpha.point(lambda p: int(p * 0.25))
            pil_img.putalpha(alpha)

            from PIL import ImageTk
            self._bg_photo = ImageTk.PhotoImage(pil_img)

            # Crear label en la ventana raíz con place()
            img_label = tk.Label(self, image=self._bg_photo, bg=BG, bd=0, highlightthickness=0)
            img_label.place(relx=0.0, rely=1.0, anchor="sw")
            img_label.lower()  # mandar atrás

            log.info("Imagen de fondo colocada con place()")
        except Exception as e:
            log.warning(f"No se pudo cargar img.png: {e}", exc_info=True)

    def _on_resize(self, event):
        pass

    def _header(self):
        f = ctk.CTkFrame(self.main, fg_color="transparent")
        f.pack(pady=(28, 8), padx=24)

        ctk.CTkLabel(f, text="▶", font=("Segoe UI", 28), text_color=ACCENT).pack()
        ctk.CTkLabel(f, text="Descargador de Videos",
                     font=("Segoe UI", 22, "bold"), text_color=TEXT).pack(pady=(4, 2))
        ctk.CTkLabel(f, text="YouTube · TikTok · X · Instagram · Facebook · Vimeo · +1000 más",
                     font=("Segoe UI", 11), text_color=MUTED).pack()

    def _card(self, label_text):
        """Crea una card con título y devuelve el frame interior."""
        outer = ctk.CTkFrame(self.main, fg_color=CARD_BG,
                              corner_radius=14, border_width=1, border_color=BORDER)
        outer.pack(fill="x", padx=20, pady=6)

        ctk.CTkLabel(outer, text=label_text,
                     font=("Segoe UI", 10, "bold"), text_color=MUTED).pack(anchor="w", padx=16, pady=(12, 4))
        inner = ctk.CTkFrame(outer, fg_color="transparent")
        inner.pack(fill="x", padx=12, pady=(0, 14))
        return inner

    # ── URL card ──────────────────────────────────────────────
    def _url_card(self):
        f = self._card("🔗  URL DEL VIDEO")

        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)

        self.url_entry = ctk.CTkEntry(
            row, placeholder_text="Pega aquí el enlace del video...",
            height=40, font=("Segoe UI", 13),
            fg_color=SURFACE2, border_color=BORDER, text_color=TEXT,
            corner_radius=10
        )
        self.url_entry.grid(row=0, column=0, sticky="ew", padx=(4, 8))
        self.url_entry.bind("<Return>", lambda e: self._fetch_info())

        self.info_btn = ctk.CTkButton(
            row, text="Vista previa", width=110, height=40,
            font=("Segoe UI", 12, "bold"),
            fg_color=SURFACE2, border_width=1, border_color=BORDER,
            hover_color=SURFACE, text_color=TEXT,
            corner_radius=10, command=self._fetch_info
        )
        self.info_btn.grid(row=0, column=1, padx=(0, 4))

        # Preview frame (oculto por defecto)
        self.preview_frame = ctk.CTkFrame(f, fg_color=SURFACE2,
                                           corner_radius=10, border_width=1, border_color=BORDER)

        self.thumb_label  = ctk.CTkLabel(self.preview_frame, text="", width=128, height=76)
        self.thumb_label.pack(side="left", padx=(10, 8), pady=10)

        info_col = ctk.CTkFrame(self.preview_frame, fg_color="transparent")
        info_col.pack(side="left", fill="both", expand=True, pady=10, padx=(0, 10))

        self.prev_title = ctk.CTkLabel(info_col, text="", font=("Segoe UI", 12, "bold"),
                                        text_color=TEXT, anchor="w", wraplength=360)
        self.prev_title.pack(anchor="w")
        self.prev_meta = ctk.CTkLabel(info_col, text="", font=("Segoe UI", 11),
                                       text_color=MUTED, anchor="w")
        self.prev_meta.pack(anchor="w", pady=(2, 0))
        self.prev_badge = ctk.CTkLabel(info_col, text="", font=("Segoe UI", 10, "bold"),
                                        text_color=ACCENT, anchor="w")
        self.prev_badge.pack(anchor="w", pady=(4, 0))

        # Mensaje de error inline
        self.url_error = ctk.CTkLabel(f, text="", font=("Segoe UI", 11),
                                       text_color=ERROR, anchor="w")
        self.url_error.pack(anchor="w", padx=4, pady=(4, 0))

    # ── Opciones card ─────────────────────────────────────────
    def _options_card(self):
        f = self._card("⚙️  OPCIONES DE DESCARGA")

        # Modo
        mode_row = ctk.CTkFrame(f, fg_color="transparent")
        mode_row.pack(fill="x", pady=(0, 10))
        mode_row.columnconfigure((0, 1, 2), weight=1)

        self.btn_video = ctk.CTkButton(
            mode_row, text="🎬  Video+Audio", height=44,
            font=("Segoe UI", 12, "bold"),
            fg_color=ACCENT, hover_color="#6557d4", text_color="#fff",
            corner_radius=10, command=lambda: self._set_mode("video")
        )
        self.btn_video.grid(row=0, column=0, sticky="ew", padx=(4, 4))

        self.btn_videoonly = ctk.CTkButton(
            mode_row, text="🎞  Solo video", height=44,
            font=("Segoe UI", 12, "bold"),
            fg_color=SURFACE2, hover_color=SURFACE, text_color=TEXT,
            border_width=1, border_color=BORDER,
            corner_radius=10, command=lambda: self._set_mode("videoonly")
        )
        self.btn_videoonly.grid(row=0, column=1, sticky="ew", padx=(4, 4))

        self.btn_audio = ctk.CTkButton(
            mode_row, text="🎵  Solo audio (MP3)", height=44,
            font=("Segoe UI", 12, "bold"),
            fg_color=SURFACE2, hover_color=SURFACE, text_color=TEXT,
            border_width=1, border_color=BORDER,
            corner_radius=10, command=lambda: self._set_mode("audio")
        )
        self.btn_audio.grid(row=0, column=2, sticky="ew", padx=(4, 4))

        # Calidad
        self.quality_frame = ctk.CTkFrame(f, fg_color="transparent")
        self.quality_frame.pack(fill="x")

        ctk.CTkLabel(self.quality_frame, text="CALIDAD",
                     font=("Segoe UI", 9, "bold"), text_color=MUTED).pack(anchor="w", pady=(0, 6))

        q_row = ctk.CTkFrame(self.quality_frame, fg_color="transparent")
        q_row.pack(fill="x")

        self._quality_btns = {}
        qualities = [("Mejor", "best"), ("1080p", "1080p"),
                     ("720p", "720p"), ("480p", "480p"), ("360p", "360p")]
        for label, val in qualities:
            b = ctk.CTkButton(
                q_row, text=label, width=80, height=32,
                font=("Segoe UI", 11),
                fg_color=ACCENT if val == "best" else SURFACE2,
                hover_color="#6557d4" if val == "best" else SURFACE,
                text_color="#fff" if val == "best" else TEXT,
                border_width=0 if val == "best" else 1,
                border_color=BORDER,
                corner_radius=8,
                command=lambda v=val: self._set_quality(v)
            )
            b.pack(side="left", padx=3)
            self._quality_btns[val] = b

    # ── Carpeta card ──────────────────────────────────────────
    def _folder_card(self):
        f = self._card("📁  CARPETA DE DESTINO")

        row = ctk.CTkFrame(f, fg_color="transparent")
        row.pack(fill="x")
        row.columnconfigure(0, weight=1)

        default_dir = os.path.join(os.path.expanduser("~"), "Descargas")
        os.makedirs(default_dir, exist_ok=True)

        self.dir_entry = ctk.CTkEntry(
            row, placeholder_text="Ruta de destino...",
            height=40, font=("Segoe UI", 12),
            fg_color=SURFACE2, border_color=BORDER, text_color=TEXT,
            corner_radius=10
        )
        self.dir_entry.insert(0, default_dir)
        self.dir_entry.grid(row=0, column=0, sticky="ew", padx=(4, 8))

        ctk.CTkButton(
            row, text="Explorar", width=90, height=40,
            font=("Segoe UI", 12),
            fg_color=SURFACE2, border_width=1, border_color=BORDER,
            hover_color=SURFACE, text_color=TEXT, corner_radius=10,
            command=self._pick_folder
        ).grid(row=0, column=1, padx=(0, 4))

    # ── Botón principal ───────────────────────────────────────
    def _download_btn(self):
        self.dl_btn = ctk.CTkButton(
            self.main, text="⬇  Descargar", height=52,
            font=("Segoe UI", 14, "bold"),
            fg_color=ACCENT, hover_color="#6557d4", text_color="#fff",
            corner_radius=12, command=self._start_download
        )
        self.dl_btn.pack(fill="x", padx=20, pady=(10, 4))

    # ── Progreso ──────────────────────────────────────────────
    def _progress_section(self):
        self.progress_outer = ctk.CTkFrame(self.main, fg_color=CARD_BG,
                                            corner_radius=14, border_width=1, border_color=BORDER)

        inner = ctk.CTkFrame(self.progress_outer, fg_color="transparent")
        inner.pack(fill="x", padx=16, pady=12)

        top = ctk.CTkFrame(inner, fg_color="transparent")
        top.pack(fill="x")
        self.progress_label = ctk.CTkLabel(top, text="Descargando...",
                                            font=("Segoe UI", 12), text_color=TEXT, anchor="w")
        self.progress_label.pack(side="left")
        self.progress_pct = ctk.CTkLabel(top, text="0%",
                                          font=("Segoe UI", 12, "bold"), text_color=ACCENT)
        self.progress_pct.pack(side="right")

        self.progress_bar = ctk.CTkProgressBar(inner, height=8, corner_radius=4,
                                                progress_color=ACCENT, fg_color=SURFACE2)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", pady=(6, 4))

        detail_row = ctk.CTkFrame(inner, fg_color="transparent")
        detail_row.pack(fill="x")
        self.lbl_speed = ctk.CTkLabel(detail_row, text="", font=("Segoe UI", 10), text_color=MUTED)
        self.lbl_speed.pack(side="left")
        self.lbl_eta = ctk.CTkLabel(detail_row, text="", font=("Segoe UI", 10), text_color=MUTED)
        self.lbl_eta.pack(side="left", padx=12)
        self.lbl_file = ctk.CTkLabel(detail_row, text="", font=("Segoe UI", 10), text_color=MUTED)
        self.lbl_file.pack(side="left")

    # ── Historial ─────────────────────────────────────────────
    def _history_section(self):
        self.history_outer = ctk.CTkFrame(self.main, fg_color="transparent")
        self._history_label = ctk.CTkLabel(self.history_outer, text="DESCARGAS RECIENTES",
                                            font=("Segoe UI", 9, "bold"), text_color=MUTED)
        self._history_label.pack(anchor="w", padx=4, pady=(4, 6))
        self.history_list = ctk.CTkFrame(self.history_outer, fg_color="transparent")
        self.history_list.pack(fill="x")

    def _footer(self):
        ctk.CTkLabel(self.main,
                     text=f"Bodoque Downloader v{VERSION}  ·  Uso personal únicamente · Respeta los derechos de autor",
                     font=("Segoe UI", 10), text_color=MUTED).pack(pady=(8, 20))

    # ── Lógica: modo y calidad ────────────────────────────────
    def _set_mode(self, mode):
        self._mode = mode
        # Resetear todos a inactivo
        for btn in [self.btn_video, self.btn_videoonly, self.btn_audio]:
            btn.configure(fg_color=SURFACE2, hover_color=SURFACE,
                          border_width=1, text_color=TEXT)
        # Activar el seleccionado
        active = {"video": self.btn_video,
                  "videoonly": self.btn_videoonly,
                  "audio": self.btn_audio}[mode]
        active.configure(fg_color=ACCENT, hover_color="#6557d4",
                         border_width=0, text_color="#fff")
        # Mostrar calidad solo cuando hay video
        if mode in ("video", "videoonly"):
            self.quality_frame.pack(fill="x")
        else:
            self.quality_frame.pack_forget()

    def _set_quality(self, q):
        self._quality = q
        for val, btn in self._quality_btns.items():
            if val == q:
                btn.configure(fg_color=ACCENT, hover_color="#6557d4",
                               border_width=0, text_color="#fff")
            else:
                btn.configure(fg_color=SURFACE2, hover_color=SURFACE,
                               border_width=1, text_color=TEXT)

    # ── Lógica: carpeta ───────────────────────────────────────
    def _pick_folder(self):
        path = filedialog.askdirectory(title="Selecciona carpeta de destino")
        if path:
            self.dir_entry.delete(0, "end")
            self.dir_entry.insert(0, path)

    # ── Lógica: info ─────────────────────────────────────────
    def _fetch_info(self):
        url = self.url_entry.get().strip()
        if not url:
            self._show_url_error("Ingresa una URL válida")
            return

        self.url_error.configure(text="")
        self.info_btn.configure(state="disabled", text="Cargando...")
        self.preview_frame.pack_forget()

        threading.Thread(target=self._info_worker, args=(url,), daemon=True).start()

    def _info_worker(self, url):
        try:
            opts = {"quiet": True, "no_warnings": True, "skip_download": True}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)

            self.after(0, self._show_preview, info)
        except Exception as e:
            self.after(0, self._show_url_error, str(e))
        finally:
            self.after(0, lambda: self.info_btn.configure(state="normal", text="Vista previa"))

    def _show_preview(self, info):
        title    = info.get("title", "Sin título")
        uploader = info.get("uploader", "")
        duration = info.get("duration", 0)
        platform = info.get("extractor_key", "")
        thumb    = info.get("thumbnail", "")

        mins = duration // 60
        secs = duration % 60
        dur_str = f"{mins}:{secs:02d}" if duration else ""
        meta = " · ".join(filter(None, [uploader, dur_str]))

        self.prev_title.configure(text=title)
        self.prev_meta.configure(text=meta)
        self.prev_badge.configure(text=f"  {platform}  ")

        # Miniatura
        self.thumb_label.configure(image=None, text="🎬")
        if thumb:
            threading.Thread(target=self._load_thumb, args=(thumb,), daemon=True).start()

        self.preview_frame.pack(fill="x", pady=(10, 0))

    def _load_thumb(self, url):
        try:
            with urllib.request.urlopen(url, timeout=6) as r:
                data = r.read()
            img = Image.open(BytesIO(data)).resize((128, 72), Image.LANCZOS)
            ctk_img = ctk.CTkImage(img, size=(128, 72))
            self.after(0, lambda: self.thumb_label.configure(image=ctk_img, text=""))
            self._thumb_img = ctk_img
        except Exception:
            pass

    def _show_url_error(self, msg):
        short = msg[:120] + "..." if len(msg) > 120 else msg
        self.url_error.configure(text=f"⚠ {short}")

    # ── Lógica: descarga ──────────────────────────────────────
    def _start_download(self):
        if self._job_running:
            return

        url = self.url_entry.get().strip()
        out = self.dir_entry.get().strip()

        if not url:
            self._show_url_error("Ingresa una URL primero")
            return
        if not out:
            messagebox.showwarning("Carpeta", "Selecciona una carpeta de destino.")
            return

        os.makedirs(out, exist_ok=True)
        self._job_running = True
        self.dl_btn.configure(state="disabled", text="Descargando...")

        self.progress_outer.pack(fill="x", padx=20, pady=(4, 6))
        self.progress_bar.set(0)
        self.progress_pct.configure(text="0%")
        self.progress_label.configure(text="Iniciando...", text_color=TEXT)
        self.lbl_speed.configure(text="")
        self.lbl_eta.configure(text="")
        self.lbl_file.configure(text="")

        threading.Thread(
            target=self._download_worker,
            args=(url, self._mode, self._quality, out),
            daemon=True
        ).start()

    def _download_worker(self, url, mode, quality, out_dir):
        filename_holder = [""]

        def progress_hook(d):
            if d["status"] == "downloading":
                total     = d.get("total_bytes") or d.get("total_bytes_estimate", 0)
                downloaded = d.get("downloaded_bytes", 0)
                pct = int(downloaded / total * 100) if total else 0
                speed = d.get("_speed_str", "")
                eta   = d.get("_eta_str", "")
                fname = os.path.basename(d.get("filename", ""))
                filename_holder[0] = fname
                self.after(0, self._update_progress, pct, speed, eta, fname, "Descargando...")

            elif d["status"] == "finished":
                fname = os.path.basename(d.get("filename", ""))
                filename_holder[0] = fname
                self.after(0, self._update_progress, 99, "", "", fname, "Procesando...")

        outtmpl = os.path.join(out_dir, "%(title)s.%(ext)s")

        ffmpeg = ffmpeg_path()

        if mode == "audio":
            opts = {
                "format": "bestaudio/best",
                "outtmpl": outtmpl,
                "progress_hooks": [progress_hook],
                "ffmpeg_location": ffmpeg,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
                "quiet": True, "no_warnings": True,
            }
        elif mode == "videoonly":
            fmt_map = {
                "best":  "bestvideo[ext=mp4]/bestvideo",
                "1080p": "bestvideo[height<=1080][ext=mp4]/bestvideo[height<=1080]",
                "720p":  "bestvideo[height<=720][ext=mp4]/bestvideo[height<=720]",
                "480p":  "bestvideo[height<=480][ext=mp4]/bestvideo[height<=480]",
                "360p":  "bestvideo[height<=360][ext=mp4]/bestvideo[height<=360]",
            }
            opts = {
                "format": fmt_map.get(quality, fmt_map["best"]),
                "outtmpl": outtmpl,
                "progress_hooks": [progress_hook],
                "ffmpeg_location": ffmpeg,
                "quiet": True, "no_warnings": True,
            }
        else:
            fmt_map = {
                "best":  "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
                "1080p": "bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]",
                "720p":  "bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]",
                "480p":  "bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480]",
                "360p":  "bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360]",
            }
            opts = {
                "format": fmt_map.get(quality, fmt_map["best"]),
                "outtmpl": outtmpl,
                "progress_hooks": [progress_hook],
                "ffmpeg_location": ffmpeg,
                "merge_output_format": "mp4",
                "quiet": True, "no_warnings": True,
            }

        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            self.after(0, self._download_done, filename_holder[0], out_dir)
        except Exception as e:
            self.after(0, self._download_error, str(e))

    def _update_progress(self, pct, speed, eta, fname, label):
        self.progress_bar.set(pct / 100)
        self.progress_pct.configure(text=f"{pct}%")
        self.progress_label.configure(text=label)
        if speed: self.lbl_speed.configure(text=speed)
        if eta:   self.lbl_eta.configure(text=f"ETA {eta}")
        if fname: self.lbl_file.configure(text=fname[:55] + ("…" if len(fname) > 55 else ""))

    def _download_done(self, filename, out_dir):
        self.progress_bar.set(1)
        self.progress_pct.configure(text="100%")
        self.progress_label.configure(text="✅  ¡Descarga completada!", text_color=SUCCESS)
        self._job_running = False
        self.dl_btn.configure(state="normal", text="⬇  Descargar")
        self._add_history_item(filename or "archivo descargado", out_dir, True)

    def _download_error(self, msg):
        self.progress_label.configure(text="❌  Error en la descarga", text_color=ERROR)
        self.lbl_file.configure(text=msg[:80])
        self._job_running = False
        self.dl_btn.configure(state="normal", text="⬇  Descargar")

    # ── Historial ─────────────────────────────────────────────
    def _add_history_item(self, filename, out_dir, success):
        if not self.history_outer.winfo_ismapped():
            self.history_outer.pack(fill="x", padx=20, pady=(4, 0))

        row = ctk.CTkFrame(self.history_list, fg_color=CARD_BG,
                            corner_radius=10, border_width=1, border_color=BORDER)
        row.pack(fill="x", pady=3)

        dot_color = SUCCESS if success else ERROR
        dot = ctk.CTkLabel(row, text="●", font=("Segoe UI", 10), text_color=dot_color, width=20)
        dot.pack(side="left", padx=(10, 4), pady=10)

        info = ctk.CTkFrame(row, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, pady=8)

        name = filename[:60] + "…" if len(filename) > 60 else filename
        ctk.CTkLabel(info, text=name, font=("Segoe UI", 11), text_color=TEXT, anchor="w").pack(anchor="w")
        ctk.CTkLabel(info, text=out_dir, font=("Segoe UI", 10), text_color=MUTED, anchor="w").pack(anchor="w")

        badge_text  = "Listo" if success else "Error"
        badge_color = "#0f3d2a" if success else "#3d0f0f"
        badge_fg    = SUCCESS if success else ERROR
        ctk.CTkLabel(row, text=f" {badge_text} ",
                     font=("Segoe UI", 10, "bold"),
                     fg_color=badge_color, text_color=badge_fg,
                     corner_radius=6).pack(side="right", padx=12)


# ══════════════════════════════════════════════════════════════
if __name__ == "__main__":
    multiprocessing.freeze_support()   # necesario para PyInstaller en Windows
    app = App()
    app.mainloop()
