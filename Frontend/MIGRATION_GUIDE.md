# Migration Guide: NextAuth + Postgres → FastAPI + JWT

This document outlines the changes made to migrate from NextAuth authentication with Postgres to a FastAPI backend with JWT authentication.

## ✅ Completed Changes

### 0. Build Configuration

- ✅ Fixed `package.json` build script - Removed Postgres migration
- ✅ Removed database-related npm scripts (db:generate, db:migrate, etc.)

### 1. Authentication System

- ✅ Created `context/auth-context.tsx` - JWT authentication context
- ✅ Updated `lib/api-client.ts` - Enhanced with JWT token refresh logic
- ✅ Updated `app/(auth)/login/page.tsx` - Uses new AuthContext
- ✅ Updated `app/(auth)/register/page.tsx` - Uses new AuthContext
- ✅ Updated `middleware.ts` - JWT-based route protection
- ✅ Updated `app/layout.tsx` - Wrapped with AuthProvider

### 2. Component Updates

- ✅ Updated `components/sidebar-history.tsx` - Fetches from API
- ✅ Updated `components/sidebar-user-nav.tsx` - Uses AuthContext
- ✅ Updated `components/app-sidebar.tsx` - Removed session prop
- ✅ Updated `components/chat-header.tsx` - Removed session prop
- ✅ Updated `components/model-selector.tsx` - Removed session dependency
- ✅ Updated `components/chat.tsx` - Removed session prop

### 3. Page Updates

- ✅ Updated `app/(chat)/page.tsx` - Removed NextAuth
- ✅ Updated `app/(chat)/layout.tsx` - Removed NextAuth

## ⚠️ Environment Variables Required

Create a `.env.local` file in the Frontend directory with:

```bash
# Backend API Configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000

# For production
# NEXT_PUBLIC_API_URL=https://your-production-api.com
# NEXT_PUBLIC_WS_URL=wss://your-production-api.com
```

## 🔄 WebSocket Chat Integration (TODO)

The chat component currently uses the AI SDK's `useChat` hook. To fully integrate with your FastAPI WebSocket backend:

### Current State:

- File: `components/chat.tsx`
- Uses: `useChat` from `@ai-sdk/react`
- Endpoint: `/api/chat` (Next.js API route)

### Required Changes:

The `hooks/use-websocket.ts` file exists and needs to be integrated into the chat component. You'll need to:

1. Replace `useChat` hook with `useWebSocket` hook
2. Update message sending logic to use WebSocket
3. Handle WebSocket events (response_start, response_chunk, response_end, etc.)
4. Update the chat UI to reflect WebSocket connection status

### Example Integration:

```typescript
// In components/chat.tsx
import { useWebSocket } from '@/hooks/use-websocket';

export function Chat({ ... }) {
  const { messages, sendMessage, isConnected, isTyping } = useWebSocket();

  // Update the component to use these new values
  // ...
}
```

## 📦 FastAPI Backend API Endpoints Expected

Your FastAPI backend should provide these endpoints:

### Authentication

- `POST /api/v1/auth/token` - Login (OAuth2 format, returns access_token)
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user info
- `POST /api/v1/auth/logout` - Logout

### Conversations

- `GET /api/v1/conversations?limit=20&ending_before=<id>` - List conversations
- `GET /api/v1/conversations/{id}` - Get conversation details
- `POST /api/v1/conversations` - Create conversation
- `PATCH /api/v1/conversations/{id}` - Update conversation
- `DELETE /api/v1/conversations/{id}` - Delete conversation

### WebSocket

- `WS /ws/chat/{conversation_id}?token=<jwt_token>` - WebSocket chat connection

### File Upload

- `POST /api/v1/files/upload` - Upload file

## 🚀 Build Fix Applied

The build script has been fixed to remove the database migration step:

**Before:**

```json
"build": "tsx lib/db/migrate && next build"
```

**After:**

```json
"build": "next build"
```

You can now build the project successfully:

```bash
npm run build
```

See `CLEANUP_GUIDE.md` for detailed cleanup instructions.

## 🗑️ Files to Remove (Optional Cleanup)

These files are no longer needed and can be removed:

### NextAuth Related:

- `app/(auth)/auth.ts`
- `app/(auth)/auth.config.ts`
- `app/(auth)/api/auth/` (directory)

### Database Related:

- `lib/db/` (directory - if not using Drizzle anymore)
- `drizzle.config.ts`
- All migration files

### Dependencies to Remove:

```bash
npm uninstall next-auth bcrypt-ts drizzle-orm drizzle-kit postgres
```

## 🔐 JWT Token Storage

Tokens are stored in `localStorage`:

- `access_token` - Short-lived JWT token
- `refresh_token` - Long-lived refresh token

The API client automatically:

- Adds Authorization header to requests
- Refreshes tokens when they expire
- Redirects to login on authentication failure

## 🚀 Testing the Migration

1. Start your FastAPI backend:

```bash
cd Backend
python -m uvicorn main:app --reload
```

2. Start the Next.js frontend:

```bash
cd Frontend
npm run dev
```

3. Test the flow:
   - Register a new account
   - Login with credentials
   - Create a new chat
   - Send messages (WebSocket integration needed)
   - Check sidebar history
   - Logout

## 📝 Additional Notes

- The middleware now uses cookie-based token checking (limited functionality)
- Consider syncing tokens to cookies for better SSR support
- WebSocket reconnection is handled automatically in `use-websocket.ts`
- API client handles concurrent requests during token refresh

## 🐛 Known Issues

1. **Middleware Token Check**: Currently only checks if token exists in cookies, doesn't validate it
2. **WebSocket Not Integrated**: Chat still uses AI SDK instead of WebSocket
3. **API Routes**: Some Next.js API routes may still exist and need cleanup

## 🔗 Related Files

- Authentication: `context/auth-context.tsx`, `lib/api-client.ts`
- Middleware: `middleware.ts`
- Components: `components/sidebar-*.tsx`, `components/chat*.tsx`
- Hooks: `hooks/use-websocket.ts`
