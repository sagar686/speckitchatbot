"""
WebSocket endpoint for real-time chat messaging
"""
import json
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db_session, AsyncSessionLocal
from src.websocket.manager import manager
from src.repositories.message_repository import MessageRepository
from src.models import ChatConversation, ChatMessage
from src.models.schemas import WebSocketMessage, WebSocketResponse
from src.errors import WebSocketError
from src.utils.datetime import now_utc, format_smart_time

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])


@router.websocket("/ws/conversations/{conversation_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    conversation_id: str,
    user_id: str = Query(..., description="User ID"),
):
    """
    WebSocket endpoint for real-time chat messaging.
    
    **Connection Requirements**:
    - conversation_id: Path parameter
    - user_id: Query parameter (required)
    
    **Message Format (Client → Server)**:
    ```json
    {
        "type": "message",
        "content": "Hello!",
        "sender_id": "user-123",
        "conversation_id": "conv-456",
        "metadata": {}
    }
    ```
    
    **Response Format (Server → Client)**:
    ```json
    {
        "type": "message",
        "data": {
            "id": "msg-789",
            "content": "Hello!",
            "sender_id": "user-123",
            "timestamp": "2024-01-01T12:00:00Z",
            "sender_name": "John",
            "sender_role": "patient"
        },
        "error": null,
        "timestamp": "2024-01-01T12:00:00Z"
    }
    ```
    
    Raises:
        WebSocketDisconnect: When client disconnects
    """
    try:
        # Get database session for conversation verification
        db = AsyncSessionLocal()

        # Verify conversation exists and user is participant
        conversation = await db.get(ChatConversation, conversation_id)
        if not conversation:
            await websocket.close(code=4004, reason="Conversation not found")
            return

        # Verify user is participant
        participant_ids = [p.id for p in conversation.participants]
        if user_id not in participant_ids:
            await websocket.close(code=4003, reason="Not authorized to access this conversation")
            return

        # Accept connection
        await websocket.accept()
        logger.info(
            f"WebSocket accepted: user={user_id}, conversation={conversation_id}"
        )

        # Connect user to conversation
        await manager.connect(conversation_id, websocket, user_id)
        logger.info(
            f"User {user_id} connected to conversation {conversation_id}. "
            f"Active: {manager.get_active_conversations()}"
        )

        # Notify others of presence
        await manager.broadcast(
            conversation_id,
            {
                "type": "presence",
                "data": {"user_id": user_id, "status": "online"},
                "timestamp": now_utc().isoformat(),
            },
            exclude_user=user_id,
        )

        try:
            # Main message loop
            while True:
                # Receive message from client
                data = await websocket.receive_json()

                # Parse message
                try:
                    message_data = WebSocketMessage(**data)
                except Exception as e:
                    # Send validation error
                    await websocket.send_json({
                        "type": "error",
                        "data": {},
                        "error": f"Invalid message format: {str(e)}",
                        "timestamp": now_utc().isoformat(),
                    })
                    continue

                # Verify conversation and sender
                if message_data.conversation_id != conversation_id:
                    await websocket.send_json({
                        "type": "error",
                        "data": {},
                        "error": "Message conversation does not match WebSocket conversation",
                        "timestamp": now_utc().isoformat(),
                    })
                    continue

                if message_data.sender_id != user_id:
                    await websocket.send_json({
                        "type": "error",
                        "data": {},
                        "error": "Sender ID does not match authenticated user",
                        "timestamp": now_utc().isoformat(),
                    })
                    continue

                # Handle different message types
                if message_data.type == "message":
                    await handle_chat_message(
                        ws=websocket,
                        conversation_id=conversation_id,
                        user_id=user_id,
                        message_data=message_data,
                        db=db,
                    )

                elif message_data.type == "typing":
                    # Broadcast typing indicator (don't persist)
                    await manager.broadcast(
                        conversation_id,
                        {
                            "type": "typing",
                            "data": {"user_id": user_id},
                            "timestamp": now_utc().isoformat(),
                        },
                        exclude_user=user_id,
                    )

                elif message_data.type == "reaction":
                    # Handle message reaction
                    await handle_message_reaction(
                        ws=websocket,
                        conversation_id=conversation_id,
                        user_id=user_id,
                        message_data=message_data,
                        db=db,
                    )

                else:
                    await websocket.send_json({
                        "type": "error",
                        "data": {},
                        "error": f"Unknown message type: {message_data.type}",
                        "timestamp": now_utc().isoformat(),
                    })

        except WebSocketDisconnect:
            # Handle client disconnection
            manager.disconnect(conversation_id, websocket, user_id)
            logger.info(f"User {user_id} disconnected from conversation {conversation_id}")

            # Notify others of departure
            await manager.broadcast(
                conversation_id,
                {
                    "type": "presence",
                    "data": {"user_id": user_id, "status": "offline"},
                    "timestamp": now_utc().isoformat(),
                },
            )

        except Exception as e:
            logger.error(
                f"WebSocket error for user {user_id}: {str(e)}",
                exc_info=True,
            )
            manager.disconnect(conversation_id, websocket, user_id)

    except Exception as e:
        logger.error(f"WebSocket connection error: {str(e)}", exc_info=True)
        raise


