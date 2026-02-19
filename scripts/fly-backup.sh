#!/bin/bash

# Fly.io Backup Script for Soulseer Platform
# This script handles database and file backups

set -e

APP_NAME="soulseer"
DB_NAME="${APP_NAME}-db"
BACKUP_DIR="./backups"
DATE=$(date +%Y%m%d_%H%M%S)

echo "🔄 Starting backup process for Soulseer..."

# Create backup directory
mkdir -p "$BACKUP_DIR"

echo "📁 Backup directory: $BACKUP_DIR"

# Database backup
echo "🗄️  Creating database backup..."
DB_BACKUP_FILE="$BACKUP_DIR/db_backup_$DATE.sql"

fly postgres backups create --app "$DB_NAME" --name "backup_$DATE"

# Download backup file
fly postgres backups download --app "$DB_NAME" "backup_$DATE" --output "$DB_BACKUP_FILE"

echo "✅ Database backup created: $DB_BACKUP_FILE"

# Media files backup (if using local storage)
if [ -d "./media" ]; then
    echo "📁 Creating media files backup..."
    MEDIA_BACKUP_FILE="$BACKUP_DIR/media_backup_$DATE.tar.gz"
    tar -czf "$MEDIA_BACKUP_FILE" ./media
    echo "✅ Media backup created: $MEDIA_BACKUP_FILE"
fi

# Configuration backup
echo "⚙️  Creating configuration backup..."
CONFIG_BACKUP_FILE="$BACKUP_DIR/config_backup_$DATE.tar.gz"
tar -czf "$CONFIG_BACKUP_FILE" \
    .env.example \
    fly.toml \
    docker-compose.local.yml \
    requirements.txt \
    FLY_DEPLOYMENT.md \
    scripts/

echo "✅ Configuration backup created: $CONFIG_BACKUP_FILE"

# Clean up old backups (keep last 7 days)
echo "🧹 Cleaning up old backups..."
find "$BACKUP_DIR" -name "*.sql" -mtime +7 -delete
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +7 -delete

echo "✅ Backup process completed!"
echo ""
echo "📊 Backup Summary:"
echo "  Database: $DB_BACKUP_FILE"
if [ -f "$MEDIA_BACKUP_FILE" ]; then
    echo "  Media: $MEDIA_BACKUP_FILE"
fi
echo "  Config: $CONFIG_BACKUP_FILE"
echo ""
echo "📈 Storage usage:"
du -sh "$BACKUP_DIR"
echo ""
echo "🔄 To restore database:"
echo "  fly postgres backups restore --app $DB_NAME backup_$DATE"
