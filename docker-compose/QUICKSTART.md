# Quick Start Guide

## Starting the Application

### Option 1: Interactive Script (Recommended)

```bash
./start.sh
```

This provides an interactive menu with options:
1. **Build and start the application** - Fresh build without test data
2. **Build and start with test data** - Includes sample menu, users, and orders
3. **Start the application** - Use existing images
4. **Stop the application** - Stop services but keep data
5. **Stop and remove all data** - Complete cleanup including database
6. **View logs** - Monitor real-time logs
7. **Exit**

### Option 2: Direct Docker Commands

```bash
# Build and start (production mode)
docker compose up --build -d

# Build and start with test data (development mode)
SEED_DATABASE=true docker compose up --build -d

# Stop services
docker compose down

# Stop and remove all data
docker compose down -v

# View logs
docker compose logs -f
```

## Access Points

Once running:
- **Frontend**: http://localhost:8080
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## Default Credentials

### Without Test Data
- Username: `admin`
- Password: `admin123`

### With Test Data (option 2)
Multiple test users are available:

| Username  | Password     | Role     |
|-----------|--------------|----------|
| admin     | admin123     | Admin    |
| manager1  | manager123   | Manager  |
| cashier1  | cashier123   | Cashier  |
| cook1     | cook123      | Cook     |
| waiter1   | waiter123    | Waiter   |

See [backend/DATABASE_SEEDING.md](backend/DATABASE_SEEDING.md) for complete list.

## Database Seeding

### What is Database Seeding?

Database seeding populates your database with test data including:
- Sample menu items (appetizers, main courses, desserts)
- Test user accounts for each role
- Example orders and transactions
- Corporate order samples
- Employee records

### When to Use Seeding

✅ **Use seeding (option 2) for:**
- Development and testing
- Demos and presentations
- Learning the system
- UI/UX testing

❌ **Don't use seeding for:**
- Production deployments
- When you want to start with clean data
- After initial development is complete

### Manual Seeding Control

Edit the `.env` file:
```bash
# Enable seeding
SEED_DATABASE=true

# Disable seeding (default)
SEED_DATABASE=false
```

Then run:
```bash
docker compose up --build -d
```

## Common Commands

```bash
# Check service status
docker compose ps

# View specific service logs
docker compose logs backend
docker compose logs frontend

# Restart a service
docker compose restart backend

# Execute command in container
docker compose exec backend python src/create_admin.py

# Access backend shell
docker compose exec backend bash

# Database backup
docker compose exec backend sqlite3 /app/src/data/spasinnya.db .dump > backup.sql
```

## Troubleshooting

### Ports Already in Use

If you get port conflicts, edit `docker-compose.yml` and change:
```yaml
ports:
  - "9000:8000"  # Backend on port 9000 instead of 8000
  - "9080:80"    # Frontend on port 9080 instead of 8080
```

### Reset Everything

```bash
# Complete reset
docker compose down -v
docker system prune -f
./start.sh  # Choose option 1 or 2
```

### View Full Logs

```bash
# All services
docker compose logs -f

# Last 100 lines
docker compose logs --tail=100

# Only errors
docker compose logs | grep -i error
```

## Documentation

- **[README.md](README.md)** - Project overview
- **[DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md)** - Complete Docker guide
- **[backend/DATABASE_SEEDING.md](backend/DATABASE_SEEDING.md)** - Seeding details
- **[backend/README.md](backend/README.md)** - Backend documentation
- **[frontend/README.md](frontend/README.md)** - Frontend documentation

## Next Steps

1. Start the application using `./start.sh`
2. Choose option 2 to start with test data (recommended for first run)
3. Open http://localhost:8080 in your browser
4. Login with test credentials
5. Explore the different user interfaces based on roles

For production deployment, see [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md#production-deployment).
