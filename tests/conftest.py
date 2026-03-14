"""
Pytest configuration and fixtures for test suite
"""
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.app import create_app
from src.database import engine, Base, AsyncSessionLocal
from src.utils.db_init import init_db_schema, drop_db_schema


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def db_session() -> AsyncSession:
    """
    Create a test database session.
    
    Creates all tables before the test and drops them after.
    """
    # Create tables
    await init_db_schema()

    # Create session
    session = AsyncSessionLocal()

    try:
        yield session
    finally:
        await session.close()
        # Drop tables
        await drop_db_schema()


@pytest_asyncio.fixture
async def client():
    """
    Create a test client for the FastAPI app.
    
    Yields:
        AsyncClient: Test client for making HTTP requests
    """
    app = create_app()
    
    async with AsyncClient(app=app, base_url="http://test") as test_client:
        yield test_client


@pytest_asyncio.fixture
async def auth_headers():
    """
    Create default authentication headers for testing.
    
    Returns:
        dict: Headers with test user context
    """
    return {
        "X-User-ID": "test-user-123",
        "X-User-Email": "test@example.com",
        "X-User-Role": "patient",
    }


@pytest_asyncio.fixture
async def staff_auth_headers():
    """
    Create staff authentication headers for testing.
    
    Returns:
        dict: Headers with staff user context
    """
    return {
        "X-User-ID": "test-staff-456",
        "X-User-Email": "staff@example.com",
        "X-User-Role": "staff",
    }


@pytest.fixture
def test_user_data():
    """
    Create test user data.
    
    Returns:
        dict: User data for creation/testing
    """
    return {
        "id": "user-123",
        "email": "user@example.com",
        "name": "Test User",
        "role": "patient",
        "phone": None,
    }


@pytest.fixture
def test_appointment_data():
    """
    Create test appointment data.
    
    Returns:
        dict: Appointment data for creation/testing
    """
    from datetime import datetime, timedelta, timezone
    
    future_time = datetime.now(timezone.utc) + timedelta(days=2)
    
    return {
        "id": "apt-123",
        "patient_id": "user-123",
        "provider_id": "provider-456",
        "scheduled_time": future_time,
        "service_type": "Cleaning",
        "status": "SCHEDULED",
        "notes": "Regular checkup",
    }


@pytest.fixture
def test_conversation_data():
    """
    Create test conversation data.
    
    Returns:
        dict: Conversation data for creation/testing
    """
    return {
        "id": "conv-123",
        "appointment_id": "apt-123",
    }


@pytest.fixture
def test_message_data():
    """
    Create test message data.
    
    Returns:
        dict: Message data for creation/testing
    """
    return {
        "id": "msg-123",
        "conversation_id": "conv-123",
        "sender_id": "user-123",
        "content": "Hello, I'd like to reschedule my appointment",
        "read_status": False,
    }


# Configure pytest
def pytest_configure(config):
    """Configure pytest with custom markers"""
    config.addinivalue_line(
        "markers", "asyncio: mark test as async (deselect with '-m \"not asyncio\"')"
    )
    config.addinivalue_line("markers", "integration: mark test as integration test")
    config.addinivalue_line("markers", "websocket: mark test as websocket test")
