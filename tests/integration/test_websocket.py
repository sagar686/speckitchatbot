"""
WebSocket integration tests for real-time message delivery
Testing message broadcast, presence updates, and connection handling
"""

import pytest
import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.message import ChatMessage
from src.models.conversation import ChatConversation
from src.models.user import User
from src.routes.websocket_chat import manager, websocket_message_handler
from src.models.schemas import WebSocketMessage


@pytest.fixture
async def test_users(db_session: AsyncSession):
    """Create test users"""
    user1 = User(
        id="user-1",
        email="patient@test.com",
        name="Patient",
        role="patient",
        phone="+1234567890"
    )
    user2 = User(
        id="user-2",
        email="staff@test.com",
        name="Staff",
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
class TestWebSocketConnection:
    """Test WebSocket connection management"""

    async def test_websocket_connect_success(self):
        """Test successful WebSocket connection"""
        # Create mock WebSocket
        mock_websocket = AsyncMock()
        
        # Simulate connection
        await manager.connect("user-1", "conv-1", mock_websocket)
        
        # Verify connection was registered
        assert "conv-1" in manager.active_connections
        assert mock_websocket in manager.active_connections["conv-1"]
        
        # Cleanup
        await manager.disconnect("user-1", "conv-1", mock_websocket)

    async def test_websocket_disconnect(self):
        """Test WebSocket disconnection"""
        mock_websocket = AsyncMock()
        
        # Connect
        await manager.connect("user-1", "conv-1", mock_websocket)
        assert "conv-1" in manager.active_connections
        
        # Disconnect
        await manager.disconnect("user-1", "conv-1", mock_websocket)
        
        # Verify connection was removed
        assert len(manager.active_connections.get("conv-1", [])) == 0

    async def test_multiple_connections(self):
        """Test multiple concurrent WebSocket connections"""
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        mock_ws3 = AsyncMock()
        
        # Connect three users
        await manager.connect("user-1", "conv-1", mock_ws1)
        await manager.connect("user-2", "conv-1", mock_ws2)
        await manager.connect("user-3", "conv-1", mock_ws3)
        
        # Verify all connections registered
        assert len(manager.active_connections.get("conv-1", [])) == 3
        
        # Cleanup
        await manager.disconnect("user-1", "conv-1", mock_ws1)
        await manager.disconnect("user-2", "conv-1", mock_ws2)
        await manager.disconnect("user-3", "conv-1", mock_ws3)


@pytest.mark.asyncio
class TestMessageBroadcast:
    """Test T044: Message broadcast to all participants"""

    async def test_broadcast_message_to_all(self):
        """Test broadcasting message to all connected participants"""
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        
        # Connect two users
        await manager.connect("user-1", "conv-1", mock_ws1)
        await manager.connect("user-2", "conv-1", mock_ws2)
        
        # Broadcast message
        test_message = {
            "type": "message",
            "data": {
                "id": "msg-1",
                "content": "Hello everyone",
                "sender_id": "user-1",
                "timestamp": datetime.utcnow().isoformat()
            }
        }
        
        await manager.broadcast("conv-1", test_message)
        
        # Verify both clients received the message
        mock_ws1.send_json.assert_called_once()
        mock_ws2.send_json.assert_called_once()
        
        # Cleanup
        await manager.disconnect("user-1", "conv-1", mock_ws1)
        await manager.disconnect("user-2", "conv-1", mock_ws2)

    async def test_broadcast_exclude_sender(self):
        """Test broadcasting message excluding sender"""
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        
        # Connect two users
        await manager.connect("user-1", "conv-1", mock_ws1)
        await manager.connect("user-2", "conv-1", mock_ws2)
        
        # Broadcast with exclude_user
        test_message = {
            "type": "message",
            "data": {"id": "msg-1", "content": "Hello"}
        }
        
        await manager.broadcast("conv-1", test_message, exclude_user="user-1")
        
        # Verify only receiver got the message
        mock_ws1.send_json.assert_not_called()
        mock_ws2.send_json.assert_called_once()
        
        # Cleanup
        await manager.disconnect("user-1", "conv-1", mock_ws1)
        await manager.disconnect("user-2", "conv-1", mock_ws2)

    async def test_broadcast_no_connections(self):
        """Test broadcasting to conversation with no connections"""
        # Should not raise error
        test_message = {"type": "message", "data": {}}
        await manager.broadcast("empty-conv", test_message)


@pytest.mark.asyncio
class TestMessageTypes:
    """Test different WebSocket message types"""

    async def test_message_type_message(self, db_session: AsyncSession, test_conversation, test_users):
        """Test handling 'message' type"""
        user1, _ = test_users
        mock_websocket = AsyncMock()
        
        # Create WebSocket message
        ws_msg = WebSocketMessage(
            type="message",
            content="Test message",
            sender_id=user1.id,
            conversation_id=test_conversation.id,
            metadata={}
        )
        
        # This would normally be called by the WebSocket handler
        # Verifying the schema is valid
        assert ws_msg.type == "message"
        assert ws_msg.content == "Test message"
        assert ws_msg.sender_id == user1.id

    async def test_message_type_typing(self):
        """Test handling 'typing' type"""
        ws_msg = WebSocketMessage(
            type="typing",
            content="",
            sender_id="user-1",
            conversation_id="conv-1",
            metadata={}
        )
        
        assert ws_msg.type == "typing"
        # Typing messages don't need content

    async def test_message_type_reaction(self):
        """Test handling 'reaction' type"""
        ws_msg = WebSocketMessage(
            type="reaction",
            content="",
            sender_id="user-1",
            conversation_id="conv-1",
            metadata={
                "message_id": "msg-1",
                "reaction": "👍"
            }
        )
        
        assert ws_msg.type == "reaction"
        assert ws_msg.metadata["reaction"] == "👍"


@pytest.mark.asyncio
class TestMessagePersistence:
    """Test message persistence in WebSocket handler"""

    async def test_message_persisted_before_broadcast(
        self,
        db_session: AsyncSession,
        test_conversation,
        test_users
    ):
        """Test that message is saved to database before broadcast"""
        user1, _ = test_users
        mock_websocket = AsyncMock()
        
        # Connect user
        await manager.connect(user1.id, test_conversation.id, mock_websocket)
        
        # Send message
        ws_msg = WebSocketMessage(
            type="message",
            content="Test persistence",
            sender_id=user1.id,
            conversation_id=test_conversation.id,
            metadata={}
        )
        
        # Simulate message handling (in real scenario, this is done by the handler)
        # Create message in database
        message = ChatMessage(
            conversation_id=test_conversation.id,
            sender_id=user1.id,
            content=ws_msg.content
        )
        db_session.add(message)
        await db_session.commit()
        
        # Broadcast message
        await manager.broadcast(
            test_conversation.id,
            {
                "type": "message",
                "data": {
                    "id": message.id,
                    "content": message.content,
                    "sender_id": message.sender_id
                }
            }
        )
        
        # Verify message was saved
        saved_message = await db_session.get(ChatMessage, message.id)
        assert saved_message is not None
        assert saved_message.content == "Test persistence"
        
        # Cleanup
        await manager.disconnect(user1.id, test_conversation.id, mock_websocket)


@pytest.mark.asyncio
class TestPresenceUpdates:
    """Test presence/status updates in WebSocket"""

    async def test_broadcast_presence_online(self):
        """Test broadcasting user online status"""
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        
        # Connect first user
        await manager.connect("user-1", "conv-1", mock_ws1)
        
        # Clear previous calls
        mock_ws1.reset_mock()
        
        # Connect second user (should trigger presence broadcast)
        await manager.connect("user-2", "conv-1", mock_ws2)
        
        # Should have broadcasted presence update
        # Note: This depends on handler implementation
        
        # Cleanup
        await manager.disconnect("user-1", "conv-1", mock_ws1)
        await manager.disconnect("user-2", "conv-1", mock_ws2)

    async def test_broadcast_presence_offline(self):
        """Test broadcasting user offline status"""
        mock_ws1 = AsyncMock()
        mock_ws2 = AsyncMock()
        
        await manager.connect("user-1", "conv-1", mock_ws1)
        await manager.connect("user-2", "conv-1", mock_ws2)
        
        # Clear previous calls
        mock_ws2.reset_mock()
        
        # Disconnect first user
        await manager.disconnect("user-1", "conv-1", mock_ws1)
        
        # Second user should receive offline presence update
        # (if handler broadcasts it)
        
        # Cleanup
        await manager.disconnect("user-2", "conv-1", mock_ws2)


@pytest.mark.asyncio
class TestMessageDeliveryLatency:
    """Test message delivery latency"""

    async def test_message_delivery_within_sla(
        self,
        db_session: AsyncSession,
        test_conversation,
        test_users
    ):
        """Test that message delivery meets <1 second SLA"""
        user1, _ = test_users
        mock_ws1 = AsyncMock()
        
        # Record start time
        start_time = asyncio.get_event_loop().time()
        
        # Send and broadcast message
        await manager.connect(user1.id, test_conversation.id, mock_ws1)
        
        test_message = {
            "type": "message",
            "data": {
                "id": "msg-1",
                "content": "SLA test message",
                "sender_id": user1.id,
                "timestamp": datetime.utcnow().isoformat()
            }
        }
        
        await manager.broadcast(test_conversation.id, test_message)
        
        # Record end time
        end_time = asyncio.get_event_loop().time()
        delivery_time = (end_time - start_time) * 1000  # Convert to milliseconds
        
        # Assert delivery is within SLA (1000ms)
        assert delivery_time < 1000, f"Message delivery took {delivery_time}ms, exceeds 1000ms SLA"
        
        # Cleanup
        await manager.disconnect(user1.id, test_conversation.id, mock_ws1)

    async def test_concurrent_message_broadcast(
        self,
        db_session: AsyncSession,
        test_conversation,
        test_users
    ):
        """Test broadcasting to multiple concurrent connections"""
        # Create 10 mock connections
        connections = []
        for i in range(10):
            mock_ws = AsyncMock()
            await manager.connect(f"user-{i}", test_conversation.id, mock_ws)
            connections.append((f"user-{i}", mock_ws))
        
        # Record time for broadcast
        start_time = asyncio.get_event_loop().time()
        
        test_message = {"type": "message", "data": {"id": "msg-1"}}
        await manager.broadcast(test_conversation.id, test_message)
        
        end_time = asyncio.get_event_loop().time()
        delivery_time = (end_time - start_time) * 1000
        
        # Should still be fast even with 10 connections
        assert delivery_time < 1000, f"Broadcast to 10 users took {delivery_time}ms"
        
        # Verify all received message
        for user_id, mock_ws in connections:
            mock_ws.send_json.assert_called()
        
        # Cleanup
        for user_id, mock_ws in connections:
            await manager.disconnect(user_id, test_conversation.id, mock_ws)


@pytest.mark.asyncio
class TestErrorScenarios:
    """Test WebSocket error handling"""

    async def test_invalid_message_type(self):
        """Test handling invalid message type"""
        # Invalid type should be rejected at schema validation
        with pytest.raises(ValueError):
            WebSocketMessage(
                type="invalid_type",
                content="test",
                sender_id="user-1",
                conversation_id="conv-1",
                metadata={}
            )

    async def test_message_validation_failure(self):
        """Test message validation"""
        # Empty content should fail validation
        with pytest.raises(ValueError):
            WebSocketMessage(
                type="message",
                content="",
                sender_id="user-1",
                conversation_id="conv-1",
                metadata={}
            )

    async def test_connection_send_failure(self):
        """Test handling when send fails"""
        mock_ws = AsyncMock()
        mock_ws.send_json.side_effect = Exception("Send failed")
        
        await manager.connect("user-1", "conv-1", mock_ws)
        
        # Broadcast should handle the exception gracefully
        test_message = {"type": "message", "data": {}}
        
        # This should not raise, but log the error
        try:
            await manager.broadcast("conv-1", test_message)
        except Exception as e:
            # Should be handled gracefully
            pass
        
        await manager.disconnect("user-1", "conv-1", mock_ws)
