#!/usr/bin/env bash
# Test automatisé de sauvegarde + restauration dans une base temporaire isolée.
set -euo pipefail

POSTGRES_USER="${POSTGRES_USER:-cuni}"
POSTGRES_DB="${POSTGRES_DB:-cuniculture}"
TEST_DB="${POSTGRES_DB}_restore_test"
BACKUP_DIR="$(mktemp -d)"

cleanup() {
  docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres \
    -c "DROP DATABASE IF EXISTS ${TEST_DB};" >/dev/null 2>&1 || true
  rm -rf "$BACKUP_DIR"
}
trap cleanup EXIT

export BACKUP_DIR
bash scripts/backup_postgres.sh
LATEST_BACKUP="$(ls -1t "${BACKUP_DIR}/${POSTGRES_DB}_"* | head -n 1)"

echo "[test-restore] Création de la base temporaire '${TEST_DB}'..."
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres \
  -c "DROP DATABASE IF EXISTS ${TEST_DB};" >/dev/null
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres \
  -c "CREATE DATABASE ${TEST_DB};" >/dev/null

bash scripts/restore_postgres.sh "$LATEST_BACKUP" "$TEST_DB"

echo "[test-restore] Vérification des tables restaurées..."
for table in elevage utilisateur lapin saillie portee depense audit_log; do
  src_count="$(docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT COUNT(*) FROM ${table};")"
  dst_count="$(docker compose exec -T db psql -U "$POSTGRES_USER" -d "$TEST_DB" -tAc "SELECT COUNT(*) FROM ${table};")"
  if [ "$src_count" != "$dst_count" ]; then
    echo "[test-restore] Écart sur '${table}' : source=${src_count}, restaurée=${dst_count}" >&2
    exit 1
  fi
  echo "  - ${table}: ${dst_count} ligne(s) OK"
done

echo "[test-restore] Succès : sauvegarde et restauration vérifiées."
