# Database Backup Script
#!/usr/bin/env sh
set -e

# Load settings or default
DB_USER=${POSTGRES_USER:-shoplite}
DB_NAME=${POSTGRES_DB:-shoplite}
BACKUP_DIR=${BACKUP_DIR:-./backups}

mkdir -p "$BACKUP_DIR"

FILENAME="$BACKUP_DIR/shoplite_$(date +%Y%m%d_%H%M%S).dump"

# Run dump inside the container (assumes db service is named 'db')
docker exec shoplite-db-1 pg_dump -U "$DB_USER" -Fc "$DB_NAME" > "$FILENAME"

echo "Backup saved: $FILENAME"
