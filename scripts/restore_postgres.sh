#!/usr/bin/env bash
# Restaure une sauvegarde PostgreSQL (.dump ou .dump.enc).
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <fichier.dump|fichier.dump.enc> [base_cible]" >&2
  exit 1
fi

INPUT_FILE="$1"
POSTGRES_USER="${POSTGRES_USER:-cuni}"
TARGET_DB="${2:-${POSTGRES_DB:-cuniculture}}"

if [ ! -f "$INPUT_FILE" ]; then
  echo "[restore] Fichier introuvable : ${INPUT_FILE}" >&2
  exit 1
fi

TMP_DUMP=""
cleanup() {
  if [ -n "$TMP_DUMP" ] && [ -f "$TMP_DUMP" ]; then
    rm -f "$TMP_DUMP"
  fi
}
trap cleanup EXIT

if [[ "$INPUT_FILE" == *.enc ]]; then
  if [ -z "${BACKUP_PASSPHRASE:-}" ]; then
    echo "[restore] BACKUP_PASSPHRASE requis pour déchiffrer ${INPUT_FILE}" >&2
    exit 1
  fi
  TMP_DUMP="$(mktemp)"
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
    -in "$INPUT_FILE" -out "$TMP_DUMP" -pass env:BACKUP_PASSPHRASE
  SOURCE_DUMP="$TMP_DUMP"
else
  SOURCE_DUMP="$INPUT_FILE"
fi

echo "[restore] Restauration dans '${TARGET_DB}'..."
docker compose exec -T db pg_restore \
  -U "$POSTGRES_USER" -d "$TARGET_DB" --clean --if-exists --no-owner < "$SOURCE_DUMP"

echo "[restore] Restauration terminée."
