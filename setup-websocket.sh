#!/bin/bash

# WebSocket Setup Script
# This script sets up the WebSocket integration between FastAPI and Next.js

set -e

echo "🚀 Setting up WebSocket Integration..."
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if Backend/.env exists
if [ ! -f Backend/.env ]; then
    echo -e "${YELLOW}⚠️  Backend/.env not found${NC}"
    echo "Creating from example..."
    
    if [ -f Backend/.env.example ]; then
        cp Backend/.env.example Backend/.env
        echo -e "${GREEN}✅ Created Backend/.env${NC}"
    else
        echo -e "${RED}❌ Backend/.env.example not found${NC}"
        exit 1
    fi
else
    echo -e "${GREEN}✅ Backend/.env exists${NC}"
fi

# Check for OpenAI API key
if ! grep -q "OPENAI_API_KEY=sk-" Backend/.env; then
    echo -e "${YELLOW}⚠️  OpenAI API key not configured${NC}"
    echo ""
    echo "Please enter your OpenAI API key (or press Enter to skip):"
    read -r OPENAI_KEY
    
    if [ ! -z "$OPENAI_KEY" ]; then
        # Update or add OPENAI_API_KEY in .env
        if grep -q "OPENAI_API_KEY=" Backend/.env; then
            sed -i.bak "s|OPENAI_API_KEY=.*|OPENAI_API_KEY=$OPENAI_KEY|" Backend/.env
        else
            echo "OPENAI_API_KEY=$OPENAI_KEY" >> Backend/.env
        fi
        echo -e "${GREEN}✅ OpenAI API key configured${NC}"
    else
        echo -e "${YELLOW}⚠️  Skipped OpenAI API key configuration${NC}"
        echo "   You can add it later in Backend/.env"
    fi
fi

# Check if Frontend/.env.local exists
if [ ! -f Frontend/.env.local ]; then
    echo ""
    echo -e "${YELLOW}⚠️  Frontend/.env.local not found${NC}"
    echo "Creating..."
    
    cat > Frontend/.env.local <<EOF
# API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/chat

# Auth
NEXTAUTH_SECRET=$(openssl rand -base64 32 2>/dev/null || echo "change-me-in-production")
NEXTAUTH_URL=http://localhost:3000
EOF
    echo -e "${GREEN}✅ Created Frontend/.env.local${NC}"
else
    echo -e "${GREEN}✅ Frontend/.env.local exists${NC}"
fi

# Install Backend dependencies
echo ""
echo "📦 Installing Backend dependencies..."
cd Backend
if [ -f requirements.txt ]; then
    pip install openai==1.52.0 || echo -e "${YELLOW}⚠️  Failed to install openai. Install manually: pip install openai==1.52.0${NC}"
    echo -e "${GREEN}✅ Backend dependencies ready${NC}"
else
    echo -e "${RED}❌ requirements.txt not found${NC}"
fi
cd ..

echo ""
echo -e "${GREEN}✅ WebSocket setup complete!${NC}"
echo ""
echo "📝 Next steps:"
echo ""
echo "1. Start the backend:"
echo "   cd Backend"
echo "   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
echo ""
echo "2. Start the frontend (in a new terminal):"
echo "   cd Frontend"
echo "   npm run dev"
echo ""
echo "3. Test the WebSocket connection:"
echo "   - Open http://localhost:3000"
echo "   - Log in to the application"
echo "   - Create or open a conversation"
echo "   - Send a message and see real-time OpenAI responses!"
echo ""
echo "📚 Documentation:"
echo "   - Quick Start: WEBSOCKET_INTEGRATION.md"
echo "   - Full Guide: WEBSOCKET_SETUP.md"
echo ""

