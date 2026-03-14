"""
WebSocket connection manager for real-time messaging
"""

import json
import logging
from typing import Dict, Set, Callable, Any
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """
    Manages WebSocket connections for real-time messaging.
    
    Tracks active connections per conversation and enables broadcasting
    messages to all participants.
    """

    def __init__(self):
        """Initialize connection manager"""
        # conversation_id -> set of WebSocket connections
        self.active_connections: Dict[str, Set[WebSocket]] = {}
        # conversation_id -> set of user IDs
        self.conversation_users: Dict[str, Set[str]] = {}

    async def connect(self, conversation_id: str, websocket: WebSocket, user_id: str):
        """
        Register a new WebSocket connection.
        
        Args:
            conversation_id: ID of the conversation
            websocket: WebSocket connection object
            user_id: ID of the connected user
        """
        await websocket.accept()

        if conversation_id not in self.active_connections:
            self.active_connections[conversation_id] = set()
            self.conversation_users[conversation_id] = set()

        self.active_connections[conversation_id].add(websocket)
        self.conversation_users[conversation_id].add(user_id)

        logger.info(
            f"User {user_id} connected to conversation {conversation_id}. "
            f"Active connections: {len(self.active_connections[conversation_id])}"
        )

    def disconnect(self, conversation_id: str, websocket: WebSocket, user_id: str):
        """
        Unregister a WebSocket connection.
        
        Args:
            conversation_id: ID of the conversation
            websocket: WebSocket connection object
            user_id: ID of the disconnected user
        """
        if conversation_id in self.active_connections:
            self.active_connections[conversation_id].discard(websocket)

            if not self.active_connections[conversation_id]:
                # Clean up empty conversation
                del self.active_connections[conversation_id]
                del self.conversation_users[conversation_id]
            else:
                # Check if user has other connections
                ws_users = {
                    ws.user_id for ws in self.active_connections[conversation_id]
                    if hasattr(ws, "user_id")
                }
                if user_id not in ws_users:
                    self.conversation_users[conversation_id].discard(user_id)

            logger.info(
                f"User {user_id} disconnected from conversation {conversation_id}. "
                f"Remaining connections: {len(self.active_connections.get(conversation_id, set()))}"
            )

    async def broadcast(self, conversation_id: str, data: Dict[str, Any], exclude_user: str = None):
        """
        Broadcast a message to all connected clients in a conversation.
        
        Args:
            conversation_id: ID of the conversation
            data: Message data to broadcast
            exclude_user: Optional user ID to exclude from broadcast
        """
        if conversation_id not in self.active_connections:
            return

        disconnected = []
        message_json = json.dumps(data)

        for websocket in self.active_connections[conversation_id]:
            try:
                # Check if websocket has user_id attribute
                ws_user_id = getattr(websocket, "user_id", None)
                if exclude_user and ws_user_id == exclude_user:
                    continue

                await websocket.send_text(message_json)
            except RuntimeError as e:
                logger.warning(f"WebSocket send error: {e}")
                disconnected.append(websocket)

        # Clean up disconnected sockets
        for ws in disconnected:
            self.active_connections[conversation_id].discard(ws)

    async def send_to_user(
        self, conversation_id: str, user_id: str, data: Dict[str, Any]
    ):
        """
        Send a message to a specific user in a conversation.
        
        Args:
            conversation_id: ID of the conversation
            user_id: ID of the target user
            data: Message data to send
        """
        if conversation_id not in self.active_connections:
            return

        message_json = json.dumps(data)
        disconnected = []

        for websocket in self.active_connections[conversation_id]:
            ws_user_id = getattr(websocket, "user_id", None)
            if ws_user_id == user_id:
                try:
                    await websocket.send_text(message_json)
                except RuntimeError as e:
                    logger.warning(f"WebSocket send error: {e}")
                    disconnected.append(websocket)

        # Clean up disconnected sockets
        for ws in disconnected:
            self.active_connections[conversation_id].discard(ws)

    def get_conversation_participants(self, conversation_id: str) -> Set[str]:
        """
        Get list of users currently connected to a conversation.
        
        Args:
            conversation_id: ID of the conversation
            
        Returns:
            Set of user IDs currently connected
        """
        return self.conversation_users.get(conversation_id, set()).copy()

    def get_active_conversations(self) -> Dict[str, int]:
        """
        Get list of active conversations and connection counts.
        
        Returns:
            Dictionary mapping conversation ID to active connection count
        """
        return {
            conv_id: len(conns)
            for conv_id, conns in self.active_connections.items()
        }


# Global connection manager instance
manager = ConnectionManager()
