# Real-Time Appointment Chat System

A modern web application for real-time chat communication between patients and dental staff, with appointment management capabilities. Built with FastAPI, SQLAlchemy, and WebSocket for real-time messaging.

**Status**: ✅ Phase 1 & 2 Complete - Foundation Ready for Phase 3

---

## Quick Start

### Prerequisites
- Python 3.11+
- pip or poetry
- SQLite (included) or PostgreSQL

### Installation

```bash
# Clone repository
git clone <repo-url>
cd speckitchatbot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
# Or using poetry
poetry install
```

### Configuration

```bash
# Copy environment template to .env
cp .env.template .env

# Review and adjust settings as needed
# Key variables:
# - DATABASE_URL: SQLite :memory: for dev, PostgreSQL for prod
# - CORS_ORIGINS: Allowed frontend origins
# - DEBUG: Set to False in production
```

### Database Setup

```bash
# Initialize database schema
python main.py  # Runs init_db() on startup

# Or manually
python -c "from src.utils.db_init import run_init_db; run_init_db()"
```

### Run Application

```bash
# Development server (with auto-reload)
python main.py

# Or using uvicorn directly
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production
gunicorn main:app -k uvicorn.workers.UvicornWorker --workers 4 --bind 0.0.0.0:8000
```

Visit http://localhost:8000 in your browser.

---

## Project Structure

```
speckitchatbot/
├── src/                      # Main application code
│   ├── models/              # SQLAlchemy ORM models
│   ├── repositories/        # Database access layer
│   ├── routes/              # API endpoints
│   ├── services/            # Business logic
│   ├── middleware/          # FastAPI middleware
│   ├── websocket/           # WebSocket handlers
│   ├── app.py              # FastAPI application
│   ├── config.py           # Configuration management
│   ├── database.py         # Database setup
│   └── auth.py             # Authentication context
├── tests/                   # Test suite
│   ├── conftest.py         # Pytest fixtures
│   └── test_*.py           # Test modules
├── static/                  # Frontend assets
│   ├── styles/             # CSS files
│   └── js/                 # JavaScript files
├── templates/              # Jinja2 templates
├── migrations/             # Alembic database migrations
├── pyproject.toml         # Project configuration
├── main.py                # Application entry point
└── README.md              # This file
```

---

## Features

### ✅ Completed (Phase 1 & 2)
- **Core Models**: User, Appointment, ChatConversation, ChatMessage, UserPresence
- **Database**: Async SQLAlchemy with Alembic migrations
- **Authentication**: External auth integration with context injection
- **Error Handling**: 9 custom exception classes with proper HTTP responses
- **WebSocket Manager**: Connection pooling and message broadcasting
- **Frontend Base**: Responsive HTML template with CSS Grid/Flexbox system
- **Testing Infrastructure**: Pytest with async support and full fixtures

### 🚀 In Progress (Phase 3 - Real-Time Messaging)
- WebSocket chat endpoint
- REST API for message CRUD
- Chat UI components
- Message persistence
- Integration tests

### 📋 Planned (Phases 4-9)
- Message history with pagination
- User presence indicators
- Appointment rescheduling
- Appointment cancellation
- Performance optimization
- Deployment automation

---

## API Reference

### Health Check
```bash
GET /api/health
```

### Authentication
All requests should include:
```headers
X-User-ID: user-123
X-User-Email: user@example.com
X-User-Role: patient  # or staff, admin
```

### WebSocket Connection (Phase 3)
```javascript
const ws = new WebSocket(
  `ws://localhost:8000/ws/conversations/${conversationId}`
);

// Send message
ws.send(JSON.stringify({
  type: 'message',
  content: 'Hello, I need to reschedule',
  sender_id: 'user-123'
}));

// Receive message
ws.onmessage = (event) => {
  const message = JSON.parse(event.data);
  console.log('New message:', message);
};
```

---

## Database Schema

### Tables
- **users**: User accounts with roles (patient/staff/admin)
- **appointments**: Appointment records with 24-hour rescheduling deadline
- **chat_conversations**: Chat containers linked to appointments
- **conversation_participants**: Many-to-many participant relationships
- **chat_messages**: Individual messages with reactions and metadata
- **user_presence**: Real-time online/away/offline status

### Key Features
- Timezone-aware timestamps (UTC)
- Automatic created_at/updated_at tracking
- Foreign key constraints with proper indexes
- Reaction support (JSON field)
- Message metadata (JSON field)

---

## Configuration

### Environment Variables

**Database** (Required)
```env
DATABASE_URL=sqlite:///./test.db
# For PostgreSQL: postgresql+asyncpg://user:pass@localhost/dbname
```

**Application** (Optional)
```env
ENVIRONMENT=development
DEBUG=True
LOG_LEVEL=INFO
```

**WebSocket**
```env
WS_HEARTBEAT_INTERVAL=30        # seconds
WS_MAX_CONNECTIONS=1000         # per conversation
MIN_MESSAGE_LENGTH=1            # characters
MAX_MESSAGE_LENGTH=5000         # characters
```

**CORS**
```env
CORS_ORIGINS=http://localhost:3000,https://example.com
```

**External Services** (Optional)
```env
NOTIFICATION_ENABLED=True
NOTIFICATION_API_URL=https://api.notifications.com
NOTIFICATION_API_KEY=your-key