async def handle_chat_message(
    ws: WebSocket,
    conversation_id: str,
    user_id: str,
    message_data: WebSocketMessage,
    db: AsyncSession,
):
    """
    Handle incoming chat message: persist and broadcast.
    
    Args:
        ws: WebSocket connection
        conversation_id: ID of conversation
        user_id: ID of sender
        message_data: Parsed message data
        db: Database session
    """
    try:
        # Create message in database
        message_repo = MessageRepository(db)
        message = await message_repo.create_message(
            conversation_id=conversation_id,
            sender_id=user_id,
            content=message_data.content,
            metadata=message_data.metadata or {},
        )

        logger.info(f"Message {message.id} created for conversation {conversation_id}")

        # Refresh to get relationships
        await db.refresh(message)

        # Broadcast to all participants
        response_data = {
            "id": message.id,
            "conversation_id": message.conversation_id,
            "sender_id": message.sender_id,
            "sender_name": message.sender_name,
            "sender_role": message.sender_role,
            "content": message.content,
            "timestamp": message.created_at.isoformat(),
            "display_time": format_smart_time(message.created_at),
            "read_status": message.read_status,
        }

        await manager.broadcast(
            conversation_id,
            {
                "type": "message",
                "data": response_data,
                "error": None,
                "timestamp": now_utc().isoformat(),
            },
        )

        # Send confirmation to sender
        await ws.send_json({
            "type": "message_ack",
            "data": {"message_id": message.id},
            "error": None,
            "timestamp": now_utc().isoformat(),
        })

    except ValueError as e:
        logger.warning(f"Message validation error: {str(e)}")
        await ws.send_json({
            "type": "error",
            "data": {},
            "error": f"Message validation failed: {str(e)}",
            "timestamp": now_utc().isoformat(),
        })

    except Exception as e:
        logger.error(f"Error handling chat message: {str(e)}", exc_info=True)
        await ws.send_json({
            "type": "error",
            "data": {},
            "error": "Failed to send message. Please try again.",
            "timestamp": now_utc().isoformat(),
        })


async def handle_message_reaction(
    ws: WebSocket,
    conversation_id: str,
    user_id: str,
    message_data: WebSocketMessage,
    db: AsyncSession,
):
    """
    Handle message reaction (emoji/reaction).
    
    Args:
        ws: WebSocket connection
        conversation_id: ID of conversation
        user_id: ID of user
        message_data: Message data with reaction
        db: Database session
    """
    try:
        # Parse reaction from metadata
        reaction = message_data.metadata.get("reaction") if message_data.metadata else None
        message_id = message_data.metadata.get("message_id") if message_data.metadata else None

        if not reaction or not message_id:
            await ws.send_json({
                "type": "error",
                "data": {},
                "error": "Reaction requires 'reaction' and 'message_id' in metadata",
                "timestamp": now_utc().isoformat(),
            })
            return

        # Get message and add reaction
        message_repo = MessageRepository(db)
        message = await message_repo.get(message_id)

        if not message:
            await ws.send_json({
                "type": "error",
                "data": {},
                "error": f"Message {message_id} not found",
                "timestamp": now_utc().isoformat(),
            })
            return

        if message.conversation_id != conversation_id:
            await ws.send_json({
                "type": "error",
                "data": {},
                "error": "Message not in this conversation",
                "timestamp": now_utc().isoformat(),
            })
            return

        # Add reaction (in-memory, could be persisted)
        message.add_reaction(user_id, reaction)
        await db.commit()

        # Broadcast reaction update
        await manager.broadcast(
            conversation_id,
            {
                "type": "reaction",
                "data": {
                    "message_id": message_id,
                    "user_id": user_id,
                    "reaction": reaction,
                    "reactions": message.reactions,
                },
                "error": None,
                "timestamp": now_utc().isoformat(),
            },
        )

    except Exception as e:
        logger.error(f"Error handling reaction: {str(e)}", exc_info=True)
        await ws.send_json({
            "type": "error",
            "data": {},
            "error": "Failed to process reaction",
            "timestamp": now_utc().isoformat(),
        })
