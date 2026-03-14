---
description: "Task list for Real-Time Appointment Chat System implementation"
---

# Tasks: Real-Time Appointment Chat System

**Input**: Design documents from `/specs/001-appointment-chat/`
**Prerequisites**: spec.md (completed)
**Feature Branch**: `001-appointment-chat`

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Tech Stack
- **Backend**: Python 3.11+ with FastAPI
- **Frontend**: Vanilla HTML, CSS, JavaScript (minimal dependencies)
- **Messaging**: WebSocket for real-time communication
- **Database**: SQLite (development), PostgreSQL (production)
- **Styling**: CSS Grid/Flexbox (no frameworks)

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic project structure

- [X] T001 Create project directory structure: `src/`, `tests/`, `static/`, `templates/`, `migrations/`
- [X] T002 Initialize Python project with FastAPI, SQLAlchemy ORM, and required dependencies in `pyproject.toml`
- [X] T003 [P] Create database models base classes in `src/models/__init__.py` (SQLAlchemy declarative base)
- [X] T004 [P] Configure FastAPI application instance in `src/app.py` with CORS middleware
- [X] T005 [P] Setup environment configuration (`.env` template) for database URL, secret keys, and WebSocket settings
- [X] T006 [P] Create database initialization script `src/database.py` with connection management
- [X] T007 Configure linting tools (Black, Flake8) and formatters in `pyproject.toml`
- [X] T008 [P] Create base route structure in `src/routes/__init__.py`
- [X] T009 [P] Setup static files serving (CSS, JavaScript) in FastAPI app configuration

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that ALL user stories depend on

**⚠️ CRITICAL**: No user story work begins until this phase completes

- [X] T010 Create authentication context module in `src/auth.py` to receive authenticated user (assumes external auth system)
- [X] T011 Create database schema migration system in `src/migrations/` (Alembic or manual)
- [X] T012 [P] Implement User model in `src/models/user.py` with fields: id, email, name, role (patient/staff), created_at
- [X] T013 [P] Implement Appointment model in `src/models/appointment.py` with fields: id, patient_id, provider_id, time, service_type, status, created_at, updated_at
- [X] T014 Implement ChatConversation model in `src/models/conversation.py` with fields: id, appointment_id, created_at, participant_ids
- [X] T015 [P] Setup WebSocket connection manager in `src/websocket/manager.py` for handling real-time connections (connection pool, broadcast)
- [X] T016 [P] Create base repository pattern in `src/repositories/base.py` for database operations (CRUD operations)
- [X] T017 Create notification service interface in `src/services/notifications.py` (stub for external notification system)
- [X] T018 Implement middleware for authentication in `src/middleware/auth.py` (validate token, attach user context)
- [X] T019 Create error handling module in `src/errors.py` with custom exception classes
- [X] T020 [P] Create base HTML template in `templates/base.html` with header, navigation, styles
- [X] T021 [P] Create CSS framework in `static/styles/main.css` (grid system, colors, typography)
- [X] T022 [P] Create base JavaScript utilities in `static/js/utils.js` (API calls, DOM utilities)
- [X] T023 Setup database schema for all foundational models (run migrations)

**Checkpoint**: Foundation complete - user story implementation can begin in parallel

---

## Phase 3: User Story 1 - Real-Time Messaging (Priority: P1) 🎯 MVP

**Goal**: Enable real-time message exchange between patient and staff for an appointment

**Independent Test**: Two users can send messages and see instant delivery with <1 second latency

**Key Requirements**: FR-001, FR-003, FR-004, FR-007, FR-020

### 3A: Database & Models

- [X] T024 [P] [US1] Implement ChatMessage model in `src/models/message.py` with fields: id, conversation_id, sender_id, content, timestamp, read_status, reactions, metadata
- [X] T025 [US1] Create message repository in `src/repositories/message_repository.py` with methods: create_message(), get_messages_for_conversation(), mark_as_read()

### 3B: Backend API - WebSocket

