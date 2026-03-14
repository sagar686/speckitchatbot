"""
Application entry point
Run with: uvicorn main:app --reload
"""

import asyncio
from contextlib import asynccontextmanager

from src.app import app
from src.config import get_settings
from src.database import init_db, close_db

settings = get_settings()


@asynccontextmanager
async def lifespan(app):
    """
    Lifespan context manager for startup and shutdown events
    """
    # Startup
    print(f"Starting {settings.app_name}...")
    await init_db()
    print("Database initialized")
    yield
    # Shutdown
    print("Shutting down...")
    await close_db()
    print("Goodbye!")


# Attach lifespan to app
app.router.lifespan_context = lifespan


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
        log_level=settings.log_level.lower(),
    )
