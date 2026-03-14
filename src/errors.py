"""
Custom exception classes and error handling
"""

from typing import Optional


class AppException(Exception):
    """Base application exception"""

    def __init__(self, message: str, status_code: int = 400, detail: Optional[str] = None):
        """
        Initialize exception.
        
        Args:
            message: Human-readable error message
            status_code: HTTP status code
            detail: Additional error details
        """
        self.message = message
        self.status_code = status_code
        self.detail = detail or message
        super().__init__(self.detail)


class NotFoundError(AppException):
    """Resource not found error"""

    def __init__(self, resource: str, identifier: str = ""):
        message = f"{resource} not found"
        if identifier:
            message += f": {identifier}"
        super().__init__(message, status_code=404)


class UnauthorizedError(AppException):
    """Authentication error"""

    def __init__(self, message: str = "Authentication required"):
        super().__init__(message, status_code=401)


class ForbiddenError(AppException):
    """Authorization error"""

    def __init__(self, message: str = "Access denied"):
        super().__init__(message, status_code=403)


class ValidationError(AppException):
    """Validation error"""

    def __init__(self, message: str, field: Optional[str] = None):
        if field:
            message = f"{field}: {message}"
        super().__init__(message, status_code=422)


class ConflictError(AppException):
    """Resource conflict error"""

    def __init__(self, message: str):
        super().__init__(message, status_code=409)


class ReschedulingNotAllowedError(AppException):
    """Rescheduling not allowed (within 24 hours)"""

    def __init__(self, hours_until: float):
        message = (
            f"Cannot reschedule appointment within 24 hours. "
            f"Hours until appointment: {hours_until:.1f}"
        )
        super().__init__(message, status_code=400)


class CancellationNotAllowedError(AppException):
    """Cancellation not allowed (within 24 hours)"""

    def __init__(self, hours_until: float):
        message = (
            f"Cannot cancel appointment within 24 hours. "
            f"Hours until appointment: {hours_until:.1f}"
        )
        super().__init__(message, status_code=400)


class WebSocketError(AppException):
    """WebSocket connection error"""

    def __init__(self, message: str):
        super().__init__(message, status_code=400)


class IntegrationError(AppException):
    """External service integration error"""

    def __init__(self, service: str, message: str):
        full_message = f"{service} integration error: {message}"
        super().__init__(full_message, status_code=503)
