#!/usr/bin/env bash
set -Eeuo pipefail
BACKUP_DIR=/var/backups/accounts-site
mkdir -p "$BACKUP_DIR"
set -a
source /opt/accounts-site/.env
set +a
STAMP=$(date +%Y%m%d-%H%M%S)
pg_dump "$DATABASE_URL" -Fc -f "$BACKUP_DIR/accounts-$STAMP.dump"
find "$BACKUP_DIR" -name '*.dump' -mtime +14 -delete
