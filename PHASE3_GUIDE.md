## Phase 3 Quick Reference: Real-Time Messaging Implementation

**Goal**: Enable real-time message exchange between patients and dental staff  
**Estimated Duration**: 40-50 hours  
**Success Criteria**: <1 second message latency, full persistence, searchable messages

---

## Task Breakdown (22 Tasks)

### Section 3A: Database & Models (2 tasks)
```
T024: ChatMessage model (already exists but needs repository)
T025: Message repository with:
  - create_message(message_in: MessageCreate) -> ChatMessage
  - get_messages_for_conversation(conversation_id, skip, limit) -> List[ChatMessage]
  - mark_as_read(message_id, user_id) -> ChatMessage
```

### Section 3B: Backend API - WebSocket (7 tasks)
```
T026: Implement WebSocket endpoint /ws/conversations/{conversation_id}
  - Accept WebSocket connection
  - Authenticate user via query param or header
  - Verify user is appointment participant

T027: Message broadcast logic
  - Receive message from one client
  - Broadcast to all conversation participants
  - Use: from src.websocket.manager import manager
  - Code: await manager.broadcast(conversation_id, message_json)

T028: Message persistence in WebSocket handler
  - Before broadcasting, save to database
  - Use message repository create_message()
  - Store sender_id, conversation_id, content, timestamp

T029: Message validation
  - Max length: 5000 characters
  - Required fields: content, sender_id
  - Reject empty or malformed messages

T030: Timezone handling
  - Convert server UTC time to user timezone
  - Store with timezone info in database
  - Return in API responses

T031: Sender identification
  - Attach user name and role to message metadata
  - Include in broadcast payload
  - Use for frontend display

T032: Error handling for WebSocket
  - Handle client disconnection gracefully
  - Implement message queueing for reconnects
  - Log errors for debugging
```

### Section 3C: Backend API - REST Endpoints (3 tasks)
```
T033: POST /api/conversations/{conversation_id}/messages
  - Create new message
  - Body: { "content": "..." }
  - Return: Created message with all fields

T034: GET /api/conversations/{conversation_id}/messages
  - Retrieve messages with pagination
  - Query params: limit=50, offset=0
  - Response: List of messages ordered by created_at

T035: Authorization checks
  - Verify user_id from X-User-ID header
  - Verify user is conversation participant
  - Use: from src.models import ChatConversation
  - Use: conversation.is_participant(user_id)
```

### Section 3D: Frontend - Chat Interface (7 tasks)
```
T036: Chat page template (templates/chat.html)
  - Message list container
  - Message input field
  - Send button
  - Header with appointment info

T037: Chat styles (static/styles/chat.css)
  - Message bubbles (left/right alignment)
  - Input field styling with focus states
  - Responsive mobile layout
  - Animations for new messages

T038: WebSocket client (static/js/websocket.js)
  - Connect to /ws/conversations/{id}
  - Send JSON: { type: "message", content: "..." }
  - Receive and parse: { id, sender_id, content, timestamp }
  - Handle reconnection on disconnect

T039: Message display module (static/js/messages.js)
  - Render message in DOM
  - Format timestamp with formatRelativeTime() from utils.js
  - Auto-scroll to newest message
  - Show sender name/role

T040: Message input validation (static/js/messages.js)
  - Check length <= 5000 chars
  - Prevent empty messages
  - Show character count
  - Disable send button when invalid

T041: Notification system (static/js/notifications.js)
  - Show toast when message sent
  - Show error notification if send fails
  - Auto-dismiss after 5 seconds
  - Use: showSuccess(), showError() from utils.js

T042: Local message queueing (static/js/websocket.js)
  - Queue messages while disconnected
  - Automatically retry when reconnected
  - Persist queue in localStorage for resilience
```

