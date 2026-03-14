"""
Authentication middleware for handling user context throughout request lifecycle
"""
from typing import Optional
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.auth import AuthContext


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware that extracts authentication context from request headers
    and attaches it to the request state for use in route handlers
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        """
        Process the request and extract authentication information

        Args:
            request: The incoming HTTP request
            call_next: The next middleware/handler in the chain

        Returns:
            The HTTP response
        """
        # Extract auth context from headers
        user_id = request.headers.get("X-User-ID")
        email = request.headers.get("X-User-Email")
        role = request.headers.get("X-User-Role", "patient")

        # Create auth context object
        auth_context = AuthContext(
            user_id=user_id,
            email=email,
            role=role,
        )

        # Attach to request state for use in route handlers
        request.state.auth_context = auth_context
        request.state.user_id = user_id
        request.state.email = email
        request.state.role = role

        response = await call_next(request)
        return response


def get_auth_context(request: Request) -> AuthContext:
    """
    FastAPI dependency to get the current user's authentication context

    Args:
        request: The HTTP request

    Returns:
        AuthContext with user information

    Raises:
        ValueError: If user is not authenticated (no user_id in context)
    """
    auth_context = getattr(request.state, "auth_context", None)

    if not auth_context or not auth_context.user_id:
        raise ValueError("User not authenticated")

    return auth_context


def require_auth(required_role: Optional[str] = None):
    """
    Dependency factory to require authentication and optionally check user role

    Args:
        required_role: Optional role that user must have (e.g., 'staff', 'admin')

    Returns:
        A dependency function
    """

    async def check_auth(request: Request) -> AuthContext:
        """Check authentication and optional role"""
        auth_context = getattr(request.state, "auth_context", None)

        if not auth_context or not auth_context.user_id:
            from fastapi import HTTPException
            raise HTTPException(status_code=401, detail="Not authenticated")

        if required_role and auth_context.role != required_role:
            from fastapi import HTTPException
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        return auth_context

    return check_auth
