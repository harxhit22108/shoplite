# Database Restore Script
#!/usr/bin/env sh
set -e

if [ -z "$1" ]; then
    echo "Usage: ./restore.sh <backup_file>"
    exit 1
fi

BACKUP_FILE=$1
DB_USER=${POSTGRES_USER:-shoplite}
DB_NAME=${POSTGRES_DB:-shoplite}

echo "Restoring $BACKUP_FILE to $DB_NAME..."

# Restore: wipe existing tables first then run pg_restore
docker exec -i shoplite-db-1 psql -U "$DB_USER" -d "$DB_NAME" -c "DROP SCHEMA public CASCADE; CREATE SCHEMA public;"
docker exec -i shoplite-db-1 pg_restore -U "$DB_USER" -d "$DB_NAME" -Fc < "$BACKUP_FILE"

echo "Restore complete."