SCHEDULING_INTEGRATION_ENABLED=True
SCHEDULING_API_URL=https://api.scheduling.com
SCHEDULING_API_KEY=your-key
```

See `.env.template` for all available options.

---

## Testing

### Run Tests
```bash
# All tests
pytest

# Verbose output
pytest -v

# With coverage report
pytest --cov=src

# Specific test file
pytest tests/test_health.py

# Specific test function
pytest tests/test_health.py::TestHealth::test_health_check
```

### Test Structure
- **Unit Tests**: Model and utility function tests
- **Integration Tests**: Database and API endpoint tests
- **WebSocket Tests**: Real-time message delivery tests
- **E2E Tests**: Full user scenarios

### Coverage Target
- **Minimum**: 80% code coverage
- **Target**: 85%+ coverage
- **Critical Paths**: 100% coverage (auth, message persistence)

---

## Development Workflow

### Code Style
```bash
# Format code
black src/ tests/

# Check linting
flake8 src/ tests/

# Type checking
mypy src/

# Sort imports
isort src/ tests/
```

### Database Migrations
```bash
# Create migration (auto-generated)
alembic revision --autogenerate -m "Add new column"

# Apply migrations
alembic upgrade head

# Rollback migration
alembic downgrade -1
```

### Git Workflow
```bash
# Feature branch
git checkout -b 001-appointment-chat

# Make changes and test
pytest

# Commit with conventional commits
git commit -m "feat: implement real-time chat"

# Push to remote
git push origin 001-appointment-chat
```

---

## Performance Considerations

### WebSocket Latency Target: <1 second

**Current Architecture**:
- In-memory connection pool: No database lookups for routing
- Async message broadcasting: Non-blocking sends to all participants
- Message persistence: Async writes don't delay client delivery
- Connection cleanup: Automatic when client disconnects

### Scalability
- **Connection Pool**: 1000+ concurrent WebSocket connections per conversation
- **Message Queue**: In-memory with optional Redis backing (Phase 4)
- **Database**: SQLite for dev, PostgreSQL for production
- **Horizontal Scaling**: Stateless API design enables multiple server instances

---

## Production Deployment

### Environment Setup
```bash
# Create production .env file
cp .env.template .env.production

# Essential production settings
ENVIRONMENT=production
DEBUG=False
DATABASE_URL=postgresql+asyncpg://user:pass@db-server/dbname
SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
CORS_ORIGINS=https://yourdomain.com
```

### Database
```bash
# Generate migration for production
alembic revision --autogenerate -m "Initial schema"

# Run migrations
alembic upgrade head
```

### Server
```bash
# Using Gunicorn with Uvicorn workers
gunicorn main:app \
  -k uvicorn.workers.UvicornWorker \
  --workers 4 \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

### Reverse Proxy
```nginx
location / {
    proxy_pass http://localhost:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}

location /ws/ {
    proxy_pass http://localhost:8000;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
}
```

---

## Troubleshooting

### "Module not found: src"
```bash
# Ensure you're in the project root
cd speckitchatbot

# Reinstall in development mode
pip install -e .
```

### "Database connection error"
```bash
# Check DATABASE_URL in .env
# For SQLite: sqlite:///./test.db (relative path)
# For PostgreSQL: Check server is running

# Test connection
python -c "from src.utils.db_init import run_init_db; run_init_db()"
```

### "WebSocket connection failed"
```bash
# Ensure WebSocket endpoint is registered in app.py
# Check authentication headers are sent
# Verify conversation_id exists in database
```

### Tests failing with "event loop" error
```bash
# Update pytest configuration
pytest --asyncio-mode=auto

# Or ensure conftest.py is in tests/ directory
```

---

## Contributing

### Code Standards
- **PEP 8**: Follow Python style guide
- **Type Hints**: All functions should have type hints
- **Docstrings**: Module, class, and function docstrings required
- **Tests**: New features require accompanying tests
- **Constitution**: Must comply with project's 4 core principles

### Pull Request Process
1. Create feature branch from `001-appointment-chat`
2. Implement feature with tests
3. Run linting and tests: `black`, `flake8`, `mypy`, `pytest`
4. Ensure >80% test coverage
5. Open pull request with description
6. Code review and merge

---

## Architecture Decisions

### Why Async/Await?
- High concurrency for WebSocket connections
- Non-blocking I/O for database operations
- Better resource utilization
- FastAPI native support

### Why WebSocket?
- Real-time message delivery (<1s latency)
- Bidirectional communication
- Reduced latency vs polling
- Native browser support

### Why SQLAlchemy ORM?
- Type safety with models
- Relationship management (M2M, FK)
- Migration support (Alembic)
- Async support (AsyncSession)

### Why 24-Hour Appointment Deadline?
- User requirement from specification
- Implemented in Appointment model properties
- Validated at API level
- Prevents same-day changes

---

## Support & Documentation

- **Specification**: See [specs/001-appointment-chat/spec.md](specs/001-appointment-chat/spec.md)
- **Task List**: See [specs/001-appointment-chat/tasks.md](specs/001-appointment-chat/tasks.md)
- **Progress**: See [PROGRESS.md](PROGRESS.md)
- **API Docs**: http://localhost:8000/docs (Swagger UI)
- **Issues**: Create GitHub issue with reproduction steps

---

## License

[Your License Here]

---

## Contact

- **Project Lead**: [Your Name]
- **Repository**: [Your Repo URL]
- **Issues**: [Your Issues URL]
