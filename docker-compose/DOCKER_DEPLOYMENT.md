# Docker Deployment Guide

This guide explains how to build and run the Spasinnya Food System using Docker Compose.

## Overview

The application consists of two main services:
- **Backend**: FastAPI-based REST API (Python 3.11)
- **Frontend**: Nginx-served static web application

Both services are orchestrated using a single `docker compose.yml` file at the root of the project.

## Prerequisites

- Docker Engine 20.10.0 or later
- Docker Compose 2.0.0 or later
- At least 2GB of free disk space
- Ports 8000 and 8080 available on your host machine

## Project Structure

```
sources/
├── docker compose.yml          # Main orchestration file
├── backend/                    # Backend service source code
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── src/
│   └── ...
└── frontend/                   # Frontend service source code
    ├── Dockerfile
    ├── index.html
    ├── js/
    ├── css/
    └── ...
```

## Quick Start

### 1. Build and Start All Services

From the root directory (`sources/`):

```bash
docker compose up --build
```

This command will:
- Build the backend Docker image
- Build the frontend Docker image
- Create a shared network (`spasinnya-network`)
- Start both services
- Create persistent volumes for the database

### 2. Start Services in Detached Mode

To run in the background:

```bash
docker compose up -d --build
```

### 3. Access the Application

- **Frontend**: http://localhost:8080
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## Configuration

### Environment Variables

Create a `.env` file in the root directory to customize settings:

```env
# Application Version
APP_VERSION=0.3.9
FRONTEND_VERSION=0.3.15

# Security Settings (CHANGE IN PRODUCTION!)
SECRET_KEY=your-secret-key-here
ADMIN_USERNAME=admin
ADMIN_PASSWORD=secure-password-here

# Application Settings
DEBUG=false
SEED_DATABASE=false
```

### Available Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_VERSION` | 0.3.9 | Backend application version |
| `FRONTEND_VERSION` | 0.3.15 | Frontend application version |
| `SECRET_KEY` | dev-secret-key-change-in-production | JWT secret key |
| `ADMIN_USERNAME` | admin | Default admin username |
| `ADMIN_PASSWORD` | admin123 | Default admin password |
| `DEBUG` | false | Enable debug mode |
| `SEED_DATABASE` | false | Populate database with test data |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | 30 | JWT token expiration time |

## Docker Compose Commands

### Build Services

```bash
# Build all services
docker compose build

# Build a specific service
docker compose build backend
docker compose build frontend

# Build with no cache
docker compose build --no-cache
```

### Start/Stop Services

```bash
# Start services
docker compose up

# Start in detached mode
docker compose up -d

# Stop services
docker compose down

# Stop and remove volumes
docker compose down -v
```

### View Logs

```bash
# View all logs
docker compose logs

# Follow logs in real-time
docker compose logs -f

# View specific service logs
docker compose logs backend
docker compose logs frontend

# Tail last 100 lines
docker compose logs --tail=100
```

### Service Management

```bash
# List running containers
docker compose ps

# Restart a service
docker compose restart backend

# Stop a specific service
docker compose stop frontend

# Start a specific service
docker compose start frontend

# Execute command in running container
docker compose exec backend python src/create_admin.py
```

## Data Persistence

### Database Volume

The backend database is persisted using a named Docker volume (`db-data`). This ensures that your data survives container restarts.

```bash
# List volumes
docker volume ls

# Inspect database volume
docker volume inspect sources_db-data

# Backup database
docker compose exec backend sqlite3 /app/src/data/spasinnya.db .dump > backup.sql
```

### Logs

Backend logs are mounted to `./backend/logs` on the host machine for easy access and persistence.

## Network Architecture

Both services communicate over a shared Docker bridge network (`spasinnya-network`):

```
┌─────────────────────────────────────────────┐
│           Docker Host (localhost)            │
│                                             │
│  ┌──────────────────────────────────────┐  │
│  │    spasinnya-network (bridge)        │  │
│  │                                      │  │
│  │  ┌────────────┐    ┌─────────────┐  │  │
│  │  │  Backend   │    │  Frontend   │  │  │
│  │  │   :8000    │◄───┤    :80      │  │  │
│  │  └─────┬──────┘    └──────┬──────┘  │  │
│  └────────┼──────────────────┼─────────┘  │
│           │                  │            │
│      Port 8000          Port 8080         │
└───────────┼──────────────────┼────────────┘
            │                  │
         External            External
```

