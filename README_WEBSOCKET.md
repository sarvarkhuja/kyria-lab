# 🔌 WebSocket Chat Integration

## Overview

This project now includes a complete WebSocket integration between FastAPI (backend) and Next.js (frontend) for real-time chat with OpenAI. Messages are streamed in real-time as OpenAI generates responses.

## ✨ Features

- ✅ Real-time bidirectional WebSocket communication
- ✅ Streaming OpenAI responses (GPT-4o-mini, GPT-4, etc.)
- ✅ Automatic reconnection on disconnect
- ✅ JWT authentication
- ✅ Message persistence in PostgreSQL
- ✅ Conversation history support
- ✅ Error handling and logging
- ✅ Multiple concurrent connections per user
- ✅ TypeScript support

## 🚀 Quick Start (5 minutes)

### Automated Setup

```bash
./setup-websocket.sh
```

### Manual Setup

1. **Backend Configuration**

   ```bash
   cd Backend
   echo "OPENAI_API_KEY=sk-your-key-here" >> .env
   pip install openai==1.52.0
   ```

2. **Frontend Configuration**

   ```bash
   cd Frontend
   echo "NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/chat" >> .env.local
   ```

3. **Start Services**

   ```bash
   # Terminal 1 - Backend
   cd Backend
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

   # Terminal 2 - Frontend
   cd Frontend
   npm run dev
   ```

4. **Test It**
   - Open http://localhost:3000
   - Log in
   - Create or open a conversation
   - Send a message and watch the AI respond in real-time! 🎉

## 📁 New Files

### Backend

```
Backend/
├── app/
│   ├── services/
│   │   └── openai_service.py          # OpenAI streaming integration
│   └── api/v1/endpoints/
│       ├── websocket.py                # Updated with OpenAI streaming
│       └── messages.py                 # NEW: Message fetching endpoint
└── requirements.txt                    # Updated with openai==1.52.0
```

### Frontend

```
Frontend/
├── hooks/
│   └── use-websocket.ts                # Updated WebSocket hook
├── components/
│   └── websocket-chat.tsx              # NEW: Ready-to-use chat component
└── app/(chat)/chat/[id]/
    └── ws-page.tsx                     # NEW: WebSocket page example
```

### Documentation

```
├── WEBSOCKET_INTEGRATION.md            # Quick start guide
├── WEBSOCKET_SETUP.md                  # Detailed documentation
└── setup-websocket.sh                  # Setup script
```

## 💻 Usage Examples

### Example 1: Using the Hook

```typescript
import { useWebSocket } from "@/hooks/use-websocket";

function MyChat() {
	const { messages, sendMessage, isConnected, isTyping } = useWebSocket({
		conversationId: "conversation-id",
		onMessage: (msg) => console.log("New message:", msg),
		onError: (err) => console.error("Error:", err),
	});

	return (
		<div>
			<div>Status: {isConnected ? "🟢" : "🔴"}</div>
			{isTyping && <div>AI is typing...</div>}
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

### Example 2: Using the Component

```typescript
import { WebSocketChat } from "@/components/websocket-chat";

function MyPage() {
	return (
		<WebSocketChat conversationId="conversation-id" initialMessages={[]} />
	);
}
```

## 🔧 Configuration

### Backend Environment Variables

```bash
# Required
OPENAI_API_KEY=sk-your-key-here

# Optional (with defaults)
OPENAI_MODEL=gpt-4o-mini
OPENAI_MAX_TOKENS=2048
OPENAI_TEMPERATURE=0.7
```

### Frontend Environment Variables

```bash
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/chat
```

## 📡 WebSocket Protocol

### Client → Server (Send Message)

```json
{
	"type": "chat",
	"data": {
		"conversation_id": "conv-uuid",
		"content": "Hello, how are you?"
	}
}
```

### Server → Client (Streaming Response)

```json
{
	"type": "response_chunk",
	"data": {
		"message_id": "msg-uuid",
		"conversation_id": "conv-uuid",
		"content": "Hello"
	}
}
```

See [WEBSOCKET_SETUP.md](./WEBSOCKET_SETUP.md) for complete protocol documentation.

## 🧪 Testing

### Test with cURL (Check Backend)

```bash
curl http://localhost:8000/docs
```

### Test with wscat

```bash
npm install -g wscat
wscat -c "ws://localhost:8000/ws/chat?token=YOUR_JWT_TOKEN"
> {"type": "chat", "data": {"conversation_id": "test", "content": "Hello!"}}
```

### Test in Browser Console

```javascript
const token = localStorage.getItem("access_token");
const ws = new WebSocket(`ws://localhost:8000/ws/chat?token=${token}`);
ws.onmessage = (e) => console.log("Received:", JSON.parse(e.data));
ws.onopen = () => {
	ws.send(
		JSON.stringify({
			type: "chat",
			data: { conversation_id: "test-123", content: "Hello!" },
		})
	);
};
```

## 🔍 Troubleshooting

### Backend not connecting

```bash
# Check if backend is running
curl http://localhost:8000/docs

