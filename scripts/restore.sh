#!/bin/sh
# Replaces the database and uploaded files with a backup: scripts/restore.sh backups/20261224-101500
set -eu
cd "$(dirname "$0")/.."
name=${1:?Give the backup name without its ending}
[ -s "$name.dump" ] && [ -f "$name-files.tar" ] || { echo "Backup not found: $name"; exit 1; }
printf 'This replaces all current data. Type "restore" to continue: '
read -r answer
[ "$answer" = "restore" ] || { echo "Nothing was changed."; exit 1; }
docker compose stop web worker
docker compose exec -T db pg_restore -U careerforge -d careerforge --clean --if-exists --no-owner < "$name.dump"
docker compose exec -T api sh -c 'find /data/files -mindepth 1 -delete && tar -C /data/files -xf -' < "$name-files.tar"
docker compose up -d
echo "Restored $name"
