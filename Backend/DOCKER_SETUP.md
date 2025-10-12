# Docker Commands

### 1. Start the Database and Redis containers

```bash
cd "/Users/aki/Documents/GitHub/Offline Helper/Backend"
docker-compose up -d postgres redis

docker-compose down backend
docker-compose build backend
docker-compose up -d backend
```

### 2. Initialize the Database

Run the initialization script **inside the Docker container**:

```bash
docker-compose run --rm backend bash -c "./scripts/init_db.sh"
```

### 3. Start All Services

```bash
docker-compose up -d
```

### 4. Check Container Status

```bash
docker-compose ps
```

## Default Admin Credentials

After initialization, you can login with:

- **Username**: `admin`
- **Email**: `admin@example.com`
- **Password**: `admin123`

⚠️ **Important**: Change the password after first login!

## Useful Commands

### View Backend Logs

```bash
docker-compose logs -f backend
```

### Stop All Services

```bash
docker-compose down
```

### Reset Database (⚠️ Deletes all data)

```bash
docker-compose run --rm backend bash -c "./scripts/init_db.sh --reset"
```

### Access Backend Shell

```bash
docker-compose exec backend bash
```

## API Endpoints

- **API Base URL**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Services

- **Backend**: http://localhost:8000
- **PostgreSQL**: localhost:5432
- **Redis**: localhost:6379

## Troubleshooting

### Database Connection Issues

If you get database connection errors, ensure:

1. PostgreSQL container is running and healthy: `docker-compose ps`
2. Database credentials in `docker-compose.yml` match those in your `.env` file

### Module Not Found Errors

These usually indicate you're running commands on the host instead of in the container. Always use:

```bash
docker-compose run --rm backend bash -c "your-command-here"
```

### Port Already in Use

If ports 8000, 5432, or 6379 are in use:

1. Check for existing processes: `lsof -i :8000`
2. Stop conflicting services or modify ports in `docker-compose.yml`
