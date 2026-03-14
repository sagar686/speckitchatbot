"""
Base repository pattern for data access operations
"""

import logging
from typing import TypeVar, Generic, Type, Optional, List, Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

T = TypeVar("T")


class BaseRepository(Generic[T]):
    """
    Base repository class providing CRUD operations for database models.
    
    Subclasses should specify the model type as generic parameter.
    """

    def __init__(self, session: AsyncSession, model: Type[T]):
        """
        Initialize repository.
        
        Args:
            session: SQLAlchemy async session
            model: SQLAlchemy model class
        """
        self.session = session
        self.model = model

    async def create(self, obj_in: dict) -> T:
        """
        Create a new record.
        
        Args:
            obj_in: Dictionary of model attributes
            
        Returns:
            Created model instance
        """
        db_obj = self.model(**obj_in)
        self.session.add(db_obj)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def get(self, id: Any) -> Optional[T]:
        """
        Get a record by ID.
        
        Args:
            id: Primary key value
            
        Returns:
            Model instance or None if not found
        """
        query = select(self.model).where(self.model.id == id)
        result = await self.session.execute(query)
        return result.scalars().first()

    async def get_all(self, skip: int = 0, limit: int = 100) -> List[T]:
        """
        Get all records with pagination.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            
        Returns:
            List of model instances
        """
        query = select(self.model).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return result.scalars().all()

    async def get_by_filter(self, **filters) -> Optional[T]:
        """
        Get first record matching filter criteria.
        
        Args:
            **filters: Field name and value pairs for filtering
            
        Returns:
            Model instance or None if not found
        """
        conditions = [getattr(self.model, k) == v for k, v in filters.items()]
        query = select(self.model).where(and_(*conditions))
        result = await self.session.execute(query)
        return result.scalars().first()

    async def list_by_filter(
        self, skip: int = 0, limit: int = 100, **filters
    ) -> List[T]:
        """
        Get all records matching filter criteria.
        
        Args:
            skip: Number of records to skip
            limit: Maximum number of records to return
            **filters: Field name and value pairs for filtering
            
        Returns:
            List of model instances
        """
        conditions = [getattr(self.model, k) == v for k, v in filters.items()]
        query = (
            select(self.model)
            .where(and_(*conditions))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(query)
        return result.scalars().all()

    async def update(self, db_obj: T, obj_in: dict) -> T:
        """
        Update an existing record.
        
        Args:
            db_obj: Existing model instance
            obj_in: Dictionary of attributes to update
            
        Returns:
            Updated model instance
        """
        for key, value in obj_in.items():
            if hasattr(db_obj, key):
                setattr(db_obj, key, value)
        await self.session.flush()
        await self.session.refresh(db_obj)
        return db_obj

    async def delete(self, id: Any) -> bool:
        """
        Delete a record by ID.
        
        Args:
            id: Primary key value
            
        Returns:
            True if record was deleted, False if not found
        """
        db_obj = await self.get(id)
        if not db_obj:
            return False
        await self.session.delete(db_obj)
        return True

    async def exists(self, **filters) -> bool:
        """
        Check if a record exists matching criteria.
        
        Args:
            **filters: Field name and value pairs for filtering
            
        Returns:
            True if record exists, False otherwise
        """
        result = await self.get_by_filter(**filters)
        return result is not None

    async def commit(self):
        """Commit current transaction"""
        await self.session.commit()

    async def rollback(self):
        """Rollback current transaction"""
        await self.session.rollback()
