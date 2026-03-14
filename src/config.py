"""
Application configuration and settings management
"""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""

    # Application
    app_name: str = "Speckit Appointment Chat"
    environment: str = "development"
    debug: bool = False
    secret_key: str = "dev-secret-key-change-in-production"

    # Server
    host: str = "127.0.0.1"
    port: int = 8000
    reload: bool = False

    # Database
    database_url: str = "sqlite:///./chat.db"

    # CORS
    cors_origins: list[str] = [
        "http://localhost",
        "http://localhost:8000",
        "http://localhost:3000",
    ]

    # WebSocket
    ws_heartbeat_interval: int = 30  # seconds
    ws_heartbeat_timeout: int = 60  # seconds
    ws_max_connections: int = 1000

    # Message Settings
    max_message_length: int = 5000
    message_retention_days: int = 730

    # Presence Settings
    idle_timeout_seconds: int = 300  # 5 minutes
    presence_update_interval: int = 10  # seconds

    # Notification Service
    notification_enabled: bool = False
    notification_api_url: Optional[str] = None
    notification_api_key: Optional[str] = None

    # Scheduling Service Integration
    scheduling_integration_enabled: bool = False
    scheduling_api_url: Optional[str] = None
    scheduling_api_key: Optional[str] = None

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    class Config:
        """Pydantic configuration"""

        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Get application settings (cached).
    
    Returns:
        Settings: Validated application settings
    """
    return Settings()
