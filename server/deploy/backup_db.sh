#!/usr/bin/env bash
# Backup seguro de lbsb_server.db (compatible con modo WAL) y rotación de 14 días.
# Uso en cron (ej. diario a las 04:00):
#   0 4 * * * /bin/bash /ruta/al/proyecto/server/deploy/backup_db.sh >> /var/log/lbsb_backup.log 2>&1

set -euo pipefail

DB_PATH="${DB_PATH:-/data/lbsb_server.db}"
BACKUP_DIR="${BACKUP_DIR:-/data/backups}"
KEEP_DAYS="${KEEP_DAYS:-14}"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT_FILE="${BACKUP_DIR}/lbsb_server_${STAMP}.db"

mkdir -p "${BACKUP_DIR}"

if [ ! -f "${DB_PATH}" ]; then
    echo "[BACKUP] No se encontró la base de datos en ${DB_PATH}" >&2
    exit 1
fi

python3 - "${DB_PATH}" "${OUT_FILE}" <<'PY'
import sqlite3, sys

src_path, dst_path = sys.argv[1], sys.argv[2]
src = sqlite3.connect(src_path, timeout=15.0)
dst = sqlite3.connect(dst_path)
try:
    src.backup(dst)
finally:
    dst.close()
    src.close()
print(f"[BACKUP] Copia WAL segura creada en {dst_path}")
PY

find "${BACKUP_DIR}" -name "lbsb_server_*.db" -type f -mtime +"${KEEP_DAYS}" -delete
echo "[BACKUP] Rotación completada (> ${KEEP_DAYS} días eliminados)."
