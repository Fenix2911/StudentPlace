# StudentAppFA - Student Management API

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136+-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15-336791.svg)](https://www.postgresql.org/)

A comprehensive application for managing students, universities, and academic events. Built with modern technologies: FastAPI, SQLModel, PostgreSQL, and Docker.

## ? Table of Contents

- [Overview](#overview)
- [Tech Stack](#tech-stack)
- [Requirements](#requirements)
- [Installation](#installation)
- [Database Setup](#database-setup)
- [Running](#running)
- [Project Structure](#project-structure)
- [API Endpoints](#api-endpoints)
- [Development](#development)
- [Known Issues](#known-issues)
- [Contributing](#contributing)

## Overview

**StudentAppFA** is a comprehensive API for managing:
- ??? **Students** - registration, profiles, contact details
- ? **Universities** - domains, assigned students
- ? **Events** - conferences, workshops, academic events
- ? **Attendance** - enrolling students in events

### Key Features
? Authentication and authorization (JWT)  
? RESTful API with OpenAPI documentation  
? Database migrations (Alembic)  
? CORS configured for frontends  
? Docker Compose for quick start  
? Data validation with Pydantic  
? PostgreSQL with UUID v7  

## Tech Stack

| Component | Technology | Version |
|-----------|------------|---------|
| **API** | FastAPI | 0.136+ |
| **ORM** | SQLModel | 0.0.38+ |
| **Database** | PostgreSQL | 15 Alpine |
| **Migrations** | Alembic | 1.18.4+ |
| **Package Manager** | UV | Latest |
| **Python** | CPython | 3.10+ |
| **Server** | Uvicorn | 0.46.0+ |
| **Linter** | Ruff | 0.15.12+ |

## Requirements

- **Python** >= 3.10
- **Docker** and **Docker Compose** (for database)
- **PostgreSQL** 15 (or Docker container)
- **UV** package manager (optional, can use `pip`)

## Installation

### 1. Clone Repository

```bash
git clone https://github.com/yourusername/StudentAppFA.git
cd StudentAppFA/Backend
```

### 2. Install Dependencies

#### Option A: Using UV (recommended)
```bash
uv sync
```

#### Option B: Using pip
```bash
python -m venv venv

# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
# Copy example file
cp .env.example .env

# Edit .env with proper values
# Linux/macOS
nano .env
# Windows PowerShell
notepad .env
```

**Contents of `.env`:**
```dotenv
# Database Configuration
DATABASE_URL=postgresql://user:password@localhost:5432/student_db

# Security (generate with: python -c "import secrets; print(secrets.token_urlsafe(32))")
SECRET_KEY=your-secret-key-here-change-in-production

# API Configuration
API_V1_STR=/api/v1

# Token Expiration
ACCESS_TOKEN_EXPIRE_MINUTES=11520
```

## Database Setup

### 1. Run PostgreSQL in Docker

```bash
# From the project root directory
docker-compose up -d

# Verify
docker-compose ps
```

### 2. Database Migrations (Alembic)

```bash
cd Backend

# Create initial migration (if it doesn't exist)
alembic revision --autogenerate -m "Initial migration"

# Run migrations
alembic upgrade head

# Verify status
alembic current
```

### 3. Check Connection

```bash
# Connect to database
docker-compose exec db psql -U user -d student_db

# List tables
\dt

# Exit
\q
```

## Running

### Run development server

```bash
cd Backend

# Using UV
uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or directly
uvicorn app.main:app --reload
```

Server will be available at: `http://localhost:8000`

### API Documentation (Swagger UI)

After running the server, open:
```
http://localhost:8000/docs
```

### API Documentation (ReDoc)

```
http://localhost:8000/redoc
```

### Run database in background

```bash
# Terminal 1 - Database
docker-compose up db

# Terminal 2 - API Server
cd Backend
uv run uvicorn app.main:app --reload
```

## Project Structure

```
StudentAppFA/
??? Backend/
?   ??? app/
?   ?   ??? __init__.py
?   ?   ??? main.py                 # Main FastAPI application
?   ?   ??? models.py               # Model definitions (SQLModel)
?   ?   ??? api/
?   ?   ?   ??? v1/
?   ?   ?       ??? api.py          # API v1 router
?   ?   ?       ??? endpoints/
?   ?   ?           ??? students.py # CRUD operations for students
?   ?   ?           ??? groups.py   # CRUD operations for groups
?   ?   ??? core/
?   ?   ?   ??? config.py           # Configuration (settings)
?   ?   ?   ??? security.py         # Authentication and JWT
?   ?   ??? db/
?   ?       ??? session.py          # Database session
?   ??? alembic/
?   ?   ??? env.py                  # Alembic configuration
?   ?   ??? versions/               # Database migrations
?   ?   ??? script.py.mako
?   ??? tests/                      # Tests (to be implemented)
?   ??? pyproject.toml              # Project configuration
?   ??? alembic.ini                 # Alembic configuration
?   ??? .env.example                # Environment variables template
?   ??? .ruff.toml                  # Ruff linter configuration
??? Frontend/                       # Frontend React/Vue
??? docker-compose.yml              # Docker configuration
??? README.md                       # This file
```

## API Endpoints

### Data Models

#### Student
```json
{
  "id": "uuid",
  "first_name": "John",
  "last_name": "Doe",
  "email": "john.doe@student.edu",
  "university_id": "uuid",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

#### University
```json
{
  "id": "uuid",
  "name": "University of Example",
  "domain": "example.edu",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

#### Event
```json
{
  "id": "uuid",
  "name": "Python Conference",
  "description": "International conference...",
  "date": "2024-05-15T09:00:00",
  "location": "London",
  "created_at": "2024-01-01T12:00:00",
  "updated_at": "2024-01-01T12:00:00"
}
```

### Available Endpoints (Planned)

#### Students
- `GET /api/v1/students` - List all students
- `GET /api/v1/students/{id}` - Get student by ID
- `POST /api/v1/students` - Create new student
- `PUT /api/v1/students/{id}` - Update student
- `DELETE /api/v1/students/{id}` - Delete student

#### Universities
- `GET /api/v1/universities` - List universities
- `POST /api/v1/universities` - Create university
- `GET /api/v1/universities/{id}` - Get university

#### Events
- `GET /api/v1/events` - List all events
- `POST /api/v1/events` - Create event
- `GET /api/v1/events/{id}/attendees` - List attendees

### Authentication

```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "user@example.com",
  "password": "password123"
}
```

Response:
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "token_type": "bearer"
}
```

## Development

### Coding Guidelines

1. **Type Hints** - Use type hints for all functions
```python
def get_student(student_id: uuid.UUID) -> Student:
    pass
```

2. **Docstrings** - Document functions and classes
```python
def create_student(student: StudentCreate) -> Student:
    """Create a new student in the system."""
    pass
```

3. **Linter** - Run Ruff before commit
```bash
ruff check .
ruff format .
```

4. **Error Handling** - Handle exceptions properly
```python
from fastapi import HTTPException

if not student:
    raise HTTPException(status_code=404, detail="Student not found")
```

### Testing

```bash
# Run tests
pytest

# With coverage
pytest --cov=app
```

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Add new column to students"

# Review migration
cat alembic/versions/[newest_file].py

# Run migration
alembic upgrade head

# Rollback last migration
alembic downgrade -1
```

### Run code with formatting

```bash
# Check
ruff check . --fix

# Format
ruff format .
```

## Known Issues

### ?? Under Development

1. **API Endpoints are empty** - `app/api/v1/endpoints/` lacks implementation
2. **Authentication not implemented** - JWT logic should be in `app/core/security.py`
3. **Email validation** - Missing pydantic-email-validator
4. **Password hashing** - Missing passlib[bcrypt]
5. **No tests** - `tests/` directory is empty

### Planned Solutions

- [ ] Implement CRUD for Students
- [ ] Implement CRUD for Universities
- [ ] Implement CRUD for Events
- [X] JWT Authentication
- [ ] Email validation
- [X] Password hashing
- [ ] Unit tests
- [ ] Integration tests
- [ ] API documentation (docstrings)
- [ ] Frontend React/Vue

## Security

?? **IMPORTANT:** Project is in development phase. Before production deployment:

1. **Change default passwords**
```env
# Change from:
DATABASE_URL=postgresql://user:password@localhost:5432/student_db

# To:
DATABASE_URL=postgresql://production_user:STRONG_PASSWORD@prod-db:5432/prod_db
```

2. **Generate strong SECRET_KEY**
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

3. **Enable HTTPS** in production
4. **Set CORS for specific domains**
5. **Add rate limiting**
6. **Monitor logs**

## Contributing

To contribute to the project:

1. **Fork** the repository
2. **Create branch** for feature
```bash
git checkout -b feature/amazing-feature
```

3. **Commit changes**
```bash
git commit -m "Add amazing feature"
```

4. **Push** to branch
```bash
git push origin feature/amazing-feature
```

5. **Open Pull Request**

## License

This project is licensed under the **Creative Commons Attribution-NonCommercial 4.0 International License** (CC BY-NC 4.0). 

You are free to use, modify, and distribute this project for **non-commercial purposes only**, provided that you give appropriate credit to the original author. 

See the `LICENSE` file for full details.

## Contact

- **Email:** jakub.kuc.11@gmail.com
- **Issues:** [GitHub Issues](https://github.com/yourusername/StudentAppFA/issues)

---

**Last Updated:** 2026-05-11  
**Status:** ? In Development  
**Version:** 0.1.0