# Check OpenAI key is set
cd Backend
python -c "from app.core.config import settings; print(settings.OPENAI_API_KEY[:10])"
```

### WebSocket connection fails

- Make sure you're logged in (JWT token required)
- Check browser console for errors
- Verify `NEXT_PUBLIC_WS_URL` is correct
- Check CORS settings in backend

### OpenAI not responding

- Verify API key is correct
- Check API key has credits: https://platform.openai.com/usage
- Review backend logs for errors

## 📚 Documentation

- [Quick Start Guide](./WEBSOCKET_INTEGRATION.md) - Get started in 5 minutes
- [Complete Setup Guide](./WEBSOCKET_SETUP.md) - Detailed documentation
- [Backend API Docs](http://localhost:8000/docs) - Interactive API documentation

## 🏗️ Architecture

```
┌─────────────┐                    ┌─────────────┐                    ┌─────────────┐
│   Next.js   │ ◄──WebSocket────►  │   FastAPI   │ ◄────HTTP──────►   │   OpenAI    │
│  Frontend   │                    │   Backend   │                    │     API     │
└─────────────┘                    └─────────────┘                    └─────────────┘
      │                                    │
      │                                    ▼
      ▼                            ┌─────────────┐
┌─────────────┐                    │ PostgreSQL  │
│   Browser   │                    │  Database   │
│ Local State │                    └─────────────┘
└─────────────┘
```

## 🔐 Security

- ✅ JWT authentication required
- ✅ User-specific conversations
- ✅ OpenAI API key stored server-side only
- ✅ Message validation
- ✅ CORS protection
- ✅ Rate limiting ready (see config)

**Production Checklist:**

- [ ] Use WSS (WebSocket Secure) instead of WS
- [ ] Set strong `SECRET_KEY` in backend
- [ ] Enable rate limiting
- [ ] Use HTTPS for all connections
- [ ] Rotate API keys regularly
- [ ] Monitor OpenAI usage

## 🎯 What's Included

### Backend Changes

✅ OpenAI service with streaming support  
✅ Updated WebSocket endpoint  
✅ Message history management  
✅ Error handling and logging  
✅ Environment configuration

### Frontend Changes

✅ Updated WebSocket hook  
✅ Ready-to-use chat component  
✅ Example page implementation  
✅ TypeScript types  
✅ Error handling

### Documentation

✅ Quick start guide  
✅ Complete setup documentation  
✅ Usage examples  
✅ Testing instructions  
✅ Troubleshooting guide

## 🚦 Getting Started

1. **Read**: [WEBSOCKET_INTEGRATION.md](./WEBSOCKET_INTEGRATION.md) for quick start
2. **Setup**: Run `./setup-websocket.sh` or follow manual steps
3. **Test**: Send a message and see real-time responses
4. **Customize**: Modify components to fit your needs
5. **Deploy**: Follow production checklist

## 🤝 Contributing

When working with WebSocket features:

- Test with multiple concurrent connections
- Handle disconnections gracefully
- Add proper error messages
- Update documentation
- Add tests

## 📞 Support

- Backend API Docs: http://localhost:8000/docs
- OpenAI Docs: https://platform.openai.com/docs
- FastAPI WebSocket: https://fastapi.tiangolo.com/advanced/websockets/

## 🎉 Success!

You now have a fully functional real-time chat system with OpenAI integration!

**Next Steps:**

- Customize the UI to match your design
- Add support for different OpenAI models
- Implement message reactions or editing
- Add file upload support
- Deploy to production

Happy coding! 🚀
