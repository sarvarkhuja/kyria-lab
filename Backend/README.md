# Offline Helper - FastAPI Backend

FastAPI backend with JWT authentication for the Offline Helper AI chat application.

## Features

- ✅ JWT Authentication (Access & Refresh Tokens)
- ✅ User Registration & Login
- ✅ Password Hashing (bcrypt)
- ✅ PostgreSQL Database with SQLAlchemy (Async)
- ✅ Alembic Database Migrations
- ✅ CORS Configuration
- ✅ RESTful API Endpoints
- ✅ Conversation Management
- ✅ WebSocket Support for Real-time Chat

## Tech Stack

- **FastAPI** - Modern, fast web framework
- **SQLAlchemy** - Async ORM
- **PostgreSQL** - Database
- **Alembic** - Database migrations
- **python-jose** - JWT token handling
- **passlib** - Password hashing
- **Pydantic** - Data validation

## Prerequisites

- Python 3.11+
- PostgreSQL 15+
- pip or poetry

## Installation

### 1. Clone the repository

```bash
cd Backend
```

### 2. Create virtual environment

```bash
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up PostgreSQL

Create a PostgreSQL database:

```bash
# Using psql
psql -U postgres
CREATE DATABASE chatbot_db;
CREATE USER chatbot_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE chatbot_db TO chatbot_user;
\q
```

### 5. Configure Environment Variables

Copy `.env.example` to `.env` and update the values:

```bash
cp .env.example .env
```

Edit `.env`:

```env
# Application
APP_NAME=Offline Helper API
DEBUG=True
ENVIRONMENT=development

# Server
HOST=0.0.0.0
PORT=8000
RELOAD=True

# Database
DATABASE_URL=postgresql+asyncpg://chatbot_user:your_password@localhost:5432/chatbot_db

# JWT Authentication - CHANGE THESE IN PRODUCTION!
SECRET_KEY=your-super-secret-key-change-this-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# CORS
CORS_ORIGINS=["http://localhost:3000"]

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=text
```

**Important**: Generate a secure SECRET_KEY for production:

```bash
openssl rand -hex 32
```

### 6. Run Database Migrations

```bash
# Create initial migration
alembic revision --autogenerate -m "Initial migration"

# Run migrations
alembic upgrade head
```

Alternatively, you can use the simple init script:

```bash
python -m app.db.init_db
```

### 7. Start the Server

```bash
# Development mode with auto-reload
python -m app.main

# Or using uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## API Documentation

Once the server is running, visit:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## API Endpoints

### Authentication

- `POST /api/v1/auth/token` - Login (OAuth2 format)
  - Request: `username` (email) and `password` as form data
  - Response: `access_token`, `refresh_token`

- `POST /api/v1/auth/register` - Register new user
  - Request: `username`, `email`, `password`, `full_name` (optional)
  - Response: User object

- `POST /api/v1/auth/refresh` - Refresh access token
  - Request: `refresh_token`
  - Response: New `access_token` and `refresh_token`

- `GET /api/v1/auth/me` - Get current user info
  - Requires: Bearer token
  - Response: User object

- `POST /api/v1/auth/logout` - Logout
  - Requires: Bearer token

### Conversations

- `GET /api/v1/conversations` - List conversations
  - Query params: `limit` (default: 20), `ending_before` (cursor)
  - Requires: Bearer token

- `GET /api/v1/conversations/{id}` - Get conversation by ID
  - Requires: Bearer token

- `POST /api/v1/conversations` - Create new conversation
  - Request: `title`, `visibility` (optional)
  - Requires: Bearer token

- `PATCH /api/v1/conversations/{id}` - Update conversation
  - Request: `title` and/or `visibility`
  - Requires: Bearer token

- `DELETE /api/v1/conversations/{id}` - Delete conversation
  - Requires: Bearer token

## Project Structure

```
Backend/
├── alembic/                # Database migrations
│   ├── versions/          # Migration files
│   ├── env.py            # Alembic environment config
│   └── script.py.mako    # Migration template
├── app/
│   ├── api/
│   │   ├── v1/
│   │   │   ├── endpoints/
│   │   │   │   ├── auth.py           # Authentication endpoints
│   │   │   │   ├── conversations.py  # Conversation endpoints
│   │   │   │   └── websocket.py      # WebSocket endpoints
│   │   │   └── router.py             # API router
│   │   └── deps.py                    # Dependencies (get_current_user)
│   ├── core/
│   │   ├── config.py                  # Application settings
│   │   └── security.py                # JWT & password utilities
│   ├── db/
│   │   ├── base.py                    # SQLAlchemy Base
│   │   ├── session.py                 # Database session
│   │   └── init_db.py                 # DB initialization script
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                    # User model
│   │   ├── conversation.py            # Conversation model
│   │   └── message.py                 # Message model
│   ├── schemas/
│   │   ├── auth.py                    # Auth schemas
│   │   ├── user.py                    # User schemas
│   │   └── conversation.py            # Conversation schemas
│   ├── utils/
│   │   └── logger.py                  # Logging configuration
│   └── main.py                        # FastAPI application
├── .env                               # Environment variables (create from .env.example)
├── .env.example                       # Example environment file
├── alembic.ini                        # Alembic configuration
├── requirements.txt                   # Python dependencies
└── README.md                          # This file
```

## Authentication Flow

### 1. Register a new user

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john",
    "email": "john@example.com",
    "password": "password123",
    "full_name": "John Doe"
  }'
```

### 2. Login

```bash
curl -X POST "http://localhost:8000/api/v1/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=john@example.com&password=password123"
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer"
}
```

### 3. Access protected endpoints

```bash
curl -X GET "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc..."
```

### 4. Refresh token

```bash
curl -X POST "http://localhost:8000/api/v1/auth/refresh" \
  -H "Content-Type: application/json" \
  -d '{
    "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc..."
  }'
```

## Development

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest
```

### Database Migrations

```bash
# Create a new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Show current revision
alembic current

# Show migration history
alembic history
```

### Code Formatting

```bash
# Install dev dependencies
pip install black isort

# Format code
black app/
isort app/
```

## Production Deployment

### Security Checklist

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Set `DEBUG=False`
- [ ] Set `ENVIRONMENT=production`
- [ ] Use strong database credentials
- [ ] Configure proper CORS origins
- [ ] Enable HTTPS
- [ ] Set up rate limiting
- [ ] Configure proper logging
- [ ] Use environment variables for secrets (never commit .env)

### Docker Deployment

```bash
# Build image
docker build -t offline-helper-backend .

# Run container
docker run -d \
  -p 8000:8000 \
  --env-file .env \
  --name offline-helper-api \
  offline-helper-backend
```

### Using Docker Compose

```bash
docker-compose up -d
```

## Troubleshooting

### Database Connection Issues

1. Ensure PostgreSQL is running:
   ```bash
   # macOS
   brew services list

   # Linux
   sudo systemctl status postgresql
   ```

2. Check database credentials in `.env`

3. Test connection:
   ```bash
   psql -U chatbot_user -d chatbot_db
   ```

### Migration Issues

If you encounter migration errors:

```bash
# Reset database (⚠️ This will delete all data!)
alembic downgrade base
alembic upgrade head
```

### Import Errors

Ensure you're in the Backend directory and virtual environment is activated:

```bash
cd Backend
source venv/bin/activate  # or venv\Scripts\activate on Windows
```

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests
4. Submit a pull request

## License

MIT License

## Support

For issues and questions, please open an issue on GitHub.
