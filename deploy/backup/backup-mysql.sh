#!/usr/bin/env bash
# Nightly MySQL backup for the HRMS.
#
# Writes a compressed, consistent dump of the database and deletes dumps
# older than KEEP_DAYS. Database credentials come from a protected file
# (never the command line), e.g. /etc/hrms/backup.cnf:
#
#   [client]
#   user=hrms_backup
#   password=...
#
# Install and schedule: see DEPLOYMENT.md, step 11.
# Restore:  gunzip < FILE.sql.gz | mysql --defaults-extra-file=/etc/hrms/backup.cnf hrms_db

set -euo pipefail

DB_NAME="${DB_NAME:-hrms_db}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/hrms}"
CREDENTIALS="${CREDENTIALS:-/etc/hrms/backup.cnf}"
KEEP_DAYS="${KEEP_DAYS:-14}"
MYSQLDUMP="${MYSQLDUMP:-mysqldump}"

STAMP="$(date +%Y-%m-%d_%H%M%S)"
FILE="${BACKUP_DIR}/${DB_NAME}_${STAMP}.sql.gz"

mkdir -p "$BACKUP_DIR"
chmod 700 "$BACKUP_DIR"
umask 077  # backups contain personal data: owner-only permissions

# --single-transaction: consistent snapshot without locking the app out.
# Write to a temporary name first so a failed run never looks like a good backup.
"$MYSQLDUMP" --defaults-extra-file="$CREDENTIALS" \
    --single-transaction --routines --triggers --no-tablespaces \
    "$DB_NAME" | gzip > "${FILE}.tmp"
mv "${FILE}.tmp" "$FILE"

# Remove old backups
find "$BACKUP_DIR" -name "${DB_NAME}_*.sql.gz" -type f -mtime +"$KEEP_DAYS" -delete

echo "Backup written: $FILE ($(du -h "$FILE" | cut -f1))"
