"""
Integration tests for chat messaging functionality
Testing message creation, retrieval, WebSocket delivery, and end-to-end scenarios
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.message import ChatMessage
from src.models.conversation import ChatConversation
from src.models.user import User
from src.repositories.message_repository import MessageRepository
from src.models.schemas import MessageCreate, MessageResponse


@pytest.fixture
async def test_users(db_session: AsyncSession):
    """Create test users"""
    user1 = User(
        id="user-1",
        email="patient@test.com",
        name="Patient Name",
        role="patient",
        phone="+1234567890"
    )
    user2 = User(
        id="user-2",
        email="staff@test.com",
        name="Staff Member",
        role="staff",
        phone="+0987654321"
    )
    db_session.add(user1)
    db_session.add(user2)
    await db_session.commit()
    return user1, user2


@pytest.fixture
async def test_conversation(db_session: AsyncSession, test_users):
    """Create test conversation"""
    user1, user2 = test_users
    conversation = ChatConversation(
        id="conv-1",
        appointment_id="apt-1",
        participants=[user1, user2]
    )
    db_session.add(conversation)
    await db_session.commit()
    return conversation


@pytest.mark.asyncio
class TestMessageCreation:
    """Test T043: Message creation and persistence"""

    async def test_create_message_success(
        self, 
        async_client: AsyncClient, 
        test_conversation,
        test_users
    ):
        """Test successful message creation via POST endpoint"""
        user1, _ = test_users
        
        message_data = {
            "content": "Hello, this is a test message"
        }
        
        response = await async_client.post(
            f"/api/conversations/{test_conversation.id}/messages",
            json=message_data,
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["content"] == message_data["content"]
        assert data["sender_id"] == user1.id
        assert data["sender_name"] == user1.name
        assert "id" in data
        assert "timestamp" in data

    async def test_create_message_empty_content(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users
    ):
        """Test message creation with empty content fails"""
        user1, _ = test_users
        
        message_data = {"content": ""}
        
        response = await async_client.post(
            f"/api/conversations/{test_conversation.id}/messages",
            json=message_data,
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 422  # Validation error

    async def test_create_message_exceeds_length(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users
    ):
        """Test message creation with content exceeding 5000 chars fails"""
        user1, _ = test_users
        
        message_data = {"content": "x" * 5001}
        
        response = await async_client.post(
            f"/api/conversations/{test_conversation.id}/messages",
            json=message_data,
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 422  # Validation error

    async def test_create_message_unauthorized(
        self,
        async_client: AsyncClient,
        test_conversation
    ):
        """Test message creation by non-participant fails"""
        message_data = {"content": "Unauthorized message"}
        
        response = await async_client.post(
            f"/api/conversations/{test_conversation.id}/messages",
            json=message_data,
            headers={"Authorization": "Bearer user-unauthorized"}
        )
        
        assert response.status_code == 403  # Forbidden

    async def test_create_message_conversation_not_found(
        self,
        async_client: AsyncClient,
        test_users
    ):
        """Test message creation for non-existent conversation fails"""
        user1, _ = test_users
        
        message_data = {"content": "Test message"}
        
        response = await async_client.post(
            "/api/conversations/nonexistent/messages",
            json=message_data,
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 404  # Not found


@pytest.mark.asyncio
class TestMessageRetrieval:
    """Test T034: Message retrieval and pagination"""

    async def test_get_messages_empty(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users
    ):
        """Test retrieving messages from empty conversation"""
        user1, _ = test_users
        
        response = await async_client.get(
            f"/api/conversations/{test_conversation.id}/messages",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["messages"] == []
        assert data["total"] == 0
        assert data["has_more"] is False

    async def test_get_messages_with_pagination(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users,
        db_session: AsyncSession
    ):
        """Test retrieving messages with pagination"""
        user1, user2 = test_users
        
        # Create 10 test messages
        for i in range(10):
            message = ChatMessage(
                conversation_id=test_conversation.id,
                sender_id=user1.id if i % 2 == 0 else user2.id,
                content=f"Test message {i}"
            )
            db_session.add(message)
        await db_session.commit()
        
        # Get first 5 messages
        response = await async_client.get(
            f"/api/conversations/{test_conversation.id}/messages?skip=0&limit=5",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["messages"]) == 5
        assert data["total"] == 10
        assert data["has_more"] is True
        
        # Get next 5 messages
        response = await async_client.get(
            f"/api/conversations/{test_conversation.id}/messages?skip=5&limit=5",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["messages"]) == 5
        assert data["total"] == 10
        assert data["has_more"] is False

    async def test_get_messages_reverse_chronological(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users,
        db_session: AsyncSession
    ):
        """Test that messages are returned in reverse chronological order"""
        user1, _ = test_users
        
        # Create messages with delays to ensure different timestamps
        message_ids = []
        for i in range(3):
            message = ChatMessage(
                conversation_id=test_conversation.id,
                sender_id=user1.id,
                content=f"Message {i}"
            )
            db_session.add(message)
            await db_session.flush()
            message_ids.append(message.id)
            await asyncio.sleep(0.1)
        
        await db_session.commit()
        
        response = await async_client.get(
            f"/api/conversations/{test_conversation.id}/messages",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Messages should be in reverse chronological order (newest first)
        for i, msg in enumerate(data["messages"]):
            assert msg["id"] == message_ids[2 - i]

    async def test_search_messages(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users,
        db_session: AsyncSession
    ):
        """Test message search functionality"""
        user1, user2 = test_users
        
        # Create messages with specific content
        messages_data = [
            "Hello, how are you?",
            "I am doing great!",
            "See you tomorrow",
            "The appointment is confirmed",
        ]
        
        for content in messages_data:
            message = ChatMessage(
                conversation_id=test_conversation.id,
                sender_id=user1.id if content.startswith("H") else user2.id,
                content=content
            )
            db_session.add(message)
        await db_session.commit()
        
        # Search for "appointment"
        response = await async_client.get(
            f"/api/conversations/{test_conversation.id}/messages/search?q=appointment",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["messages"]) == 1
        assert "appointment" in data["messages"][0]["content"].lower()

    async def test_mark_message_as_read(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users,
        db_session: AsyncSession
    ):
        """Test marking a message as read"""
        user1, user2 = test_users
        
        # Create message from user2
        message = ChatMessage(
            conversation_id=test_conversation.id,
            sender_id=user2.id,
            content="Test message"
        )
        db_session.add(message)
        await db_session.commit()
        
        # Mark as read by user1
        response = await async_client.post(
            f"/api/conversations/{test_conversation.id}/messages/{message.id}/mark-read",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        
        # Verify read status
        db_message = await db_session.get(ChatMessage, message.id)
        assert db_message.is_read is True


@pytest.mark.asyncio
class TestMessageSearch:
    """Test message search with various queries"""

    async def test_search_case_insensitive(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users,
        db_session: AsyncSession
    ):
        """Test that search is case-insensitive"""
        user1, _ = test_users
        
        message = ChatMessage(
            conversation_id=test_conversation.id,
            sender_id=user1.id,
            content="Hello World"
        )
        db_session.add(message)
        await db_session.commit()
        
        # Search with different cases
        for query in ["hello", "HELLO", "Hello", "hELLO"]:
            response = await async_client.get(
                f"/api/conversations/{test_conversation.id}/messages/search?q={query}",
                headers={"Authorization": f"Bearer user-{user1.id}"}
            )
            
            assert response.status_code == 200
            data = response.json()
            assert len(data["messages"]) == 1

    async def test_search_partial_match(
        self,
        async_client: AsyncClient,
        test_conversation,
        test_users,
        db_session: AsyncSession
    ):
        """Test that search finds partial matches"""
        user1, _ = test_users
        
        message = ChatMessage(
            conversation_id=test_conversation.id,
            sender_id=user1.id,
            content="The appointment is tomorrow at 2 PM"
        )
        db_session.add(message)
        await db_session.commit()
        
        response = await async_client.get(
            f"/api/conversations/{test_conversation.id}/messages/search?q=appoint",
            headers={"Authorization": f"Bearer user-{user1.id}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data["messages"]) == 1


@pytest.mark.asyncio
class TestMessageRepository:
    """Test message repository directly"""

    async def test_repository_create_message(
        self,
        db_session: AsyncSession,
        test_conversation,
        test_users
    ):
        """Test creating message via repository"""
        user1, _ = test_users
        repo = MessageRepository(db_session)
        
        message_data = MessageCreate(content="Test repository message")
        message = await repo.create(
            content=message_data.content,
            conversation_id=test_conversation.id,
            sender_id=user1.id
        )
        
        assert message is not None
        assert message.content == message_data.content
        assert message.sender_id == user1.id
        assert message.conversation_id == test_conversation.id

    async def test_repository_get_messages_count(
        self,
        db_session: AsyncSession,
        test_conversation,
        test_users
    ):
        """Test getting message count via repository"""
        user1, _ = test_users
        repo = MessageRepository(db_session)
        
        # Create 5 messages
        for i in range(5):
            await repo.create(
                content=f"Message {i}",
                conversation_id=test_conversation.id,
                sender_id=user1.id
            )
        
        count = await repo.get_message_count(test_conversation.id)
        assert count == 5

    async def test_repository_pagination(
        self,
        db_session: AsyncSession,
        test_conversation,
        test_users
    ):
        """Test pagination via repository"""
        user1, _ = test_users
        repo = MessageRepository(db_session)
        
        # Create 20 messages
        for i in range(20):
            await repo.create(
                content=f"Message {i}",
                conversation_id=test_conversation.id,
                sender_id=user1.id
            )
        
        # Get first page
        messages, total = await repo.get_messages_for_conversation(
            test_conversation.id,
            skip=0,
            limit=10
        )
        
        assert len(messages) == 10
        assert total == 20
        
        # Get second page
        messages, total = await repo.get_messages_for_conversation(
            test_conversation.id,
            skip=10,
            limit=10
        )
        
        assert len(messages) == 10
        assert total == 20
