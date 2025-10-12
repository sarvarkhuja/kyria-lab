# Database Initialization Scripts

This directory contains scripts for initializing and managing the database.

## Scripts

### `init_db.py`

Python script for database initialization and superuser creation.

**Usage:**

```bash
# Basic initialization (creates tables and default superuser)
python scripts/init_db.py

# With custom superuser credentials
python scripts/init_db.py --username myuser --email user@example.com --password mypassword

# Reset database (WARNING: Deletes all data!)
python scripts/init_db.py --reset
```

**Options:**

- `--reset`: Drop all tables and recreate them (WARNING: All data will be lost!)
- `--username`: Superuser username (default: admin)
- `--email`: Superuser email (default: admin@example.com)
- `--password`: Superuser password (default: admin123)
- `--full-name`: Superuser full name (default: System Administrator)

**Environment Variables:**

You can also use environment variables to set superuser credentials:

- `ADMIN_USERNAME`: Superuser username
- `ADMIN_EMAIL`: Superuser email
- `ADMIN_PASSWORD`: Superuser password
- `ADMIN_FULL_NAME`: Superuser full name

### `init_db.sh`

Shell script wrapper for Docker environments. Waits for the database to be ready before running initialization.

**Usage:**

```bash
# Run in Docker container
docker-compose exec backend bash scripts/init_db.sh

# Or during container startup
docker-compose run --rm backend bash scripts/init_db.sh

# With custom credentials
docker-compose exec backend bash scripts/init_db.sh --username admin2 --email admin2@example.com --password securepass
```

## Docker Integration

### Initialize database in Docker

1. Start the services:
   ```bash
   docker-compose up -d postgres redis
   ```

2. Run the initialization script:
   ```bash
   docker-compose run --rm backend python scripts/init_db.py
   ```

3. Start the backend:
   ```bash
   docker-compose up -d backend
   ```

### Using docker-compose exec (when container is running)

```bash
docker-compose exec backend python scripts/init_db.py
```

## Default Superuser Credentials

**WARNING: Change these credentials in production!**

- Username: `admin`
- Email: `admin@example.com`
- Password: `admin123`

## Security Best Practices

1. **Change default credentials**: Always change the default superuser credentials after initialization
2. **Use environment variables**: In production, use environment variables to set secure credentials
3. **Strong passwords**: Use strong, unique passwords for all accounts
4. **Regular updates**: Regularly update passwords and rotate credentials

## Examples

### Example 1: Create superuser with custom credentials

```bash
python scripts/init_db.py \
  --username superadmin \
  --email admin@mycompany.com \
  --password "MySecureP@ssw0rd!" \
  --full-name "Super Administrator"
```

### Example 2: Initialize in Docker with environment variables

```bash
docker-compose run --rm \
  -e ADMIN_USERNAME=myadmin \
  -e ADMIN_EMAIL=admin@example.com \
  -e ADMIN_PASSWORD=securepassword \
  backend python scripts/init_db.py
```

### Example 3: Reset database (development only)

```bash
# WARNING: This will delete all data!
python scripts/init_db.py --reset
```

## Troubleshooting

### Database connection fails

- Ensure the database service is running
- Check `DATABASE_URL` environment variable
- Verify database credentials

### Superuser already exists

If you see "User with email already exists", the superuser has already been created. You can:

1. Use a different email with `--email` flag
2. Reset the database with `--reset` (WARNING: deletes all data)
3. Manually delete the user from the database

### Permission denied

Make sure the scripts are executable:

```bash
chmod +x scripts/init_db.py
chmod +x scripts/init_db.sh
```

## Database Schema

The initialization script creates the following tables:

- `users`: User accounts and authentication
- `conversations`: Chat conversations
- `messages`: Individual chat messages

For more details, see the model definitions in `app/models/`.