### Section 3E: Integration & Testing (3 tasks)
```
T043: Message creation endpoint tests (tests/test_messages.py)
  - POST /api/conversations/{id}/messages creates message
  - Message saved to database
  - Response includes all fields

T044: WebSocket integration test (tests/conftest.py or tests/test_websocket.py)
  - Connect two WebSocket clients
  - Send message from client A
  - Verify client B receives message
  - Verify message persisted to database

T045: End-to-end test (tests/e2e_messaging.py)
  - Create appointment in database
  - Create conversation + two users
  - User A connects WebSocket
  - User B connects WebSocket
  - User A sends: "Can we reschedule?"
  - User B receives message
  - Verify message in database
  - Verify <1 second latency
```

---

## Key Code Files to Create/Modify

### New Files
```
src/repositories/message_repository.py    # 100+ lines
src/routes/messages.py                    # 150+ lines (POST & GET endpoints)
src/routes/websocket.py                   # 200+ lines (WebSocket endpoint)
static/js/websocket.js                    # 200+ lines (client + queue)
static/js/messages.js                     # 150+ lines (display + validation)
static/js/notifications.js                # 100+ lines (toast system)
static/styles/chat.css                    # 200+ lines
templates/chat.html                       # 100+ lines
tests/test_messages.py                    # 150+ lines
tests/test_websocket.py                   # 200+ lines
tests/e2e_messaging.py                    # 100+ lines
```

### Files to Modify
```
src/app.py                                # Add routes + WebSocket endpoint
main.py                                   # No changes needed
```

---

## Implementation Order

### Step 1: Build Backend Foundation (Days 1-2)
```
1. Create message repository (T024-T025)
2. Create REST endpoints (T033-T035)
3. Test endpoints with curl/Postman
```

### Step 2: Real-Time Communication (Days 3-4)
```
1. Implement WebSocket endpoint (T026)
2. Add message persistence (T028)
3. Implement broadcast logic (T027)
4. Add error handling (T032)
```

### Step 3: Frontend Components (Days 5-6)
```
1. Create chat template (T036)
2. Add styling (T037)
3. Implement WebSocket client (T038)
4. Message display & formatting (T039)
5. Input validation (T040)
```

### Step 4: Polish & Testing (Days 7)
```
1. Add notifications (T041)
2. Message queueing (T042)
3. Write integration tests (T043-T045)
4. Performance testing
5. Error case testing
```

---

## Critical Code Patterns

### Message Repository Pattern
```python
# In src/repositories/message_repository.py
from src.repositories.base import BaseRepository
from src.models import ChatMessage

class MessageRepository(BaseRepository[ChatMessage]):
    async def create_message(self, message_in):
        """Create and persist new message"""
        message = ChatMessage(
            conversation_id=message_in.conversation_id,
            sender_id=message_in.sender_id,
            content=message_in.content,
        )
        self.db.add(message)
        await self.db.commit()
        return message
    
    async def get_messages_for_conversation(self, conversation_id, skip, limit):
        """Get paginated messages"""
        return await self.list_by_filter(
            skip=skip,
            limit=limit,
            conversation_id=conversation_id
        )
```

### WebSocket Endpoint Pattern
```python
# In src/routes/websocket.py
from fastapi import WebSocket, WebSocketDisconnect
from src.websocket.manager import manager

@app.websocket("/ws/conversations/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    user_id = websocket.query_params.get("user_id")
    
    # Verify participant
    conversation = await get_conversation(conversation_id)
    if not conversation.is_participant(user_id):
        await websocket.close(code=4003, reason="Not authorized")
        return
    
    await manager.connect(conversation_id, websocket, user_id)
    try:
        while True:
            data = await websocket.receive_json()
            # Save to database
            message = await message_repo.create_message({...})
            # Broadcast to all
            await manager.broadcast(conversation_id, message.to_dict())
    except WebSocketDisconnect:
        manager.disconnect(conversation_id, websocket, user_id)
```

### WebSocket Client Pattern
```javascript
// In static/js/websocket.js
class ChatClient {
  constructor(conversationId, userId) {
    this.ws = new WebSocket(
      `/ws/conversations/${conversationId}?user_id=${userId}`
    );
    this.messageQueue = [];
    
    this.ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      this.onMessageReceived(message);
    };
  }
  
  sendMessage(content) {
    if (this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({
        type: "message",
        content: content
      }));
    } else {
      this.messageQueue.push(content);
    }
  }
}
```

