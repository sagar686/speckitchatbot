"""
Global error handlers for FastAPI application
Converts custom exceptions to appropriate HTTP responses
"""
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
import logging

from src.errors import (
    AppException,
    NotFoundError,
    UnauthorizedError,
    ForbiddenError,
    ValidationError,
    ConflictError,
    ReschedulingNotAllowedError,
    CancellationNotAllowedError,
    WebSocketError,
    IntegrationError,
)

logger = logging.getLogger(__name__)


def setup_error_handlers(app: FastAPI) -> None:
    """
    Register all exception handlers with the FastAPI app

    Args:
        app: FastAPI application instance
    """

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException):
        """Handle custom application exceptions"""
        logger.error(
            f"Application error: {exc.message}",
            extra={"status_code": exc.status_code, "detail": exc.detail},
        )
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(NotFoundError)
    async def handle_not_found(request: Request, exc: NotFoundError):
        """Handle 404 Not Found errors"""
        logger.warning(f"Resource not found: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(UnauthorizedError)
    async def handle_unauthorized(request: Request, exc: UnauthorizedError):
        """Handle 401 Unauthorized errors"""
        logger.warning(f"Unauthorized access: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": exc.detail or exc.message},
            headers={"WWW-Authenticate": "Bearer"},
        )

    @app.exception_handler(ForbiddenError)
    async def handle_forbidden(request: Request, exc: ForbiddenError):
        """Handle 403 Forbidden errors"""
        logger.warning(f"Forbidden access: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(ValidationError)
    async def handle_validation(request: Request, exc: ValidationError):
        """Handle validation errors"""
        logger.info(f"Validation error: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(ConflictError)
    async def handle_conflict(request: Request, exc: ConflictError):
        """Handle conflict errors"""
        logger.warning(f"Conflict: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(ReschedulingNotAllowedError)
    async def handle_rescheduling_not_allowed(
        request: Request, exc: ReschedulingNotAllowedError
    ):
        """Handle reschedule validation errors"""
        logger.info(f"Reschedule not allowed: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": exc.detail or exc.message,
                "hours_until_appointment": exc.hours_until,
            },
        )

    @app.exception_handler(CancellationNotAllowedError)
    async def handle_cancellation_not_allowed(
        request: Request, exc: CancellationNotAllowedError
    ):
        """Handle cancellation validation errors"""
        logger.info(f"Cancellation not allowed: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": exc.detail or exc.message,
                "hours_until_appointment": exc.hours_until,
            },
        )

    @app.exception_handler(WebSocketError)
    async def handle_websocket_error(request: Request, exc: WebSocketError):
        """Handle WebSocket errors"""
        logger.error(f"WebSocket error: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(IntegrationError)
    async def handle_integration_error(request: Request, exc: IntegrationError):
        """Handle external service integration errors"""
        logger.error(f"Integration error: {exc.message}")
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": exc.detail or exc.message},
        )

    @app.exception_handler(Exception)
    async def handle_general_exception(request: Request, exc: Exception):
        """Handle unexpected exceptions"""
        logger.exception(f"Unexpected error: {str(exc)}")
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error"},
        )
