# Environment Variables Setup

## Required Environment Variables

Create a `.env.local` file in the `Frontend` directory with the following variables:

### Backend API Configuration

```bash
# Local Development
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
```

### Production Configuration

```bash
# Production
NEXT_PUBLIC_API_URL=https://your-production-api.com
NEXT_PUBLIC_WS_URL=wss://your-production-api.com
```

## Setup Instructions

1. Copy the example configuration:

```bash
cat > .env.local << EOF
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
EOF
```

2. Update the URLs to match your backend configuration

3. Restart the development server:

```bash
npm run dev
```

## Environment Variable Details

| Variable              | Description          | Required | Default                 |
| --------------------- | -------------------- | -------- | ----------------------- |
| `NEXT_PUBLIC_API_URL` | Backend API base URL | Yes      | `http://localhost:8000` |
| `NEXT_PUBLIC_WS_URL`  | WebSocket server URL | Yes      | `ws://localhost:8000`   |

## Notes

- All variables prefixed with `NEXT_PUBLIC_` are exposed to the browser
- Never commit `.env.local` to version control
- Use `.env.local` for local development only
- For production, set environment variables in your deployment platform (Vercel, Netlify, etc.)

## Testing Configuration

To verify your environment variables are loaded correctly:

```bash
npm run dev
```

Then check the browser console or network tab to ensure requests are being made to the correct backend URL.