- [X] T026 [P] [US1] Implement WebSocket endpoint in `src/routes/websocket.py` for appointment chat connections
- [X] T027 [US1] Implement message broadcast logic in `src/websocket/manager.py` to send to all appointment participants
- [X] T028 [US1] Implement message persistence in WebSocket handler: save to database before broadcasting
- [X] T029 [US1] Create message validation in `src/models/schemas.py` - max length 5000 chars, required fields
- [X] T030 [P] [US1] Implement timestamp conversion in `src/utils/datetime.py` to handle user timezone display
- [X] T031 [US1] Implement sender identification system - attach user name/role to message metadata
- [X] T032 [US1] Create error handling for WebSocket disconnections with message queueing/retry logic

### 3C: Backend API - REST Endpoints

- [X] T033 [US1] Create POST `/api/conversations/{conversation_id}/messages` endpoint to create messages
- [X] T034 [P] [US1] Create GET `/api/conversations/{conversation_id}/messages` endpoint to retrieve messages with pagination
- [X] T035 [US1] Implement authorization check in endpoints - verify user is appointment participant

### 3D: Frontend - Chat Interface

- [X] T036 [P] [US1] Create chat page template in `templates/chat.html` with message list, input field, send button
- [X] T037 [P] [US1] Create chat styles in `static/styles/chat.css` (message bubbles, input styling, responsive layout)
- [X] T038 [US1] Create WebSocket client in `static/js/websocket.js` - connect to `/ws/conversations/{id}`, send/receive messages
- [X] T039 [US1] Create message display module in `static/js/messages.js` - render messages, handle timestamps, scroll to new messages
- [X] T040 [US1] Implement message input validation in `static/js/messages.js` - check length, prevent empty messages
- [X] T041 [P] [US1] Create notification system in `static/js/notifications.js` - flash toast notifications for errors
- [X] T042 [US1] Implement local message queueing in `static/js/websocket.js` for offline resilience

### 3E: Integration & Testing

- [X] T043 [US1] Create integration test for message creation endpoint `tests/integration/test_messages.py`
- [X] T044 [P] [US1] Create WebSocket integration test in `tests/integration/test_websocket.py` for message broadcast
- [X] T045 [US1] Create end-to-end test script `tests/e2e/test_messaging_e2e.py` - two users send messages, verify delivery

**Acceptance**: User Story 1 complete when all tasks pass and SC-001, SC-004, SC-008 targets are met

---

## Phase 4: User Story 2 - View Persistent Message History (Priority: P1)

**Goal**: Allow users to see all past messages for an appointment in chronological order

**Independent Test**: Load conversation with 50+ messages, verify all display correctly with proper timestamps within 2 seconds

**Key Requirements**: FR-002, FR-003, FR-018

### 4A: Backend - History API

- [ ] T046 [P] [US2] Create GET `/api/conversations/{conversation_id}/history` endpoint with pagination (limit, offset)
- [ ] T047 [US2] Implement message ordering (reverse chronological - newest first) in repository
- [ ] T048 [US2] Implement lazy loading in `src/repositories/message_repository.py` for large histories
- [ ] T049 [P] [US2] Add database indexing for message lookups: `conversation_id, created_at` composite index
- [ ] T050 [US2] Create message search functionality in repository `search_messages()` method

### 4B: Frontend - History Display

- [ ] T051 [P] [US2] Create message history UI in `static/js/history.js` - load and display messages, pagination controls
- [ ] T052 [US2] Implement infinite scroll behavior in `static/js/history.js` - load older messages as user scrolls up
- [ ] T053 [US2] Create message formatting module in `static/js/message-formatter.js` - render sender info, timestamp, content
- [ ] T054 [US2] Implement timezone-aware timestamp display in `static/js/timestamp.js` (relative time: "2min ago", "Yesterday")
- [ ] T055 [P] [US2] Create history styles in `static/styles/history.css` (message containers, pagination indicators)
- [ ] T056 [US2] Implement read status tracking in `static/js/messages.js` - mark messages as read when displayed

### 4C: Achievement - Message Persistence

- [ ] T057 [US2] Verify message persistence: messages survive server restart and browser refresh
- [ ] T058 [US2] Implement message search in frontend `static/js/search.js` - search by sender, content, date range

### 4D: Testing

