from fastapi import APIRouter
from app.api.v1.endpoints import auth, conversations, messages, invoices

api_router = APIRouter()

# Include routers
api_router.include_router(auth.router)
api_router.include_router(conversations.router)
api_router.include_router(messages.router)
api_router.include_router(invoices.router)
# Note: WebSocket router is mounted directly in main.py (not under /api/v1)