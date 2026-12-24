#!/bin/sh
# Saves the database and uploaded files of the Docker stack into ./backups.
set -eu
umask 077
cd "$(dirname "$0")/.."
stamp=$(date -u +%Y%m%d-%H%M%S)
mkdir -p backups
docker compose exec -T db pg_dump -U careerforge -Fc careerforge > "backups/$stamp.dump"
docker compose exec -T api tar -C /data/files -cf - . > "backups/$stamp-files.tar"
echo "Saved backups/$stamp.dump and backups/$stamp-files.tar"
