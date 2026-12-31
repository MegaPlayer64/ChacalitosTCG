# Chacalitos TCG

Juego de cartas coleccionables (TCG) táctico por turnos 1vs1 desarrollado con **Python 3 + Kivy** (cliente principal **Android** vía Buildozer, más soporte para **Windows** y **Linux**) y backend **FastAPI + SQLite (WAL) + WebSockets**.

**Versión actual:** `0.2.0-beta` (Beta Cerrada)

## Arquitectura rápida
- **Tablero:** Matriz discreta de **6x5 casillas** (`x ∈ [0..5], y ∈ [0..4]`). Cada jugador empieza con **80 HP** y mazo de **40 cartas** (máx. 4 copias por carta en Ranked).
- **Entidades:** Unidades, Hechizos y Entornos definidos en `src/data/cards.csv` (IDs `1..186`).
- **Servidor:** API REST (`server/auth_sync_server.py`) y WebSocket de matchmaking/partidas (`server/online_server.py`) con rate limiting, control de turnos, validación de mazos, checksum de desincronización y ventana de reconexión de 20 s en Ranked.

## 1. Android (plataforma principal — Buildozer)
Desde Linux (por ejemplo Pop!_OS o WSL2 con Ubuntu):

```bash
source venv/bin/activate
pip install buildozer cython
buildozer android debug
```

El archivo `buildozer.spec` ya incluye:
- `requirements = python3,kivy==2.3.1,requests,websockets,pyjwt,certifi,openssl`
- `orientation = landscape` y `fullscreen = 1`
- Exclusión de `.venv`, `venv`, `logs` y `.git` del APK.

**Nota de peso de APK:** `src/audio/music/` suma ~27 MB (`tetrisjavasong.ogg` pesa 12.2 MB y `tetoris8bit.ogg` 7.0 MB). Para reducir el tamaño de descarga en la beta cerrada conviene recomprimir esos `.ogg` (ej. a 96–128 kbps mono/estéreo con `ffmpeg`).

## 2. Windows 11 (desarrollo / testers PC)
El entorno de Windows vive en `.venv`:

```powershell
# Instalar dependencias
.\install_deps.bat

# Ejecutar el juego
.\.venv\Scripts\python.exe main.py
```

## 3. Linux / Pop!_OS (desarrollo / testers PC)
El entorno de Linux vive en `venv` (separado del `.venv` de Windows en equipos dual-boot):

```bash
# Instalar dependencias
bash install_deps.sh
source venv/bin/activate

# Arranque estándar
python main.py
```

Si en equipos híbridos Intel + NVIDIA (Pop!_OS) la ventana abre sin video / pantalla negra, prueba en este orden:

```bash
# 1. Modo software (X11 + LLVMpipe)
LBSB_SOFTWARE_GL=1 python main.py

# 2. Forzar X11 con hardware
SDL_VIDEODRIVER=x11 python main.py

# 3. Forzar GPU NVIDIA (PRIME)
__NV_PRIME_RENDER_OFFLOAD=1 __GLX_VENDOR_LIBRARY_NAME=nvidia python main.py
```

## 4. Pruebas automatizadas
Para ejecutar la suite local sin spam de audio en consola:

```bash
LBSB_NO_AUDIO=1 python test_server_security.py
LBSB_NO_AUDIO=1 python test_smoke_all_cards.py
LBSB_NO_AUDIO=1 python test_ai_vs_ai_headless.py
```