---

## Testing Strategy

### Unit Tests
- Message repository CRUD operations
- Message validation logic
- Presence tracking

### Integration Tests
- WebSocket connection/disconnection
- Message broadcast to multiple clients
- Database persistence after reconnection
- Authorization checks

### E2E Tests
- Full user journey: login → create conversation → send/receive messages
- Message latency measurement
- Error scenarios: network disconnect, invalid input, unauthorized access

### Performance Tests
- 100+ concurrent WebSocket connections
- 1000+ messages per conversation
- Message latency <1 second

---

## Success Metrics

### Functional
- ✅ Messages sent from one user received by all participants
- ✅ All messages persisted in database
- ✅ Messages retrievable via REST API with pagination
- ✅ Message history displays with correct timestamps

### Performance
- ✅ Message latency <1 second average
- ✅ <100ms 95th percentile latency
- ✅ Can handle 100+ concurrent connections per conversation

### Code Quality
- ✅ >80% test coverage
- ✅ All type hints in place
- ✅ Proper error handling and logging
- ✅ No linting errors (black, flake8, mypy)

### User Experience
- ✅ Auto-scroll to new messages
- ✅ Clear message sender identification
- ✅ Timestamps show relative time (e.g., "2 min ago")
- ✅ Error messages displayed to user
- ✅ Responsive design on mobile

---

## Common Pitfalls to Avoid

```
❌ Not awaiting async operations
✅ Use: await message_repo.create_message(...)

❌ Not validating conversation membership
✅ Use: if not conversation.is_participant(user_id): raise ForbiddenError

❌ Blocking operations in WebSocket handler
✅ Use: await async_operation() instead of sync calls

❌ Not handling WebSocketDisconnect exception
✅ Wrap: try/except WebSocketDisconnect

❌ Broadcasting without saving first
✅ Save to DB first, then broadcast

❌ Forgetting to add authentication headers
✅ Include: X-User-ID, X-User-Email, X-User-Role headers

❌ Not testing error scenarios
✅ Test: unauthorized access, invalid data, disconnections
```

---

## Resources

**Code References from Phase 2**:
- Connection Manager: `src/websocket/manager.py`
- Authentication: `src/auth.py` + `src/middleware/auth.py`
- Error Classes: `src/errors.py`
- Base Repository: `src/repositories/base.py`
- Frontend Utils: `static/js/utils.js`

**Documentation**:
- FastAPI WebSocket: https://fastapi.tiangolo.com/advanced/websockets/
- SQLAlchemy Async: https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- WebSocket API: https://developer.mozilla.org/en-US/docs/Web/API/WebSocket

**Useful CLI Commands**:
```bash
# Test WebSocket with curl
websocat ws://localhost:8000/ws/conversations/conv-123

# Monitor database changes
sqlite3 test.db ".mode line" "SELECT * FROM chat_messages ORDER BY created_at DESC LIMIT 5"

# Check active connections
psql -c "SELECT * FROM pg_stat_activity WHERE datname='dbname'"
```

---

## Gotchas & Lessons Learned

1. **Async Context**: WebSocket handlers require async context. All database calls must use AsyncSessionLocal.

2. **Connection Cleanup**: The ConnectionManager automatically cleans up when last client in a conversation disconnects. No manual cleanup needed.

3. **Timestamp Handling**: Always store in UTC (timezone.utc). Convert to user timezone in API response.

4. **Message Ordering**: Database indexes created on (conversation_id, created_at) for efficient retrieval.

5. **Error Messages**: Include detail in error response. Frontend can display to user.

6. **Rate Limiting**: Consider adding rate limiting (Phase 4) to prevent message spam.

7. **Offline Messages**: Queue messages in localStorage when offline (T042). Retry on reconnect.

---

## Next Phase (Phase 4)

After Phase 3 is complete and tests pass:
- Message history with pagination (T046-T061)
- User presence indicators (T062-T075)
- These can be implemented in parallel with Phase 3 if team has capacity
