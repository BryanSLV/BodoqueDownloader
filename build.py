"""
build.py — Compila la app en un .exe para Windows con todo incluido.
Ejecutar en Windows con: python build.py
"""
import subprocess
import sys
import os

# Siempre usar el mismo Python que está ejecutando este script
PYTHON = sys.executable

def run(cmd):
    print(f"\n▶ {cmd}\n")
    result = subprocess.run(cmd, shell=True)
    if result.returncode != 0:
        print(f"\n❌ Error ejecutando: {cmd}")
        sys.exit(1)

def run_list(args):
    """Ejecuta una lista de argumentos usando el Python actual (evita mezcla de versiones)."""
    print(f"\n▶ {' '.join(args)}\n")
    result = subprocess.run(args)
    if result.returncode != 0:
        print(f"\n❌ Error en el comando anterior")
        sys.exit(1)

print("=" * 60)
print(f"  Python: {PYTHON}")
print(f"  Versión: {sys.version}")
print("=" * 60)

# ── 1. Instalar dependencias con el Python exacto de este script ──
print("\n  Instalando dependencias...")
run_list([PYTHON, "-m", "pip", "install", "customtkinter", "pillow", "yt-dlp", "pyinstaller"])

# ── 2. Información ────────────────────────────────────────────
print("\n" + "=" * 60)
print("  La app descargará ffmpeg automáticamente al primer uso.")
print("=" * 60)

# ── 3. Compilar con PyInstaller ───────────────────────────────
print("\n" + "=" * 60)
print("  Compilando .exe con PyInstaller...")
print("=" * 60)

# Obtener la ruta de customtkinter usando el Python de este script
result = subprocess.run(
    [PYTHON, "-m", "pip", "show", "customtkinter"],
    capture_output=True, text=True
)
ctk_path = None
for line in result.stdout.splitlines():
    if line.startswith("Location:"):
        location = line.split(":", 1)[1].strip()
        ctk_path = os.path.join(location, "customtkinter")
        break

if not ctk_path or not os.path.exists(ctk_path):
    print("❌ No se pudo encontrar la carpeta de customtkinter.")
    sys.exit(1)

print(f"✅ customtkinter: {ctk_path}")

# Incluir tk/tcl del Python que está corriendo este script
python_dir = os.path.dirname(PYTHON)
tcl_dir    = os.path.join(python_dir, "tcl")
tk_dir     = os.path.join(python_dir, "Lib", "tkinter")

extra_data = f'--add-data "{ctk_path};customtkinter/" '
if os.path.exists(tcl_dir):
    extra_data += f'--add-data "{tcl_dir};tcl/" '
    print(f"✅ tcl: {tcl_dir}")
if os.path.exists(tk_dir):
    extra_data += f'--add-data "{tk_dir};tkinter/" '
    print(f"✅ tkinter: {tk_dir}")

# Usar "python -m PyInstaller" en vez de "pyinstaller" directamente
# para garantizar que usa el PyInstaller del Python correcto
# Incluir icon.ico si existe
icon_flag = ""
if os.path.exists("icon.ico"):
    extra_data += '--add-data "icon.ico;." '
    icon_flag   = "--icon icon.ico "
    print("✅ icon.ico encontrado")
else:
    print("⚠️  icon.ico no encontrado — el .exe usará el icono por defecto")

# Incluir img.png si existe
if os.path.exists("img.png"):
    extra_data += '--add-data "img.png;." '
    print("✅ img.png encontrado")
else:
    print("⚠️  img.png no encontrado — no habrá imagen de fondo")

pyinstaller_cmd = (
    f'"{PYTHON}" -m PyInstaller '
    "--noconfirm "
    "--onefile "
    "--windowed "
    "--name BodoqueDownloader "
    + icon_flag
    + extra_data +
    "--hidden-import customtkinter "
    "--hidden-import tkinter "
    "--hidden-import tkinter.font "
    "--hidden-import tkinter.ttk "
    "--hidden-import tkinter.messagebox "
    "--hidden-import tkinter.filedialog "
    "--hidden-import PIL._tkinter_finder "
    "--hidden-import yt_dlp "
    "--hidden-import yt_dlp.extractor "
    "--collect-all yt_dlp "
    "--collect-all customtkinter "
    "app.py"
)

run(pyinstaller_cmd)

# ── 4. Resultado ──────────────────────────────────────────────
exe_path = os.path.join("dist", "BodoqueDownloader.exe")
if os.path.exists(exe_path):
    size_mb = os.path.getsize(exe_path) / (1024 * 1024)
    print(f"""
{'=' * 60}
  ✅ ¡Compilación exitosa!

  Archivo: dist/BodoqueDownloader.exe
  Tamaño:  {size_mb:.1f} MB

  El .exe incluye Python, todas las librerías y ffmpeg.
  El usuario solo necesita hacer doble clic para abrirlo.
{'=' * 60}
""")
else:
    print("❌ No se encontró el .exe — revisa los errores de PyInstaller.")
