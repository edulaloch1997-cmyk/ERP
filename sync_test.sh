#!/bin/bash
# sync_test.sh — Copy production DB to test environment
# Usage: ./sync_test.sh [/path/to/test_project]
#
# Recommended cron (run 1st of each month at 2am):
# 0 2 1 * * /path/to/erp_final/sync_test.sh >> /tmp/sync_test.log 2>&1

PROD_DB="${PROD_DB:-/Users/eduardo/Desktop/Proyecto_inventario/erp_final_prod/db.sqlite3}"
TEST_DIR="${1:-/Users/eduardo/Desktop/Proyecto_inventario/erp_final_test}"
TEST_DB="${TEST_DIR}/db.sqlite3"
BACKUP_DIR="${TEST_DIR}/db_backups"

echo "[$(date)] Starting sync: $PROD_DB → $TEST_DB"

# 1. Create backup dir
mkdir -p "$BACKUP_DIR"

# 2. Backup current test DB if it exists
if [ -f "$TEST_DB" ]; then
    cp "$TEST_DB" "${BACKUP_DIR}/db_$(date +%Y%m%d_%H%M%S).sqlite3"
    echo "  Backup created"
fi

# 3. Copy production DB to test
cp "$PROD_DB" "$TEST_DB"
echo "  DB copied"

# 4. Apply any pending migrations in test (in case models changed)
cd "$TEST_DIR"
python manage.py migrate --settings=config.settings_test 2>&1
echo "  Migrations applied"

# 5. (Optional) Anonymize sensitive data in test
# sqlite3 "$TEST_DB" "UPDATE users_user SET email = code || '@test.local', password = 'pbkdf2_sha256\$...'; "

echo "[$(date)] Sync complete."
