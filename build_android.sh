#!/usr/bin/env bash
set -euo pipefail

# Build de prueba para Android (.apk debug) usando Buildozer (ejecutar en Linux/Pop!_OS o WSL)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

ICON_PATH="src/images/app_icon.png"
if [[ ! -f "$ICON_PATH" ]]; then
    echo "[ERROR] No se encontró el icono en $ICON_PATH"
    exit 1
fi

if [[ -d "venv" ]]; then
    # shellcheck disable=SC1091
    source "venv/bin/activate"
fi

if ! command -v buildozer >/dev/null 2>&1; then
    echo "[ERROR] Buildozer no está instalado en este entorno."
    echo "        Instálalo con: pip install buildozer cython"
    exit 1
fi

echo ">> Iniciando compilación Android debug (puede tardar varios minutos la primera vez)..."
buildozer -v android debug

echo ""
echo "[OK] Build de Android completada. Revisa la carpeta bin/:"
ls -lh bin/*.apk 2>/dev/null || true
