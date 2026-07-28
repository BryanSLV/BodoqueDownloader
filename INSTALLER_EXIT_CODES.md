# Installer Exit Codes — Bodoque Downloader

Documentación de códigos de salida del instalador para Microsoft Partner Center.

**Installer:** Inno Setup 7  
**Tipo:** EXE (Win32)  
**Instalación silenciosa:** `BodoqueDownloaderSetup.exe /VERYSILENT /NORESTART`  
**Desinstalación silenciosa:** `"C:\Program Files\Bodoque Downloader\unins000.exe" /VERYSILENT`

---

## Exit Codes

| Exit Code | Tipo | Descripción |
|-----------|------|-------------|
| `0` | Success | Instalación completada exitosamente. |
| `1` | Install failure | Error general de instalación — la instalación falló por un error inesperado. |
| `2` | Reboot required | Instalación completada pero se requiere reinicio (no aplica para esta app). |
| `3` | Install failure | El usuario canceló la instalación antes de completarse. |
| `4` | Install failure | Error al crear directorio de instalación — permisos insuficientes. |
| `5` | Install failure | Error al escribir archivos — espacio en disco insuficiente o permisos. |
| `6` | Reboot required | Archivos en uso — se requiere reinicio para completar la instalación. |
| `7` | Install failure | El instalador detectó una versión incompatible de Windows. |
| `8` | Install failure | Error al crear accesos directos. |

## Inno Setup Standard Codes

| Exit Code | Significado |
|-----------|-------------|
| `0` | Instalación/desinstalación exitosa. |
| `1` | Instalación/desinstalación cancelada por el usuario o error general. |
| `2` | Error fatal — el instalador no pudo continuar por un error crítico. |
| `3` | Error fatal — corrupción del archivo de instalación. |
| `4` | El usuario rechazó los permisos de administrador (UAC). |
| `5` | La instalación requiere reinicio (no se usa /NORESTART). |
| `6` | El instalador no es compatible con esta versión de Windows. |
| `8` | Preparación del instalador falló (error de runtime). |

## Configuración para Microsoft Partner Center

### Installer Control

| Campo | Valor |
|-------|-------|
| **Installer type** | EXE |
| **Silent install command** | `BodoqueDownloaderSetup.exe /VERYSILENT /NORESTART` |
| **Silent uninstall command** | `"C:\Program Files\Bodoque Downloader\unins000.exe" /VERYSILENT` |
| **Install behavior** | Install for all users (system) |
| **Return code: Success** | `0` |
| **Return code: Reboot required** | `2`, `6` |
| **Return code: Install failure** | `1`, `3`, `4`, `5`, `7`, `8` |
| **Return code: Already installed** | — (Inno Setup maneja actualización automática) |

### Capabilities

| Capacidad | Soportado |
|-----------|-----------|
| Upgrade | ✅ Sí — instala sobre versión anterior sin desinstalar |
| Force update | ✅ Sí — `/VERYSILENT /NORESTART` sobrescribe |
| Uninstall previous | No requerido — Inno Setup actualiza in-place |

### Dependencies

| Requisito | Detalle |
|-----------|---------|
| OS mínimo | Windows 10 (64-bit) |
| .NET | No requerido |
| Visual C++ | No requerido |
| RAM mínima | 512 MB |
| Espacio en disco | ~150 MB |

## Notas

- La app descarga `ffmpeg` automáticamente en el primer uso (~25 MB adicionales en `%APPDATA%\BodoqueDownloader\bin\`).
- Las dependencias de Python (yt-dlp, spotdl, etc.) están empaquetadas dentro del instalador.
- No requiere Python instalado en el sistema del usuario.
- Compatible con instalación y desinstalación completamente silenciosa.
