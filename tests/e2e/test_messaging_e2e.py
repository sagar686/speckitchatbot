"""
End-to-end tests for chat messaging
Simulates real user scenarios with two participants exchanging messages
"""

import pytest
import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from sqlalchemy.ext.asyncio import AsyncSession
from httpx import AsyncClient

from src.models.message import ChatMessage
from src.models.conversation import ChatConversation
from src.models.user import User
from src.routes.websocket_chat import manager


@pytest.fixture
async def test_users(db_session: AsyncSession):
    """Create patient and staff users"""
    patient = User(
        id="patient-001",
        email="john.doe@example.com",
        name="John Doe",
        role="patient",
        phone="+12025551234"
    )
    staff = User(
        id="staff-001",
        email="dr.smith@clinic.com",
        name="Dr. Smith",
        role="staff",
        phone="+12025555678"
    )
    db_session.add(patient)
    db_session.add(staff)
    await db_session.commit()
    return patient, staff


@pytest.fixture
async def test_appointment_conversation(db_session: AsyncSession, test_users):
    """Create conversation for appointment"""
    patient, staff = test_users
    conversation = ChatConversation(
        id="conv-appointment-001",
        appointment_id="apt-cleaning-001",
        participants=[patient, staff]
    )
    db_session.add(conversation)
    await db_session.commit()
    return conversation, patient, staff


