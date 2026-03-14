"""
FastAPI application initialization and configuration
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src.config import get_settings
from src.middleware.auth import AuthMiddleware
from src.middleware.error_handlers import setup_error_handlers

settings = get_settings()


def create_app() -> FastAPI:
    """
    Create and configure FastAPI application.
    
    Returns:
        FastAPI: Configured FastAPI application instance
    """
    app = FastAPI(
        title=settings.app_name,
        description="Real-time chat system for dentist appointments",
        version="0.1.0",
        debug=settings.debug,
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Add authentication middleware
    app.add_middleware(AuthMiddleware)

    # Mount static files (CSS, JavaScript)
    try:
        app.mount("/static", StaticFiles(directory="static"), name="static")
    except Exception as e:
        print(f"Warning: Could not mount static files: {e}")

    # Setup error handlers
    setup_error_handlers(app)

    # Include API routers
    from src.routes.messages import router as messages_router
    from src.routes.websocket_chat import router as websocket_router

    app.include_router(messages_router)
    app.include_router(websocket_router)

    # Health check endpoint
    @app.get("/api/health")
    async def health_check():
        """Service health check endpoint"""
        return {
            "status": "healthy",
            "service": settings.app_name,
            "version": "0.1.0",
            "environment": settings.environment,
        }

    return app


# Create the application instance
app = create_app()
