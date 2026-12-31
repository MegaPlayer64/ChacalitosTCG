#!/usr/bin/env bash
set -euo pipefail

# Build de prueba para Linux (Pop!_OS / Ubuntu) usando el entorno virtual `venv`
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
else
    echo "[ERROR] No se encontró la carpeta 'venv' de Linux en $SCRIPT_DIR"
    echo "        (Nota: no uses '.venv', que corresponde a Windows)."
    exit 1
fi

echo ">> Verificando PyInstaller..."
if ! python3 -c "import PyInstaller" >/dev/null 2>&1; then
    pip install pyinstaller
fi

echo ">> Limpiando builds anteriores..."
rm -rf build/ dist/ChacalitosTCG/ dist/ChacalitosTCG-linux-x86_64.tar.gz

echo ">> Compilando Chacalitos TCG para Linux..."
pyinstaller --clean --noconfirm packaging/chacalitos.spec

echo ">> Copiando icono y lanzador .desktop..."
cp "$ICON_PATH" "dist/ChacalitosTCG/app_icon.png"
cp "packaging/chacalitos.desktop" "dist/ChacalitosTCG/ChacalitosTCG.desktop"
chmod +x "dist/ChacalitosTCG/ChacalitosTCG" "dist/ChacalitosTCG/ChacalitosTCG.desktop"

echo ">> Empaquetando archivo distribuible..."
tar -czf "dist/ChacalitosTCG-linux-x86_64.tar.gz" -C dist ChacalitosTCG

echo ""
echo "[OK] Build de Linux lista:"
echo "  - Carpeta: dist/ChacalitosTCG/"
echo "  - Archivo: dist/ChacalitosTCG-linux-x86_64.tar.gz"
