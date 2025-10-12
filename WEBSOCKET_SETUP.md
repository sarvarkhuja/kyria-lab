# WebSocket Setup Guide

This guide explains how to set up and use the WebSocket connection between the FastAPI backend and Next.js frontend for real-time chat with OpenAI.

## Overview

The WebSocket implementation provides real-time streaming of OpenAI responses to the frontend. When a user sends a message:

1. Frontend sends the message via WebSocket
2. Backend saves the message to the database
3. Backend retrieves conversation history
4. Backend streams the OpenAI response back to the frontend in real-time
5. Frontend displays the streaming response

## Backend Setup

### 1. Install Dependencies

```bash
cd Backend
pip install -r requirements.txt
```

The key new dependency is `openai==1.52.0`.

### 2. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env
```

**Important**: Add your OpenAI API key to the `.env` file:

```bash
OPENAI_API_KEY=sk-your-openai-api-key-here
```

You can get an API key from: https://platform.openai.com/api-keys

Optional OpenAI configuration:

```bash
OPENAI_MODEL=gpt-4o-mini          # Model to use (gpt-4o-mini, gpt-4, gpt-3.5-turbo, etc.)
OPENAI_MAX_TOKENS=2048            # Maximum tokens in response
OPENAI_TEMPERATURE=0.7            # Response creativity (0-2)
```

### 3. Start the Backend

```bash
cd Backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Frontend Setup

### 1. Install Dependencies

```bash
cd Frontend
npm install
```

### 2. Configure Environment Variables

Copy the example environment file:

```bash
cp .env.example .env.local
```

Configure the WebSocket URL:

```bash
NEXT_PUBLIC_WS_URL=ws://localhost:8000/ws/chat
```

### 3. Start the Frontend

```bash
cd Frontend
npm run dev
```

## Using the WebSocket Chat

### Backend WebSocket Endpoint

**Endpoint**: `ws://localhost:8000/ws/chat`

**Authentication**: JWT token passed as query parameter

```
ws://localhost:8000/ws/chat?token=your-jwt-token
```

### Message Protocol

#### Client to Server (Send Message)

```json
{
	"type": "chat",
	"data": {
		"conversation_id": "conv-uuid",
		"content": "Hello, how are you?"
	}
}
```

#### Server to Client Messages

1. **System Message** (connection confirmation)

```json
{
	"type": "system",
	"data": {
		"message": "Connected to chat server",
		"level": "info"
	},
	"timestamp": "2025-10-11T12:00:00.000Z"
}
```

2. **User Message Confirmation**

```json
{
	"type": "chat",
	"data": {
		"message_id": "msg-uuid",
		"conversation_id": "conv-uuid",
		"content": "Hello, how are you?",
		"role": "user",
		"created_at": "2025-10-11T12:00:00.000Z"
	},
	"timestamp": "2025-10-11T12:00:00.000Z"
}
```

3. **Response Start**

```json
{
	"type": "response_start",
	"data": {
		"conversation_id": "conv-uuid"
	},
	"timestamp": "2025-10-11T12:00:00.000Z"
}
```

4. **Response Chunk** (streaming)

```json
{
	"type": "response_chunk",
	"data": {
		"message_id": "msg-uuid",
		"conversation_id": "conv-uuid",
		"content": "Hello"
	},
	"timestamp": "2025-10-11T12:00:00.000Z"
}
```

5. **Response End**

```json
{
	"type": "response_end",
	"data": {
		"message_id": "msg-uuid",
		"conversation_id": "conv-uuid"
	},
	"timestamp": "2025-10-11T12:00:00.000Z"
}
```

6. **Error**

```json
{
	"type": "error",
	"data": {
		"error": "Error message",
		"code": "ERROR_CODE"
	},
	"timestamp": "2025-10-11T12:00:00.000Z"
}
```

## Frontend Usage

### Using the WebSocket Hook

