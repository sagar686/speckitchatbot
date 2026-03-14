/**
 * Message display module for rendering chat messages
 */

class MessageDisplay {
  constructor() {
    this.container = document.getElementById('messages-container');
    this.messageTemplate = this.createMessageTemplate();
  }

  /**
   * Create reusable message template
   */
  createMessageTemplate() {
    const div = document.createElement('div');
    div.innerHTML = `
      <div class="message {direction}">
        <div class="message-header">
          <span class="sender-name"></span>
          <span class="sender-role"></span>
          <span class="message-timestamp"></span>
        </div>
        <div class="message-bubble">
          <p class="message-content"></p>
        </div>
        <div class="message-reactions"></div>
        <div class="message-status"></div>
      </div>
    `;
    return div;
  }

  /**
   * Render a message in the chat container
   */
  render(messageData) {
    if (!this.container) {
      console.error('Messages container not found');
      return;
    }

    // Remove empty state message if present
    const emptyState = this.container.querySelector('.empty-state');
    if (emptyState) {
      emptyState.remove();
    }

    const messageEl = this.createMessageElement(messageData);
    this.container.appendChild(messageEl);

    // Auto-scroll to new message
    this.scrollToMessage(messageEl);

    // Add animation
    this.animateMessage(messageEl);

    return messageEl;
  }

  /**
   * Render a local (optimistic) message before server confirmation
   */
  renderLocal(messageData) {
    const messageEl = this.render(messageData);
    messageEl.classList.add('local');
    messageEl.querySelector('.message-status').textContent = 'Sending...';
    return messageEl;
  }

  /**
   * Create a message element from data
   */
  createMessageElement(messageData) {
    const template = this.messageTemplate.cloneNode(true);
    const messageEl = template.querySelector('.message');

    // Set attributes for tracking
    messageEl.dataset.messageId = messageData.id;
    messageEl.dataset.senderId = messageData.sender_id || '';

    // Determine if this is a sent or received message
    const isCurrentUser = messageData.sender_id === this.getCurrentUserId();
    const direction = isCurrentUser ? 'sent' : 'received';
    messageEl.classList.add(direction);

    // Set sender information
    const senderNameEl = messageEl.querySelector('.sender-name');
    senderNameEl.textContent = messageData.sender_name || 'Unknown';

    const senderRoleEl = messageEl.querySelector('.sender-role');
    if (messageData.sender_role) {
      senderRoleEl.textContent = messageData.sender_role;
      senderRoleEl.className = `sender-role role-${messageData.sender_role.toLowerCase()}`;
    } else {
      senderRoleEl.style.display = 'none';
    }

    // Set message content
    const contentEl = messageEl.querySelector('.message-content');
    contentEl.innerHTML = this.escapeHtml(messageData.content);

    // Set timestamp
    const timestampEl = messageEl.querySelector('.message-timestamp');
    const timestamp = this.formatTimestamp(new Date(messageData.timestamp));
    timestampEl.textContent = timestamp;
    timestampEl.title = new Date(messageData.timestamp).toLocaleString();

    // Set read status (only for received messages)
    if (!isCurrentUser && messageData.is_read) {
      const statusEl = messageEl.querySelector('.message-status');
      statusEl.classList.add('read');
      statusEl.innerHTML = '✓ Read';
    }

    // Handle reactions if present
    if (messageData.reactions && Object.keys(messageData.reactions).length > 0) {
      const reactionsEl = messageEl.querySelector('.message-reactions');
      this.renderReactions(reactionsEl, messageData.reactions);
    }

    // Add action buttons for own messages
    if (isCurrentUser) {
      this.addMessageActions(messageEl, messageData.id);
    }

    return template;
  }