- [ ] T059 [US2] Create history retrieval test `tests/test_history.py`
- [ ] T060 [P] [US2] Create pagination test in `tests/test_pagination.py`
- [ ] T061 [US2] Create end-to-end test for history display `tests/e2e_history.py`

**Acceptance**: User Story 2 complete when all tasks pass and SC-003, SC-004 targets are met

---

## Phase 5: User Story 3 - User Presence Indicators (Priority: P2)

**Goal**: Show whether staff members are currently online/available with status indicators

**Independent Test**: Staff member goes online/offline, presence indicator updates on patient's screen within 10 seconds

**Key Requirements**: FR-005, FR-006

### 5A: Database & Models

- [ ] T062 [P] [US3] Implement UserPresence model in `src/models/presence.py` with fields: user_id, status (online/away/offline), last_activity, device_info
- [ ] T063 [US3] Create presence repository in `src/repositories/presence_repository.py` with methods: update_presence(), get_user_status()

### 5B: Backend - Presence Tracking

- [ ] T064 [US3] Implement presence update logic in WebSocket manager in `src/websocket/manager.py` - track connection/disconnection
- [ ] T065 [US3] Create idle detection in `src/services/presence.py` - mark as "Away" after 5 minutes of inactivity
- [ ] T066 [P] [US3] Create GET `/api/presence/status` endpoint to retrieve current presence for appointment participants
- [ ] T067 [US3] Implement presence broadcast in WebSocket `src/websocket/manager.py` - notify all participants of status changes
- [ ] T068 [P] [US3] Create automatic presence cleanup (background task) - clear stale sessions after 30 minutes

### 5C: Frontend - Presence Display

- [ ] T069 [P] [US3] Create presence indicator component in `static/js/presence.js` - render status badges (green/yellow/gray)
- [ ] T070 [US3] Implement presence subscription in WebSocket client `static/js/websocket.js`
- [ ] T071 [US3] Create styles for presence indicators in `static/styles/presence.css` (color coding, animation)
- [ ] T072 [US3] Implement presence list in `static/js/chat.js` - show all appointment participants with status

### 5D: Testing

- [ ] T073 [US3] Create presence update test `tests/test_presence.py`
- [ ] T074 [P] [US3] Create idle detection test in `tests/test_idle_detection.py`
- [ ] T075 [US3] Create end-to-end presence test `tests/e2e_presence.py`

**Acceptance**: User Story 3 complete when all tasks pass and SC-005 target is met

---

## Phase 6: User Story 4 - Reschedule Appointment Through Chat (Priority: P2)

**Goal**: Enable appointment rescheduling directly from chat with 24-hour advance notice validation

**Independent Test**: Reschedule appointment 25+ hours in advance from chat, verify appointment updated in system

**Key Requirements**: FR-008, FR-009, FR-010, FR-011, FR-012, FR-016

### 6A: Backend - Scheduling Integration

- [ ] T076 [P] [US4] Create scheduling service in `src/services/scheduling.py` - interface to external appointment system (assume REST API)
- [ ] T077 [US4] Implement availability checking in `src/services/scheduling.py` - get available slots for provider/service
- [ ] T078 [US4] Implement 24-hour validation in `src/services/scheduling.py` - check appointment time vs current time
- [ ] T079 [P] [US4] Create appointment update method in scheduling service - reschedule in master system

### 6B: Backend - Chat Rescheduling Flow

- [ ] T080 [US4] Create POST `/api/conversations/{conversation_id}/reschedule` endpoint to initiate reschedule
- [ ] T081 [US4] Implement reschedule request creation in `src/repositories/reschedule_repository.py`
- [ ] T082 [P] [US4] Create GET `/api/appointments/{id}/available-slots` endpoint to fetch available times (from scheduling service)
- [ ] T083 [US4] Create PUT `/api/conversations/{conversation_id}/reschedule/confirm` endpoint to finalize reschedule
- [ ] T084 [US4] Implement confirmation notification in endpoint - trigger notification to all parties

### 6C: Frontend - Reschedule UI