```typescript
import { useWebSocket } from "@/hooks/use-websocket";

function ChatComponent() {
	const conversationId = "your-conversation-id";

	const { messages, sendMessage, isConnected, isTyping } = useWebSocket({
		conversationId,
		onMessage: (message) => {
			console.log("New message:", message);
		},
		onError: (error) => {
			console.error("Error:", error);
		},
	});

	const handleSend = () => {
		sendMessage("Hello, OpenAI!");
	};

	return (
		<div>
			<div>Status: {isConnected ? "Connected" : "Disconnected"}</div>
			<div>Typing: {isTyping ? "Yes" : "No"}</div>

			<div>
				{messages.map((msg) => (
					<div key={msg.id}>
						<strong>{msg.role}:</strong> {msg.content}
					</div>
				))}
			</div>

			<button onClick={handleSend}>Send Message</button>
		</div>
	);
}
```

## Testing the WebSocket Connection

### 1. Using WebSocket Client

You can test using a WebSocket client like `wscat`:

```bash
npm install -g wscat

# Replace TOKEN with your JWT token
wscat -c "ws://localhost:8000/ws/chat?token=TOKEN"

# Send a message
> {"type": "chat", "data": {"conversation_id": "conv-id", "content": "Hello!"}}
```

### 2. Using the Frontend

1. Start both backend and frontend servers
2. Log in to the application
3. Create or open a conversation
4. Send a message
5. Watch the OpenAI response stream in real-time

## Architecture

```
┌─────────────┐                    ┌─────────────┐                    ┌─────────────┐
│   Next.js   │ ◄──WebSocket────►  │   FastAPI   │ ◄────HTTP──────►   │   OpenAI    │
│  Frontend   │                    │   Backend   │                    │     API     │
└─────────────┘                    └─────────────┘                    └─────────────┘
      │                                    │
      │                                    │
      ▼                                    ▼
┌─────────────┐                    ┌─────────────┐
│ Local State │                    │  PostgreSQL │
│   Browser   │                    │  Database   │
└─────────────┘                    └─────────────┘
```

### Flow:

1. User types message in Next.js frontend
2. Frontend sends message via WebSocket to FastAPI
3. FastAPI saves message to PostgreSQL
4. FastAPI retrieves conversation history from database
5. FastAPI sends conversation to OpenAI API
6. OpenAI streams response back to FastAPI
7. FastAPI streams chunks to frontend via WebSocket
8. Frontend displays streaming response in real-time
9. FastAPI saves complete response to database

## Key Features

- ✅ Real-time bidirectional communication
- ✅ Streaming OpenAI responses
- ✅ Automatic reconnection on disconnect
- ✅ JWT authentication
- ✅ Message persistence in database
- ✅ Conversation history support
- ✅ Error handling and logging
- ✅ Multiple concurrent connections per user

## Troubleshooting

### Backend Issues

**WebSocket not connecting**

- Check if backend is running: `http://localhost:8000/docs`
- Verify JWT token is valid
- Check CORS settings in `Backend/app/core/config.py`

**OpenAI errors**

- Verify `OPENAI_API_KEY` is set correctly in `.env`
- Check API key has credits: https://platform.openai.com/usage
- Review logs in backend console

### Frontend Issues

**"No access token found"**

- Make sure you're logged in
- Check localStorage has `access_token`

**WebSocket disconnecting**

- Check backend logs for errors
- Verify network connectivity
- Check browser console for errors

**Messages not streaming**

- Verify conversation_id is valid
- Check backend logs for OpenAI errors
- Verify OpenAI API key is working

## Next Steps

- [ ] Add support for image attachments
- [ ] Implement message editing
- [ ] Add typing indicators
- [ ] Support multiple models (GPT-4, Claude, etc.)
- [ ] Add rate limiting per user
- [ ] Implement message reactions
- [ ] Add conversation export

## Security Notes

- Always use WSS (WebSocket Secure) in production
- Never expose OpenAI API keys in frontend
- Implement rate limiting to prevent abuse
- Validate all inputs on the backend
- Use environment variables for sensitive data
- Implement proper CORS policies

## Support

For issues or questions, please refer to:

- Backend API docs: http://localhost:8000/docs
- OpenAI API docs: https://platform.openai.com/docs
- FastAPI WebSocket docs: https://fastapi.tiangolo.com/advanced/websockets/
