"""
Authentication context and user identification
"""

import logging
from typing import Optional
from fastapi import Request

from src.errors import UnauthorizedError

logger = logging.getLogger(__name__)


class AuthContext:
    """
    Authentication context for the current request.
    
    In production, this would validate JWT tokens or session cookies.
    For now, it serves as a placeholder for the external auth system.
    """

    def __init__(self, user_id: str, email: str, role: str = "patient"):
        """
        Initialize auth context.
        
        Args:
            user_id: Authenticated user ID
            email: User email
            role: User role (patient/staff/admin)
        """
        self.user_id = user_id
        self.email = email
        self.role = role

    @property
    def is_staff(self) -> bool:
        """Check if user is staff member"""
        return self.role in ("staff", "admin")

    @property
    def is_patient(self) -> bool:
        """Check if user is a patient"""
        return self.role == "patient"

    def __repr__(self) -> str:
        return f"<AuthContext(user_id={self.user_id}, role={self.role})>"


async def get_auth_context(request: Request) -> AuthContext:
    """
    Extract authentication context from request.
    
    This function is called from route dependencies to get the current
    authenticated user. In a real application, this would:
    1. Extract JWT token from Authorization header
    2. Validate the token signature
    3. Extract user claims from token
    4. Check token expiration
    
    For now, it serves as a placeholder assuming external auth system
    passes user context via headers.
    
    Args:
        request: FastAPI request object
        
    Returns:
        AuthContext: Authenticated user context
        
    Raises:
        UnauthorizedError: If authentication fails
    """
    # In a real application, validate JWT from Authorization header
    # Example: "Authorization: Bearer eyJhbGc..."

    # For testing/development: Check for X-User-ID header
    user_id = request.headers.get("X-User-ID")
    email = request.headers.get("X-User-Email")
    role = request.headers.get("X-User-Role", "patient")

    if not user_id or not email:
        # This would be a proper JWT validation in production
        logger.warning("Authentication failed: Missing user context")
        raise UnauthorizedError()

    logger.debug(f"Authenticated user: {user_id} ({role})")
    return AuthContext(user_id=user_id, email=email, role=role)


def get_auth_header_example() -> dict:
    """
    Get example authentication headers for testing.
    
    Returns:
        dict: Example headers with user context
    """
    return {
        "X-User-ID": "user-123",
        "X-User-Email": "user@example.com",
        "X-User-Role": "patient",  # or "staff"
    }