The frontend depends on the backend being healthy before starting.

## Health Checks

The backend includes a health check that:
- Runs every 30 seconds
- Has a 10-second timeout
- Allows 3 retries before marking unhealthy
- Waits 10 seconds after container start

Access health endpoint:
```bash
curl http://localhost:8000/health
```

## Production Deployment

### Security Checklist

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Change `ADMIN_USERNAME` and `ADMIN_PASSWORD`
- [ ] Set `DEBUG=false`
- [ ] Set `SEED_DATABASE=false`
- [ ] Use environment-specific `.env` files
- [ ] Enable HTTPS/TLS termination (use reverse proxy)
- [ ] Configure firewall rules
- [ ] Set up regular database backups
- [ ] Review and restrict container permissions

### Recommended Production Setup

1. **Use a reverse proxy** (e.g., Nginx, Traefik) for HTTPS termination
2. **Add resource limits** to docker compose.yml:

```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 512M
```

3. **Enable logging drivers**:

```yaml
services:
  backend:
    logging:
      driver: "json-file"
      options:
        max-size: "10m"
        max-file: "3"
```

4. **Use Docker secrets** for sensitive data instead of environment variables

## Troubleshooting

### Port Already in Use

If ports 8000 or 8080 are already in use, modify the port mappings in `docker compose.yml`:

```yaml
ports:
  - "9000:8000"  # Use port 9000 on host instead of 8000
```

### Backend Fails to Start

1. Check logs: `docker compose logs backend`
2. Verify database directory permissions
3. Ensure all environment variables are set correctly

### Frontend Cannot Connect to Backend

1. Verify both services are on the same network: `docker network inspect sources_spasinnya-network`
2. Check backend health: `curl http://localhost:8000/health`
3. Review frontend JavaScript API configuration in `frontend/js/config.js`

### Database Corruption

1. Stop all services: `docker compose down`
2. Backup current database: `docker volume inspect sources_db-data`
3. Remove volume: `docker compose down -v`
4. Restart with fresh database: `docker compose up --build`

### Slow Build Times

Use BuildKit for faster builds:

```bash
DOCKER_BUILDKIT=1 docker compose build
```

Or enable globally in `/etc/docker/daemon.json`:

```json
{
  "features": {
    "buildkit": true
  }
}
```

## Maintenance

### Update Application

```bash
# Pull latest changes
git pull

# Rebuild and restart
docker compose up -d --build

# Remove old images
docker image prune
```

### Database Backup

```bash
# Backup
docker compose exec backend sqlite3 /app/src/data/spasinnya.db .dump > backup_$(date +%Y%m%d).sql

# Restore
docker compose exec -T backend sqlite3 /app/src/data/spasinnya.db < backup_20260223.sql
```

### View Resource Usage

```bash
# Real-time stats
docker stats

# Disk usage
docker system df
```

### Clean Up

```bash
# Remove stopped containers
docker compose down

# Remove all (including volumes)
docker compose down -v

# Remove orphaned images
docker image prune -a

# Full cleanup (use with caution)
docker system prune -a --volumes
```

## Development Workflow

### Hot Reload Development

For development with live code updates:

```yaml
# Add to backend service in docker compose.yml
volumes:
  - ./backend/src:/app/src:ro  # Mount source as read-only
environment:
  - DEBUG=true
```

### Running Tests

```bash
# Run backend tests
docker compose exec backend pytest

# Run with coverage
docker compose exec backend pytest --cov=src

# Run specific test file
docker compose exec backend pytest src/test/test_api.py
```

## Additional Resources

- [Backend Documentation](backend/README.md)
- [Frontend Documentation](frontend/README.md)
- [API Documentation](http://localhost:8000/docs) (when backend is running)
- [Docker Compose Documentation](https://docs.docker.com/compose/)

## Support

For issues and questions:
1. Check the logs: `docker compose logs`
2. Review the troubleshooting section above
3. Consult service-specific documentation in `backend/` and `frontend/` directories

## License

See individual service directories for license information.
