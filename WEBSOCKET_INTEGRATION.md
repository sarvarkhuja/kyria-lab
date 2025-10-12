# WebSocket Integration Quick Start

## 🚀 Quick Setup

### Backend Setup (5 minutes)

1. **Add OpenAI API Key**

   ```bash
   cd Backend
   echo "OPENAI_API_KEY=sk-your-key-here" >> .env
   ```

2. **Install Dependencies**

   ```bash
   pip install openai==1.52.0
   ```

3. **Start Backend**
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

### Frontend Setup (2 minutes)

1. **Configure WebSocket URL**

   ```bash
   cd Frontend
   echo "NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/chat" >> .env.local
   ```

2. **Start Frontend**
   ```bash
   npm run dev
   ```

## 📝 Usage

### Option 1: Use the WebSocket Hook in Your Component

```typescript
import { useWebSocket } from "@/hooks/use-websocket";

function MyChat() {
	const { messages, sendMessage, isConnected, isTyping } = useWebSocket({
		conversationId: "your-conversation-id",
		onMessage: (msg) => console.log("New message:", msg),
		onError: (err) => console.error("Error:", err),
	});

	return (
		<div>
			<div>Status: {isConnected ? "🟢 Connected" : "🔴 Disconnected"}</div>
			{messages.map((msg) => (
				<div key={msg.id}>
					{msg.role}: {msg.content}
				</div>
			))}
			<button onClick={() => sendMessage("Hello!")}>Send</button>
		</div>
	);
}
```

### Option 2: Use the Pre-built WebSocket Chat Component

```typescript
import { WebSocketChat } from "@/components/websocket-chat";

function MyPage() {
	return (
		<WebSocketChat conversationId="your-conversation-id" initialMessages={[]} />
	);
}
```

### Option 3: Use the WebSocket Chat Page

The file `Frontend/app/(chat)/chat/[id]/ws-page.tsx` is a ready-to-use page component. To activate it:

1. Rename the current page:

   ```bash
   cd Frontend/app/\(chat\)/chat/\[id\]
   mv page.tsx page-http.tsx
   mv ws-page.tsx page.tsx
   ```

2. Open your browser to `http://localhost:3000/chat/[conversation-id]`

## 🧪 Testing

### 1. Test with wscat

```bash
npm install -g wscat

# Get your JWT token from localStorage after logging in
wscat -c "ws://localhost:8000/ws/chat?token=YOUR_JWT_TOKEN"

# Send a message
> {"type": "chat", "data": {"conversation_id": "test-123", "content": "Hello!"}}
```

### 2. Test in Browser

1. Open browser console (F12)
2. Log in to the application
3. Run this in console:
   ```javascript
   const token = localStorage.getItem("access_token");
   const ws = new WebSocket(`ws://localhost:8000/ws/chat?token=${token}`);
   ws.onmessage = (e) => console.log("Received:", JSON.parse(e.data));
   ws.onopen = () => {
   	ws.send(
   		JSON.stringify({
   			type: "chat",
   			data: { conversation_id: "test-123", content: "Hello from console!" },
   		})
   	);
   };
   ```

## 📊 Message Flow

```
User types "Hello" in browser
    ↓
Frontend sends via WebSocket:
{
  "type": "chat",
  "data": {
    "conversation_id": "123",
    "content": "Hello"
  }
}
    ↓
Backend receives, saves to DB, sends to OpenAI
    ↓
Backend streams response:
{
  "type": "response_chunk",
  "data": {
    "message_id": "456",
    "content": "Hello! How can I help you today?"
  }
}
    ↓
Frontend displays streaming text in real-time
```

## 🔍 Debugging

### Check Backend Connection

```bash
curl http://localhost:8000/docs
# Should show FastAPI docs
```

### Check WebSocket Endpoint

```bash
# In browser console:
new WebSocket('ws://localhost:8000/ws/chat?token=test')
// Should attempt to connect (will fail without valid token)
```

### Check OpenAI Key

```bash
cd Backend
python -c "from app.core.config import settings; print('OpenAI Key:', settings.OPENAI_API_KEY[:10] + '...')"
```

### Common Issues

**"No access token found"**

- Make sure you're logged in
- Check: `localStorage.getItem('access_token')`

**WebSocket won't connect**

- Check backend is running: `http://localhost:8000/docs`
- Verify token is valid
- Check CORS settings

**OpenAI not responding**

- Verify `OPENAI_API_KEY` is set in `Backend/.env`
- Check API key has credits: https://platform.openai.com/usage
- Review backend logs for errors

## 🎯 Key Files

### Backend

- `Backend/app/api/v1/endpoints/websocket.py` - WebSocket endpoint
- `Backend/app/services/openai_service.py` - OpenAI integration
- `Backend/app/services/websocket_manager.py` - Connection management
- `Backend/app/core/config.py` - Configuration

### Frontend

- `Frontend/hooks/use-websocket.ts` - WebSocket hook
- `Frontend/components/websocket-chat.tsx` - Chat component
- `Frontend/app/(chat)/chat/[id]/ws-page.tsx` - Page example

## 🔐 Security Checklist

- [ ] Set strong `SECRET_KEY` in Backend/.env
- [ ] Use WSS (secure WebSocket) in production
- [ ] Never commit `.env` files
- [ ] Rotate OpenAI API keys regularly
- [ ] Implement rate limiting
- [ ] Add message validation
- [ ] Use HTTPS in production

## 📚 Additional Resources

- [Complete Setup Guide](./WEBSOCKET_SETUP.md)
- [FastAPI WebSocket Docs](https://fastapi.tiangolo.com/advanced/websockets/)
- [OpenAI Streaming Docs](https://platform.openai.com/docs/api-reference/streaming)
- Backend API Docs: http://localhost:8000/docs

## 🆘 Need Help?

1. Check the logs:

   - Backend: Terminal where uvicorn is running
   - Frontend: Browser console (F12)

2. Review the detailed guide: [WEBSOCKET_SETUP.md](./WEBSOCKET_SETUP.md)

3. Test the connection step-by-step using the debugging commands above
