#!/bin/bash
set -e

echo "Starting entrypoint script..."

# Create data directory if it doesn't exist
echo "Creating /app/src/data directory..."
mkdir -p /app/src/data
chmod 777 /app/src/data

# Marker file to track if database has been seeded
SEED_MARKER="/app/src/data/.db_seeded"

# Check if we should seed the database
if [ "${SEED_DATABASE:-false}" = "true" ] && [ ! -f "$SEED_MARKER" ]; then
    echo "=========================================="
    echo "SEEDING DATABASE WITH TEST DATA"
    echo "=========================================="
    
    # Run the database setup script
    python setup_database.py
    
    # Check if setup was successful
    if [ $? -eq 0 ]; then
        echo "✅ Database seeding completed successfully"
        touch "$SEED_MARKER"
        echo "$(date)" > "$SEED_MARKER"
    else
        echo "❌ Database seeding failed"
        exit 1
    fi
    
    echo "=========================================="
elif [ "${SEED_DATABASE:-false}" = "true" ] && [ -f "$SEED_MARKER" ]; then
    echo "ℹ️  Database already seeded (marker file exists)"
    echo "   Seeded at: $(cat $SEED_MARKER)"
    echo "   To re-seed, remove the container volume or delete the marker file"
else
    echo "ℹ️  Database seeding skipped (SEED_DATABASE=${SEED_DATABASE:-false})"
fi

echo "Starting application..."
# Execute the main command
exec "$@"