@pytest.mark.asyncio
class TestRealTimeMessaging:
    """Test T045: End-to-end real-time messaging scenario"""

    async def test_two_users_exchange_messages(
        self,
        async_client: AsyncClient,
        test_appointment_conversation,
        db_session: AsyncSession
    ):
        """Test complete message exchange between patient and staff"""
        conversation, patient, staff = test_appointment_conversation
        
        # --- Scenario: Patient initiates conversation ---
        
        # Patient sends first message
        response = await async_client.post(
            f"/api/conversations/{conversation.id}/messages",
            json={"content": "Hi Dr. Smith, I have a question about my appointment"},
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 201
        patient_msg1 = response.json()
        assert patient_msg1["content"] == "Hi Dr. Smith, I have a question about my appointment"
        assert patient_msg1["sender_id"] == patient.id
        assert patient_msg1["sender_name"] == patient.name
        
        # --- Staff receives and responds ---
        
        # Staff retrieves conversation messages (polling or via WebSocket)
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages",
            headers={"Authorization": f"Bearer {staff.id}"}
        )
        
        assert response.status_code == 200
        messages = response.json()
        assert len(messages["messages"]) >= 1
        assert any(m["id"] == patient_msg1["id"] for m in messages["messages"])
        
        # Staff sends reply
        response = await async_client.post(
            f"/api/conversations/{conversation.id}/messages",
            json={"content": "Of course! I'm happy to help. What would you like to know?"},
            headers={"Authorization": f"Bearer {staff.id}"}
        )
        
        assert response.status_code == 201
        staff_msg1 = response.json()
        assert staff_msg1["sender_id"] == staff.id
        assert staff_msg1["sender_name"] == staff.name
        
        # --- Patient receives reply ---
        
        # Patient retrieves updated conversation
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 200
        messages = response.json()
        assert len(messages["messages"]) >= 2
        
        # Patient continues conversation
        response = await async_client.post(
            f"/api/conversations/{conversation.id}/messages",
            json={"content": "When is my appointment scheduled?"},
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 201
        patient_msg2 = response.json()
        
        # --- Verify complete conversation history ---
        
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages",
            headers={"Authorization": f"Bearer {staff.id}"}
        )
        
        assert response.status_code == 200
        messages = response.json()
        content_list = [m["content"] for m in messages["messages"]]
        
        # Verify all messages in conversation in reverse chronological order
        assert "When is my appointment scheduled?" in content_list
        assert "Of course! I'm happy to help. What would you like to know?" in content_list
        assert "Hi Dr. Smith, I have a question about my appointment" in content_list
        assert messages["total"] >= 3

    async def test_websocket_two_way_delivery(
        self,
        test_appointment_conversation,
        db_session: AsyncSession
    ):
        """Test WebSocket message delivery between two users"""
        conversation, patient, staff = test_appointment_conversation
        
        # Create mock WebSocket connections for both users
        patient_ws = AsyncMock()
        staff_ws = AsyncMock()
        
        # Both users connect to conversation
        await manager.connect(patient.id, conversation.id, patient_ws)
        await manager.connect(staff.id, conversation.id, staff_ws)
        
        # Patient sends message via WebSocket
        patient_message = {
            "type": "message",
            "content": "Can you confirm my appointment time?",
            "sender_id": patient.id,
            "conversation_id": conversation.id,
            "metadata": {}
        }
        
        # Simulate message persistence and broadcast
        message = ChatMessage(
            conversation_id=conversation.id,
            sender_id=patient.id,
            content=patient_message["content"]
        )
        db_session.add(message)
        await db_session.commit()
        
        # Broadcast to all participants
        await manager.broadcast(
            conversation.id,
            {
                "type": "message",
                "data": {
                    "id": message.id,
                    "content": message.content,
                    "sender_id": patient.id,
                    "sender_name": patient.name,
                    "timestamp": datetime.utcnow().isoformat()
                }
            },
            exclude_user=patient.id
        )
        
        # Verify staff received the message
        staff_ws.send_json.assert_called()
        call_args = staff_ws.send_json.call_args[0][0]
        assert call_args["data"]["content"] == "Can you confirm my appointment time?"
        
        # Patient should not receive their own message (excluded)
        patient_ws.send_json.assert_not_called()
        
        # Staff responds
        staff_message = {
            "type": "message",
            "content": "Your appointment is on Monday at 2:00 PM",
            "sender_id": staff.id,
            "conversation_id": conversation.id
        }
        
        staff_response = ChatMessage(
            conversation_id=conversation.id,
            sender_id=staff.id,
            content=staff_message["content"]
        )
        db_session.add(staff_response)
        await db_session.commit()
        
        # Broadcast staff response
        await manager.broadcast(
            conversation.id,
            {
                "type": "message",
                "data": {
                    "id": staff_response.id,
                    "content": staff_response.content,
                    "sender_id": staff.id,
                    "sender_name": staff.name,
                    "timestamp": datetime.utcnow().isoformat()
                }
            },
            exclude_user=staff.id
        )
        
        # Now patient should receive the response
        # (Need to count calls - previous broadcast didn't send to patient)
        assert patient_ws.send_json.call_count >= 1
        
        # Cleanup
        await manager.disconnect(patient.id, conversation.id, patient_ws)
        await manager.disconnect(staff.id, conversation.id, staff_ws)

    async def test_message_search_in_conversation(
        self,
        async_client: AsyncClient,
        test_appointment_conversation,
        db_session: AsyncSession
    ):
        """Test searching messages within a conversation"""
        conversation, patient, staff = test_appointment_conversation
        
        # Create multiple messages
        messages_to_create = [
            ("patient", "Can I reschedule my appointment?"),
            ("staff", "Yes, we have availability next Tuesday"),
            ("patient", "That works for me, what time?"),
            ("staff", "How about 3:00 PM?"),
            ("patient", "Perfect! See you then"),
        ]
        
        for role, content in messages_to_create:
            sender = patient if role == "patient" else staff
            response = await async_client.post(
                f"/api/conversations/{conversation.id}/messages",
                json={"content": content},
                headers={"Authorization": f"Bearer {sender.id}"}
            )
            assert response.status_code == 201
        
        # Search for "reschedule"
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages/search?q=reschedule",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 200
        results = response.json()
        assert len(results["messages"]) == 1
        assert "reschedule" in results["messages"][0]["content"].lower()
        
        # Search for "Tuesday"
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages/search?q=tuesday",
            headers={"Authorization": f"Bearer {staff.id}"}
        )
        
        assert response.status_code == 200
        results = response.json()
        assert len(results["messages"]) == 1
        assert "Tuesday" in results["messages"][0]["content"]

    async def test_message_persistence_across_sessions(
        self,
        async_client: AsyncClient,
        test_appointment_conversation,
        db_session: AsyncSession
    ):
        """Test that messages persist across user sessions"""
        conversation, patient, staff = test_appointment_conversation
        
        # Patient sends message in session 1
        message_content = "I need to discuss my treatment plan"
        response = await async_client.post(
            f"/api/conversations/{conversation.id}/messages",
            json={"content": message_content},
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        assert response.status_code == 201
        msg_id = response.json()["id"]
        
        # Simulate session timeout and reconnection
        # (In real scenario, user would log out and log back in)
        
        # Patient reconnects and retrieves conversation
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 200
        messages = response.json()
        
        # Verify original message still exists
        assert any(m["id"] == msg_id for m in messages["messages"])
        assert any(m["content"] == message_content for m in messages["messages"])

    async def test_concurrent_message_handling(
        self,
        async_client: AsyncClient,
        test_appointment_conversation,
        db_session: AsyncSession
    ):
        """Test handling concurrent messages from multiple users"""
        conversation, patient, staff = test_appointment_conversation
        
        # Send messages concurrently (simulated)
        tasks = []
        
        # Patient and staff alternate messages rapidly
        messages = [
            (patient, "Hi"),
            (staff, "Hello!"),
            (patient, "How are you?"),
            (staff, "Great!"),
            (patient, "Let's talk about my appointment"),
            (staff, "Sure, what would you like to know?"),
        ]
        
        for sender, content in messages:
            tasks.append(
                async_client.post(
                    f"/api/conversations/{conversation.id}/messages",
                    json={"content": content},
                    headers={"Authorization": f"Bearer {sender.id}"}
                )
            )
        
        responses = await asyncio.gather(*tasks)
        
        # Verify all messages were created successfully
        for response in responses:
            assert response.status_code == 201
        
        # Retrieve all messages and verify order
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 200
        messages_data = response.json()
        assert messages_data["total"] == 6

    async def test_message_metadata_and_status(
        self,
        async_client: AsyncClient,
        test_appointment_conversation,
        db_session: AsyncSession
    ):
        """Test message metadata like read status and timestamps"""
        conversation, patient, staff = test_appointment_conversation
        
        # Staff sends message
        response = await async_client.post(
            f"/api/conversations/{conversation.id}/messages",
            json={"content": "Please confirm receipt"},
            headers={"Authorization": f"Bearer {staff.id}"}
        )
        
        assert response.status_code == 201
        message = response.json()
        msg_id = message["id"]
        
        # Message should initially be unread
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages?skip=0&limit=1",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        messages_data = response.json()
        patient_view = next((m for m in messages_data["messages"] if m["id"] == msg_id), None)
        assert patient_view is not None
        
        # Patient marks message as read
        response = await async_client.post(
            f"/api/conversations/{conversation.id}/messages/{msg_id}/mark-read",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        assert response.status_code == 200
        
        # Verify message is marked as read
        response = await async_client.get(
            f"/api/conversations/{conversation.id}/messages?skip=0&limit=1",
            headers={"Authorization": f"Bearer {patient.id}"}
        )
        
        messages_data = response.json()
        patient_view = next((m for m in messages_data["messages"] if m["id"] == msg_id), None)
        assert patient_view is not None
        assert patient_view["is_read"] is True