- [ ] T085 [P] [US4] Create reschedule modal component in `templates/reschedule-modal.html`
- [ ] T086 [US4] Create reschedule styles in `static/styles/reschedule.css` (modal, calendar/time picker, form)
- [ ] T087 [US4] Create reschedule handler in `static/js/reschedule.js` - fetch availability, display slots
- [ ] T088 [US4] Implement 24-hour check in frontend `static/js/reschedule.js` - disable reschedule button if within 24 hours
- [ ] T089 [P] [US4] Create time slot display in `static/js/calendar-slots.js` - show available times in user's timezone
- [ ] T090 [US4] Implement confirmation dialog in `static/js/reschedule.js` - require explicit confirmation before reschedule

### 6D: Integration

- [ ] T091 [US4] Create integration test for reschedule endpoint `tests/test_reschedule.py`
- [ ] T092 [P] [US4] Create 24-hour validation test in `tests/test_reschedule_validation.py`
- [ ] T093 [US4] Create end-to-end test `tests/e2e_reschedule.py` - reschedule appointment from chat, verify system update

**Acceptance**: User Story 4 complete when all tasks pass and SC-006 target is met

---

## Phase 7: User Story 5 - Cancel Appointment Through Chat (Priority: P3)

**Goal**: Enable appointment cancellation directly from chat with 24-hour advance notice validation

**Independent Test**: Cancel appointment 25+ hours in advance from chat, verify appointment removed from system

**Key Requirements**: FR-013, FR-014, FR-015, FR-016

### 7A: Backend - Cancellation Flow

- [ ] T094 [P] [US5] Create cancellation method in scheduling service `src/services/scheduling.py` - interface to external system
- [ ] T095 [US5] Implement 24-hour validation for cancellation (similar to reschedule)
- [ ] T096 [US5] Create POST `/api/conversations/{conversation_id}/cancel` endpoint to request cancellation
- [ ] T097 [P] [US5] Create PUT `/api/conversations/{conversation_id}/cancel/confirm` endpoint to confirm cancellation
- [ ] T098 [US5] Implement cancellation notification in endpoint - notify all parties via notification service

### 7B: Frontend - Cancellation UI

- [ ] T099 [P] [US5] Create cancel button/menu in chat interface `templates/chat.html`
- [ ] T100 [US5] Create cancellation confirmation modal in `templates/cancel-modal.html`
- [ ] T101 [US5] Create cancellation handler in `static/js/cancellation.js` - confirm action, trigger API
- [ ] T102 [US5] Implement 24-hour check for cancellation in `static/js/cancellation.js` - disable if within 24 hours
- [ ] T103 [P] [US5] Create cancellation confirmation message in chat `static/js/messages.js` - display result to user

### 7C: Testing

- [ ] T104 [US5] Create cancellation endpoint test `tests/test_cancellation.py`
- [ ] T105 [P] [US5] Create 24-hour cancellation validation test `tests/test_cancel_validation.py`
- [ ] T106 [US5] Create end-to-end test `tests/e2e_cancellation.py` - cancel appointment from chat

**Acceptance**: User Story 5 complete when all tasks pass and SC-007 target is met

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Quality, performance, and production readiness

### 8A: Error Handling & Validation

- [ ] T107 [P] Create global error handler in `src/middleware/error_handler.py` - format all error responses consistently
- [ ] T108 [P] Create input validation schemas in `src/models/schemas.py` for all API endpoints
- [ ] T109 Create comprehensive error messages in chat frontend `static/js/error-handler.js`
- [ ] T110 [P] Create timeout handling for all API calls in `static/js/utils.js`

### 8B: Performance Optimization

- [ ] T111 Implement caching for conversation history in `src/cache/` (in-memory for development)
- [ ] T112 [P] Optimize database queries with eager loading in repositories
- [ ] T113 Add database indexing for all frequently queried fields (conversation_id, user_id, created_at)
- [ ] T114 [P] Minify and bundle JavaScript files in `static/js/` if using build process, or verify vanilla delivery
- [ ] T115 Implement CSS minification for production `static/styles/`
- [ ] T116 [P] Add response compression middleware in FastAPI app

### 8C: Security

