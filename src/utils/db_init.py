"""
Database initialization utilities for setting up and managing database schema
"""
import asyncio
import logging
from pathlib import Path

from sqlalchemy import text
from src.database import engine, Base, AsyncSessionLocal
from src.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def init_db_schema() -> None:
    """
    Initialize the database schema by creating all tables.
    
    This should be called once during application startup.
    In production, use Alembic for schema management.
    
    Raises:
        Exception: If schema creation fails
    """
    try:
        logger.info("Initializing database schema...")

        async with engine.begin() as conn:
            # Create all tables based on models
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database schema initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database schema: {e}")
        raise


async def drop_db_schema() -> None:
    """
    Drop all tables from the database.
    
    WARNING: This should only be used in development/testing.
    This will permanently delete all data.
    
    Raises:
        Exception: If schema drop fails
    """
    if settings.environment == "production":
        raise RuntimeError(
            "Cannot drop schema in production environment. "
            "Use Alembic migrations instead."
        )

    try:
        logger.warning("Dropping database schema...")

        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)

        logger.info("Database schema dropped successfully")
    except Exception as e:
        logger.error(f"Failed to drop database schema: {e}")
        raise


async def check_db_connection() -> bool:
    """
    Check if database connection is working.
    
    Returns:
        bool: True if connection successful, False otherwise
    """
    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(text("SELECT 1"))
            return result.scalar() is not None
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False


async def verify_tables_exist() -> dict[str, bool]:
    """
    Verify that all expected tables exist in the database.
    
    Returns:
        dict: Mapping of table names to whether they exist
    """
    expected_tables = [
        "users",
        "appointments",
        "chat_conversations",
        "conversation_participants",
        "chat_messages",
        "user_presence",
    ]

    try:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                text(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            )
            existing_tables = {row[0] for row in result}

        return {table: table in existing_tables for table in expected_tables}
    except Exception as e:
        logger.error(f"Failed to verify tables: {e}")
        return {table: False for table in expected_tables}


async def get_db_info() -> dict:
    """
    Get information about the current database.
    
    Returns:
        dict: Database information including connection string, tables, etc.
    """
    tables = await verify_tables_exist()
    connection_ok = await check_db_connection()

    return {
        "connection_ok": connection_ok,
        "database_url": settings.database_url,
        "environment": settings.environment,
        "tables": tables,
        "all_tables_exist": all(tables.values()),
    }


# Convenience function for direct execution
def run_init_db() -> None:
    """Run database initialization (for use in scripts)"""
    asyncio.run(init_db_schema())


def run_drop_db() -> None:
    """Drop database schema (for use in scripts - development only)"""
    asyncio.run(drop_db_schema())
