# Spasinnya Food System

A comprehensive food service management system for restaurants, including Point of Sale (POS), corporate ordering, and kitchen management functionalities.

## Overview

The Spasinnya Food System is a full-stack web application consisting of:

- **Backend**: FastAPI-based REST API with SQLite database
- **Frontend**: Modern JavaScript SPA with role-based interfaces

### Features

- 🔐 **Authentication & Authorization**: Role-based access control (Admin, Manager, Chef, Cashier, Corporate Client)
- 🍽️ **Menu Management**: Complete menu CRUD operations with categories
- 🛒 **Point of Sale (POS)**: Fast order processing for restaurant sales
- 🏢 **Corporate Orders**: Bulk ordering system for business clients
- 👨‍🍳 **Kitchen Management**: Order tracking and preparation workflow
- 📊 **Dashboard**: Analytics and reporting capabilities
- 👥 **Employee Management**: Staff administration and role assignment

## Quick Start

### Using Docker (Recommended)

1. **Clone the repository**
```bash
cd sources/
```

2. **Configure environment** (optional)
```bash
cp .env.example .env
# Edit .env with your preferred settings
```

3. **Build and run**
```bash
docker compose up --build
```

4. **Access the application**
- Frontend: http://localhost:8080
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

5. **Default credentials**
- Username: `admin`
- Password: `admin123`

**⚠️ Change default credentials in production!**

### Manual Setup

See individual service documentation:
- [Backend Setup](backend/README.md)
- [Frontend Setup](frontend/README.md)

## Documentation

- **[Docker Deployment Guide](DOCKER_DEPLOYMENT.md)** - Complete Docker setup and operations
- **[Backend Documentation](backend/README.md)** - API development and testing
- **[Frontend Documentation](frontend/README.md)** - Frontend architecture and integration
- **[API Integration](backend/docs/integrations/README.md)** - API endpoints and TypeScript types

## Architecture

### System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     Client Browser                       │
│                    (localhost:8080)                      │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP
                         ↓
┌─────────────────────────────────────────────────────────┐
│                    Frontend (Nginx)                      │
│  • Static HTML/CSS/JS                                   │
│  • Role-based UI Components                             │
│  • API Client                                           │
└────────────────────────┬────────────────────────────────┘
                         │ REST API
                         ↓
┌─────────────────────────────────────────────────────────┐
│                  Backend (FastAPI)                       │
│  • Authentication & Authorization                        │
│  • Business Logic                                       │
│  • Data Validation                                      │
└────────────────────────┬────────────────────────────────┘
                         │ ORM (SQLAlchemy)
                         ↓
┌─────────────────────────────────────────────────────────┐
│                   Database (SQLite)                      │
│  • Users & Roles                                        │
│  • Menu Items                                           │
│  • Orders & Corporate Orders                            │
│  • Employees                                            │
└─────────────────────────────────────────────────────────┘
```

### Technology Stack

**Backend:**
- Python 3.11
- FastAPI
- SQLAlchemy 2.0
- Pydantic
- JWT Authentication
- SQLite Database

**Frontend:**
- Vanilla JavaScript (ES6+)
- HTML5 & CSS3
- Nginx Web Server

**DevOps:**
- Docker & Docker Compose
- Multi-stage builds
- Health checks
- Volume persistence

## Project Structure

```
sources/
├── docker compose.yml          # Main orchestration file
├── .env.example               # Environment configuration template
├── DOCKER_DEPLOYMENT.md       # Docker deployment guide
│
├── backend/                   # Backend service
│   ├── src/                  # Source code
│   │   ├── main.py          # FastAPI application
│   │   ├── config.py        # Configuration
│   │   ├── model/           # Data models
│   │   ├── service/         # Business logic
│   │   ├── web/             # API routes
│   │   ├── data/            # Database
│   │   └── test/            # Test suite
│   ├── docs/                # Backend documentation
│   ├── Dockerfile           # Backend container
│   ├── requirements.txt     # Python dependencies
│   └── README.md            # Backend guide
│
└── frontend/                 # Frontend service
    ├── index.html           # Main HTML file
    ├── js/                  # JavaScript modules
    │   ├── app.js          # Main application
    │   ├── api.js          # API client
    │   ├── auth.js         # Authentication
    │   ├── pos.js          # POS interface
    │   ├── corporate.js    # Corporate orders
    │   └── ...
    ├── css/                 # Stylesheets
    ├── Dockerfile           # Frontend container
    └── README.md            # Frontend guide
```

## Development

### Local Development

```bash
# Start services
docker compose up

# View logs
docker compose logs -f

# Run backend tests
docker compose exec backend pytest

# Access backend shell
docker compose exec backend bash
```

### Testing

The backend includes comprehensive test coverage:

```bash
# Run all tests
docker compose exec backend pytest

# Run with coverage
docker compose exec backend pytest --cov=src

# Run specific test types
docker compose exec backend pytest src/test/unit/
docker compose exec backend pytest src/test/integration/
docker compose exec backend pytest src/test/e2e/
```

## API Documentation

When the backend is running, interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## User Roles

| Role | Description | Capabilities |
|------|-------------|--------------|
| **Admin** | System administrator | Full system access, user management |
| **Manager** | Restaurant manager | Orders, menu, reports, employee management |
| **Chef** | Kitchen staff | View and manage orders in kitchen queue |
| **Cashier** | POS operator | Create and process POS orders |
| **Corporate Client** | Business customer | Place and track corporate orders |

## Deployment

### Production Checklist

Before deploying to production:

- [ ] Change `SECRET_KEY` to a strong random value
- [ ] Update `ADMIN_USERNAME` and `ADMIN_PASSWORD`
- [ ] Set `DEBUG=false`
- [ ] Set `SEED_DATABASE=false`
- [ ] Configure HTTPS/TLS (use reverse proxy)
- [ ] Set up database backups
- [ ] Configure firewall rules
- [ ] Review security settings
- [ ] Set up monitoring and logging

See [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md) for detailed production deployment guide.

## Environment Variables

Key configuration options (see `.env.example` for all options):

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | dev-secret-key... | JWT secret (change in production!) |
| `ADMIN_USERNAME` | admin | Default admin username |
| `ADMIN_PASSWORD` | admin123 | Default admin password |
| `DEBUG` | false | Enable debug mode |
| `SEED_DATABASE` | false | Populate with test data |
| `APP_VERSION` | 0.3.9 | Backend version |
| `FRONTEND_VERSION` | 0.3.15 | Frontend version |

## Troubleshooting

### Common Issues

**Port conflicts:**
```bash
# Check ports
sudo lsof -i :8000
sudo lsof -i :8080

# Modify ports in docker compose.yml if needed
```

**Database issues:**
```bash
# Reset database
docker compose down -v
docker compose up --build
```

**View logs:**
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f backend
docker compose logs -f frontend
```

See [DOCKER_DEPLOYMENT.md](DOCKER_DEPLOYMENT.md#troubleshooting) for more troubleshooting steps.

## Contributing

1. Follow existing code style
2. Write tests for new features
3. Update documentation
4. Ensure all tests pass before committing

## License

[Specify your license here]

## Support

For detailed documentation:
- Backend: `backend/README.md` and `backend/docs/`
- Frontend: `frontend/README.md`
- Docker: `DOCKER_DEPLOYMENT.md`
- API Reference: http://localhost:8000/docs (when running)

## Version History

- **v0.3.9** - Current backend version
- **v0.3.15** - Current frontend version

For detailed changelog, see:
- [Backend Changelog](backend/docs/CHANGELOG.md)