- [ ] T117 Implement authorization checks on all endpoints - verify user is appointment participant
- [ ] T118 [P] Create input sanitization in `src/utils/sanitize.py` - prevent XSS in messages
- [ ] T119 Implement rate limiting in `src/middleware/rate_limit.py` - prevent spam/abuse
- [ ] T120 [P] Setup CSRF protection in forms `static/js/utils.js`
- [ ] T121 Verify authentication context is properly validated in all endpoints

### 8D: Testing & Quality

- [ ] T122 Create test coverage report and ensure >80% coverage for critical paths
- [ ] T123 [P] Create performance test suite `tests/test_performance.py` for latency/throughput
- [ ] T124 Create load test `tests/test_load.py` - verify 100+ concurrent users handle
- [ ] T125 [P] Run linting and format checks on all code

### 8E: Documentation

- [ ] T126 Create API documentation in `docs/API.md` - endpoint list, request/response examples
- [ ] T127 [P] Create deployment guide in `docs/DEPLOYMENT.md`
- [ ] T128 Create architecture documentation in `docs/ARCHITECTURE.md` - system design, WebSocket flow
- [ ] T129 [P] Create user guide in `docs/USER_GUIDE.md` - how to use chat, reschedule, cancel

### 8F: Accessibility & UX Polish

- [ ] T130 Verify WCAG 2.1 AA compliance for all UI components
- [ ] T131 [P] Add ARIA labels to all interactive elements
- [ ] T132 Implement keyboard navigation for chat interface
- [ ] T133 [P] Add screen reader testing to test suite

### 8G: Monitoring & Logs

- [ ] T134 Create structured logging in `src/logging/` - log all message operations, errors, performance
- [ ] T135 [P] Create health check endpoint `/api/health` for monitoring system status
- [ ] T136 Implement error tracking/alerting system integration (optional: Sentry)
- [ ] T137 [P] Create performance metrics collection for critical paths

---

## Phase 9: Deployment & Handoff

- [ ] T138 Create production deployment configuration (Gunicorn/Uvicorn, environment setup)
- [ ] T139 [P] Create database migration strategy for production
- [ ] T140 Create monitoring dashboard setup documentation
- [ ] T141 [P] Verify all success criteria (SC-001 through SC-010) are met
- [ ] T142 Create runbook for operational support

---

## Dependencies & Execution Order

### Critical Path (Must Complete in Order)
1. **Phase 1**: Setup (T001-T009)
2. **Phase 2**: Foundational (T010-T023) - BLOCKS all user stories
3. **Phase 3**: US1 Real-Time Messaging (T024-T045) - P1, required for other messaging features
4. **Phase 4**: US2 Message History (T046-T061) - P1, depends on US1
5. **Phase 5-7**: US3, US4, US5 (can run in parallel after Phase 2)
6. **Phase 8**: Polish & Cross-Cutting

### Parallel Opportunities
- Tasks marked [P] can execute in parallel within their phase
- Phase 3B, 3C, 3D subtasks can be distributed across team members
- Phase 5, 6, 7 can execute in parallel (independent story implementations)

### Recommended MVP Scope
**Minimum Viable Product**: Phase 1 + Phase 2 + Phase 3 (US1 Real-Time Messaging)
- Delivers core value: patients and staff can message each other in real-time
- Meets Core Principle from Constitution: real-time delivery <1s, 100+ concurrent users
- Can be deployed and demonstrated independently
- Remaining stories (history, presence, reschedule, cancel) enhance in subsequent increments

**Incremental Delivery**:
- **Increment 1 (MVP)**: Phase 1-3 = Real-time messaging
- **Increment 2**: Phase 4 = Message history
- **Increment 3**: Phases 5, 6, 7 = Presence + appointment management
- **Increment 4**: Phase 8 = Polish & production readiness

---

**Total Task Count**: 142 tasks
- Phase 1 (Setup): 9 tasks
- Phase 2 (Foundational): 14 tasks  
- Phase 3 (US1): 22 tasks
- Phase 4 (US2): 16 tasks
- Phase 5 (US3): 14 tasks
- Phase 6 (US4): 18 tasks
- Phase 7 (US5): 13 tasks
- Phase 8 (Polish): 21 tasks
- Phase 9 (Deployment): 5 tasks

**Parallelizable Tasks**: 54 tasks marked [P]