  /**
   * Format timestamp in human-readable format
   */
  formatTimestamp(date) {
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    // Less than 1 minute
    if (diffMins < 1) {
      return 'just now';
    }

    // Less than 1 hour
    if (diffMins < 60) {
      return `${diffMins}m ago`;
    }

    // Less than 24 hours
    if (diffHours < 24) {
      return `${diffHours}h ago`;
    }

    // Less than 7 days
    if (diffDays < 7) {
      return `${diffDays}d ago`;
    }

    // Longer ago - use date format
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: date.getFullYear() !== now.getFullYear() ? 'numeric' : undefined,
    });
  }

  /**
   * Render reactions for a message
   */
  renderReactions(container, reactions) {
    container.innerHTML = '';
    Object.entries(reactions).forEach(([reaction, users]) => {
      const button = document.createElement('button');
      button.className = 'reaction-button';
      button.innerHTML = `<span class="reaction-emoji">${reaction}</span> <span class="reaction-count">${users.length}</span>`;
      button.title = users.join(', ');
      button.addEventListener('click', (e) => {
        e.stopPropagation();
        // Send reaction to server via WebSocket
        const chatClient = window.chatClientInstance;
        if (chatClient) {
          chatClient.sendReaction(
            container.parentElement.dataset.messageId,
            reaction
          );
        }
      });
      container.appendChild(button);
    });
  }

  /**
   * Add action buttons to own messages
   */
  addMessageActions(messageEl, messageId) {
    const actionsDiv = document.createElement('div');
    actionsDiv.className = 'message-actions';

    // Add reaction button
    const reactionBtn = document.createElement('button');
    reactionBtn.className = 'btn-reaction';
    reactionBtn.textContent = '😊';
    reactionBtn.title = 'Add reaction';
    reactionBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      this.showReactionPicker(messageEl, messageId);
    });

    // Add edit button (placeholder for future)
    const editBtn = document.createElement('button');
    editBtn.className = 'btn-edit';
    editBtn.textContent = '✏️';
    editBtn.title = 'Edit message';
    editBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      this.editMessage(messageEl, messageId);
    });

    // Add delete button (placeholder for future)
    const deleteBtn = document.createElement('button');
    deleteBtn.className = 'btn-delete';
    deleteBtn.textContent = '🗑️';
    deleteBtn.title = 'Delete message';
    deleteBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      this.deleteMessage(messageEl, messageId);
    });

    actionsDiv.appendChild(reactionBtn);
    // actionsDiv.appendChild(editBtn); // Disabled for MVP
    // actionsDiv.appendChild(deleteBtn); // Disabled for MVP

    messageEl.appendChild(actionsDiv);
  }

  /**
   * Show emoji reaction picker
   */
  showReactionPicker(messageEl, messageId) {
    const reactions = ['👍', '❤️', '😂', '😮', '😢', '🔥'];

    // Simple inline picker (can be replaced with better UI)
    const existingPicker = messageEl.querySelector('.reaction-picker');
    if (existingPicker) {
      existingPicker.remove();
      return;
    }

    const picker = document.createElement('div');
    picker.className = 'reaction-picker';

    reactions.forEach((emoji) => {
      const btn = document.createElement('button');
      btn.className = 'reaction-picker-btn';
      btn.textContent = emoji;
      btn.addEventListener('click', () => {
        const chatClient = window.chatClientInstance;
        if (chatClient) {
          chatClient.sendReaction(messageId, emoji);
        }
        picker.remove();
      });
      picker.appendChild(btn);
    });

    messageEl.appendChild(picker);
  }

  /**
   * Edit message (placeholder)
   */
  editMessage(messageEl, messageId) {
    console.log('Edit message:', messageId);
    showInfo('Message editing coming soon');
  }

  /**
   * Delete message (placeholder)
   */
  deleteMessage(messageEl, messageId) {
    console.log('Delete message:', messageId);
    showInfo('Message deletion coming soon');
  }

  /**
   * Animate message on entry
   */
  animateMessage(messageEl) {
    messageEl.classList.add('animate-in');

    // Remove animation class after animation completes
    setTimeout(() => {
      messageEl.classList.remove('animate-in');
    }, 300);
  }

  /**
   * Scroll to specific message
   */
  scrollToMessage(messageEl) {
    if (!this.container) return;

    // Use requestAnimationFrame for smooth scrolling
    requestAnimationFrame(() => {
      messageEl.scrollIntoView({
        behavior: 'smooth',
        block: 'end',
      });
    });
  }

  /**
   * Escape HTML to prevent XSS
   */
  escapeHtml(text) {
    const map = {
      '&': '&amp;',
      '<': '&lt;',
      '>': '&gt;',
      '"': '&quot;',
      "'": '&#039;',
    };
    return text.replace(/[&<>"']/g, (m) => map[m]);
  }

  /**
   * Get current user ID from page context
   */
  getCurrentUserId() {
    // Try to get from data attribute
    const container = document.getElementById('chat-container');
    if (container && container.dataset.userId) {
      return container.dataset.userId;
    }

    // Try to get from global variable if not found
    return window.currentUserId || null;
  }

  /**
   * Update message status after server confirmation
   */
  updateMessageStatus(tempId, permanentId, status) {
    const messageEl = document.querySelector(`[data-message-id="${tempId}"]`);
    if (messageEl) {
      messageEl.dataset.messageId = permanentId;
      const statusEl = messageEl.querySelector('.message-status');
      if (statusEl) {
        statusEl.textContent = status;
        statusEl.classList.add('sent-confirmed');
      }
    }
  }

  /**
   * Clear all messages
   */
  clearMessages() {
    if (this.container) {
      this.container.innerHTML = '';
    }
  }

  /**
   * Search and highlight messages
   */
  searchMessages(query) {
    if (!query || query.trim() === '') {
      // Clear highlights
      this.container.querySelectorAll('.message').forEach((msg) => {
        msg.classList.remove('highlighted');
      });
      return;
    }

    const lowerQuery = query.toLowerCase();
    this.container.querySelectorAll('.message').forEach((msg) => {
      const content = msg.querySelector('.message-content');
      if (content && content.textContent.toLowerCase().includes(lowerQuery)) {
        msg.classList.add('highlighted');
      } else {
        msg.classList.remove('highlighted');
      }
    });
  }
}

// Export for use in HTML
window.MessageDisplay = MessageDisplay;
