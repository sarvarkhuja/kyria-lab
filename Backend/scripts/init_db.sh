#!/bin/bash
# Database initialization script for Docker environment

echo "=========================================="
echo "Database Initialization Script"
echo "=========================================="

# Wait for database to be ready
echo "Waiting for database to be ready..."
python3 -c "
import time
import sys
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

# Get database URL from environment
import os
db_url = os.getenv('DATABASE_URL', 'postgresql+asyncpg://chatbot_user:chatbot_password@postgres:5432/chatbot_db')
# Convert asyncpg to psycopg2 for sync connection
db_url = db_url.replace('postgresql+asyncpg://', 'postgresql://')

max_retries = 30
retry_count = 0

while retry_count < max_retries:
    try:
        engine = create_engine(db_url)
        conn = engine.connect()
        conn.close()
        print('Database is ready!')
        sys.exit(0)
    except OperationalError:
        retry_count += 1
        print(f'Database not ready, retrying... ({retry_count}/{max_retries})')
        time.sleep(2)

print('Failed to connect to database after maximum retries')
sys.exit(1)
"

if [ $? -ne 0 ]; then
    echo "Failed to connect to database"
    exit 1
fi

# Run the initialization script
echo ""
echo "Running database initialization..."
python3 scripts/init_db.py "$@"

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "Database initialization completed!"
    echo "=========================================="
else
    echo ""
    echo "=========================================="
    echo "Database initialization failed!"
    echo "=========================================="
    exit 1
fi
