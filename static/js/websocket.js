/**
 * WebSocket client for real-time chat messaging
 */

class ChatClient {
  constructor(conversationId, userId) {
    this.conversationId = conversationId;
    this.userId = userId;
    this.ws = null;
    this.isConnected = false;
    this.messageQueue = [];
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectDelay = 1000; // Start with 1 second
    this.maxReconnectDelay = 30000; // Max 30 seconds
  }

  /**
   * Initialize the chat client
   */
  async init() {
    console.log(`Initializing ChatClient for conversation: ${this.conversationId}`);
    
    // Load message history
    await this.loadMessageHistory();
    
    // Load queued messages from storage
    this.loadQueuedMessages();
    
    // Connect WebSocket
    this.connect();
    
    // Setup event listeners
    this.setupEventListeners();
  }

  /**
   * Connect to WebSocket server
   */
  connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/conversations/${this.conversationId}?user_id=${encodeURIComponent(this.userId)}`;

    console.log(`Connecting to WebSocket: ${wsUrl}`);

    this.ws = new WebSocket(wsUrl);

    this.ws.onopen = () => this.handleConnected();
    this.ws.onmessage = (event) => this.handleMessage(event);
    this.ws.onerror = (error) => this.handleError(error);
    this.ws.onclose = () => this.handleDisconnected();
  }

  /**
   * Handle WebSocket connection established
   */
  handleConnected() {
    console.log('WebSocket connected');
    this.isConnected = true;
    this.reconnectAttempts = 0;
    this.reconnectDelay = 1000;

    showSuccess('Connected to chat');

    // Process queued messages
    this.processMessageQueue();

    // Update UI
    document.querySelectorAll('[data-status="connection"]').forEach((el) => {
      el.textContent = 'Connected';
      el.classList.add('status-online');
      el.classList.remove('status-offline');
    });
  }

  /**
   * Handle incoming WebSocket message
   */
  handleMessage(event) {
    try {
      const data = JSON.parse(event.data);
      console.log('Received message:', data);

      switch (data.type) {
        case 'message':
          this.handleChatMessage(data.data);
          break;
        case 'message_ack':
          this.handleMessageAck(data.data);
          break;
        case 'typing':
          this.handleTypingIndicator(data.data);
          break;
        case 'reaction':
          this.handleReaction(data.data);
          break;
        case 'presence':
          this.handlePresenceUpdate(data.data);
          break;
        case 'error':
          showError(data.error || 'An error occurred');
          break;
        default:
          console.warn('Unknown message type:', data.type);
      }
    } catch (error) {
      console.error('Error parsing WebSocket message:', error);
    }
  }

  /**
   * Handle chat message received
   */
  handleChatMessage(messageData) {
    const messageDisplay = new MessageDisplay();
    messageDisplay.render(messageData);

    // Save timestamp for read tracking
    setTimeout(() => {
      this.markMessageAsRead(messageData.id);
    }, 1000);
  }

  /**
   * Handle message acknowledgment from server
   */
  handleMessageAck(ackData) {
    console.log('Message acknowledged:', ackData.message_id);
    
    // Update UI to show sent status
    const messageEl = document.querySelector(`[data-temp-id="${ackData.message_id}"]`);
    if (messageEl) {
      messageEl.dataset.messageId = ackData.message_id;
      messageEl.classList.add('sent-confirmed');
    }
  }

  /**
   * Handle typing indicator
   */
  handleTypingIndicator(data) {
    const indicator = document.getElementById('typing-indicator');
    if (indicator) {
      indicator.style.display = 'flex';
      clearTimeout(indicator.timeout);
      indicator.timeout = setTimeout(() => {
        indicator.style.display = 'none';
      }, 3000);
    }
  }

  /**
   * Handle message reaction
   */
  handleReaction(reactionData) {
    const messageEl = document.querySelector(`[data-message-id="${reactionData.message_id}"]`);
    if (messageEl) {
      const reactionsContainer = messageEl.querySelector('.message-reactions');
      if (reactionsContainer) {
        // Update reactions display
        this.updateReactionsDisplay(reactionsContainer, reactionData.reactions);
      }
    }
  }

  /**
   * Handle presence update
   */
  handlePresenceUpdate(presenceData) {
    console.log('Presence update:', presenceData);
    // Update participant status in sidebar
    const participantEl = document.querySelector(`[data-user-id="${presenceData.user_id}"]`);
    if (participantEl) {
      const statusEl = participantEl.querySelector('.participant-status');
      if (statusEl) {
        statusEl.classList.remove('online', 'away', 'offline');
        statusEl.classList.add(presenceData.status.toLowerCase());
      }
    }
  }

  /**
   * Handle WebSocket error
   */
  handleError(error) {
    console.error('WebSocket error:', error);
    showError('Connection error. Attempting to reconnect...');
  }

  /**
   * Handle WebSocket disconnection
   */
  handleDisconnected() {
    console.log('WebSocket disconnected');
    this.isConnected = false;

    // Update UI
    document.querySelectorAll('[data-status="connection"]').forEach((el) => {
      el.textContent = 'Disconnected';
      el.classList.remove('status-online');
      el.classList.add('status-offline');
    });

    // Attempt to reconnect
    this.attemptReconnect();
  }

  /**
   * Attempt to reconnect with exponential backoff
   */
  attemptReconnect() {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) {
      showError('Failed to reconnect after multiple attempts. Please refresh the page.');
      return;
    }

    this.reconnectAttempts++;
    const delay = Math.min(
      this.reconnectDelay * Math.pow(2, this.reconnectAttempts - 1),
      this.maxReconnectDelay
    );

    console.log(`Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts})`);
    showInfo(`Reconnecting... (Attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})`);

    setTimeout(() => {
      this.connect();
    }, delay);
  }

  /**
   * Send a message
   */
  sendMessage(content) {
    if (!content || !content.trim()) {
      showError('Message cannot be empty');
      return;
    }

    if (content.length > 5000) {
      showError('Message cannot exceed 5000 characters');
      return;
    }

    const messageData = {
      type: 'message',
      content: content.trim(),
      sender_id: this.userId,
      conversation_id: this.conversationId,
      metadata: {},
    };

    if (this.isConnected) {
      // Send immediately
      this.ws.send(JSON.stringify(messageData));

      // Optimistic UI update
      const tempId = `temp-${Date.now()}`;
      this.showLocalMessage(content, tempId);
    } else {
      // Queue for later
      this.messageQueue.push(messageData);
      this.saveQueuedMessages();
      this.showLocalMessage(content, `queued-${Date.now()}`);
      showWarning('Message queued - will send when connected');
      
      // Try to reconnect
      if (!this.reconnectTimeout) {
        this.attemptReconnect();
      }
    }
  }

  /**
   * Send typing indicator
   */
  sendTypingIndicator() {
    if (this.isConnected) {
      this.ws.send(JSON.stringify({
        type: 'typing',
        content: '',
        sender_id: this.userId,
        conversation_id: this.conversationId,
      }));
    }
  }

  /**
   * Send reaction to a message
   */
  sendReaction(messageId, reaction) {
    if (!this.isConnected) {
      showError('Not connected - cannot send reaction');
      return;
    }

    this.ws.send(JSON.stringify({
      type: 'reaction',
      content: '',
      sender_id: this.userId,
      conversation_id: this.conversationId,
      metadata: {
        message_id: messageId,
        reaction: reaction,
      },
    }));
  }

  /**
   * Mark message as read
   */
  async markMessageAsRead(messageId) {
    try {
      const response = await apiRequest(
        `/api/conversations/${this.conversationId}/messages/${messageId}/mark-read`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            ...getAuthHeaders(),
          },
        }
      );
      console.log('Message marked as read:', messageId);
    } catch (error) {
      console.warn('Failed to mark message as read:', error);
    }
  }

  /**
   * Show local message in UI before server confirmation
   */
  showLocalMessage(content, tempId) {
    const messageDisplay = new MessageDisplay();
    messageDisplay.renderLocal({
      id: tempId,
      content: content,
      sender_id: this.userId,
      timestamp: new Date().toISOString(),
      is_local: true,
    });
  }

  /**
   * Load message history from REST API
   */
  async loadMessageHistory(skip = 0, limit = 50) {
    try {
      const response = await apiRequest(
        `/api/conversations/${this.conversationId}/messages?skip=${skip}&limit=${limit}`,
        {
          method: 'GET',
          headers: getAuthHeaders(),
        }
      );

      const container = document.getElementById('messages-container');
      container.innerHTML = ''; // Clear loading state

      if (response.messages && response.messages.length > 0) {
        // Render messages in chronological order
        response.messages.reverse().forEach((msg) => {
          const messageDisplay = new MessageDisplay();
          messageDisplay.render(msg);
        });

        // Scroll to bottom
        this.scrollToBottom();
      } else {
        container.innerHTML = '<div class="empty-state"><p>No messages yet. Start a conversation!</p></div>';
      }

      return response;
    } catch (error) {
      console.error('Failed to load message history:', error);
      showError('Failed to load message history');
      document.getElementById('messages-container').innerHTML =
        '<div class="error-state"><p>Failed to load messages. Please refresh the page.</p></div>';
    }
  }

  /**
   * Process queued messages when connection is restored
   */
  processMessageQueue() {
    if (this.messageQueue.length === 0) return;

    console.log(`Processing ${this.messageQueue.length} queued messages`);
    const queue = [...this.messageQueue];
    this.messageQueue = [];

    queue.forEach((msg) => {
      if (this.isConnected) {
        this.ws.send(JSON.stringify(msg));
      } else {
        this.messageQueue.push(msg);
      }
    });

    // Save updated queue
    this.saveQueuedMessages();
  }

  /**
   * Setup UI event listeners
   */
  setupEventListeners() {
    const input = document.getElementById('message-input');
    const sendBtn = document.getElementById('btn-send');
    const charCount = document.getElementById('char-count');

    if (input) {
      input.addEventListener('input', (e) => {
        // Update character count
        const length = e.target.value.length;
        charCount.textContent = `${length} / 5000`;

        // Enable/disable send button
        sendBtn.disabled = !e.target.value.trim();

        // Send typing indicator
        if (length % 5 === 0) {
          this.sendTypingIndicator();
        }
      });

      input.addEventListener('keydown', (e) => {
        // Send on Ctrl+Enter or Cmd+Enter
        if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
          e.preventDefault();
          sendBtn.click();
        }
      });

      input.addEventListener('paste', (e) => {
        // Handle paste events
        const text = e.clipboardData.getData('text');
        if (text.length > 5000) {
          e.preventDefault();
          showError('Pasted content exceeds 5000 character limit');
        }
      });
    }

    if (sendBtn) {
      sendBtn.addEventListener('click', () => {
        const content = input.value;
        if (content.trim()) {
          this.sendMessage(content);
          input.value = '';
          input.focus();
          charCount.textContent = '0 / 5000';
          sendBtn.disabled = true;

          // Re-enable when user types again
          input.dispatchEvent(new Event('input'));
        }
      });
    }
  }

  /**
   * Scroll messages container to bottom
   */
  scrollToBottom() {
    const container = document.getElementById('messages-container');
    if (container) {
      setTimeout(() => {
        container.scrollTop = container.scrollHeight;
      }, 0);
    }
  }

  /**
   * Update reactions display for a message
   */
  updateReactionsDisplay(container, reactions) {
    container.innerHTML = '';
    Object.entries(reactions).forEach(([reaction, users]) => {
      const button = document.createElement('button');
      button.className = 'reaction-button';
      button.textContent = `${reaction} ${users.length}`;
      button.title = users.join(', ');
      container.appendChild(button);
    });
  }

  /**
   * Cleanup and disconnect
   */
  disconnect() {
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this.isConnected = false;
  }

  /**
   * Get storage key for queue
   */
  getQueueStorageKey() {
    return `chat_queue_${this.conversationId}`;
  }

  /**
   * Save queued messages to localStorage for offline persistence
   */
  saveQueuedMessages() {
    try {
      const key = this.getQueueStorageKey();
      localStorage.setItem(key, JSON.stringify(this.messageQueue));
      console.log(`Saved ${this.messageQueue.length} messages to queue storage`);
    } catch (error) {
      console.warn('Failed to save messages to queue storage:', error);
    }
  }

  /**
   * Load queued messages from localStorage
   */
  loadQueuedMessages() {
    try {
      const key = this.getQueueStorageKey();
      const saved = localStorage.getItem(key);
      if (saved) {
        this.messageQueue = JSON.parse(saved);
        console.log(`Loaded ${this.messageQueue.length} messages from queue storage`);
      }
    } catch (error) {
      console.warn('Failed to load messages from queue storage:', error);
      this.messageQueue = [];
    }
  }

  /**
   * Clear queued messages from localStorage
   */
  clearQueuedMessages() {
    try {
      const key = this.getQueueStorageKey();
      localStorage.removeItem(key);
      this.messageQueue = [];
      console.log('Cleared message queue storage');
    } catch (error) {
      console.warn('Failed to clear message queue:', error);
    }
  }
}

// Export for use in HTML
window.ChatClient = ChatClient;
