#!/usr/bin/env bash
# Sauvegarde automatisée PostgreSQL (format custom compressé + chiffrement optionnel AES-256).
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
BACKUP_KEEP="${BACKUP_KEEP:-14}"
POSTGRES_USER="${POSTGRES_USER:-cuni}"
POSTGRES_DB="${POSTGRES_DB:-cuniculture}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"

mkdir -p "$BACKUP_DIR"
DUMP_FILE="${BACKUP_DIR}/${POSTGRES_DB}_${STAMP}.dump"

echo "[backup] Export de '${POSTGRES_DB}'..."
docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc > "$DUMP_FILE"

if [ ! -s "$DUMP_FILE" ]; then
  echo "[backup] Erreur : fichier de sauvegarde vide." >&2
  rm -f "$DUMP_FILE"
  exit 1
fi

if [ -n "${BACKUP_PASSPHRASE:-}" ]; then
  ENC_FILE="${DUMP_FILE}.enc"
  openssl enc -aes-256-cbc -salt -pbkdf2 -iter 200000 \
    -in "$DUMP_FILE" -out "$ENC_FILE" -pass env:BACKUP_PASSPHRASE
  rm -f "$DUMP_FILE"
  FINAL_FILE="$ENC_FILE"
else
  FINAL_FILE="$DUMP_FILE"
fi

# Rétention : conserve les N sauvegardes les plus récentes
ls -1t "${BACKUP_DIR}/${POSTGRES_DB}_"* 2>/dev/null | tail -n +"$((BACKUP_KEEP + 1))" | xargs -r rm -f

echo "[backup] Sauvegarde prête : ${FINAL_FILE}"
