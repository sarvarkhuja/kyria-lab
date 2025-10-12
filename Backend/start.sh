#!/bin/bash

# Start script for Offline Helper Backend

echo "🚀 Starting Offline Helper Backend..."

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Please run: python -m venv venv"
    exit 1
fi

# Activate virtual environment
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️  .env file not found. Creating from .env.example..."
    cp .env.example .env
    echo "⚠️  Please update .env with your configuration before starting!"
    exit 1
fi

# Start the server
echo "✅ Starting FastAPI server..."
python -m app.main
