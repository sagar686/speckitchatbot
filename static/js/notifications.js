/**
 * Toast notification system for displaying messages to the user
 */

class NotificationManager {
  constructor() {
    this.container = this.createContainer();
    this.notifications = [];
    this.maxNotifications = 3;
    this.defaultDuration = 5000; // 5 seconds
  }

  /**
   * Create notification container in DOM
   */
  createContainer() {
    const existing = document.getElementById('notification-container');
    if (existing) {
      return existing;
    }

    const container = document.createElement('div');
    container.id = 'notification-container';
    container.className = 'notification-container';
    document.body.appendChild(container);
    return container;
  }

  /**
   * Show success notification
   */
  success(message, duration = this.defaultDuration) {
    return this.show(message, 'success', duration);
  }

  /**
   * Show error notification
   */
  error(message, duration = this.defaultDuration) {
    return this.show(message, 'error', duration);
  }

  /**
   * Show warning notification
   */
  warning(message, duration = this.defaultDuration) {
    return this.show(message, 'warning', duration);
  }

  /**
   * Show info notification
   */
  info(message, duration = this.defaultDuration) {
    return this.show(message, 'info', duration);
  }

  /**
   * Show generic notification
   */
  show(message, type = 'info', duration = this.defaultDuration) {
    // Remove oldest notification if max reached
    if (this.notifications.length >= this.maxNotifications) {
      const oldest = this.notifications.shift();
      oldest.element.remove();
    }

    // Create notification element
    const notification = this.createNotificationElement(message, type);
    const element = notification.element;

    // Add to container
    this.container.appendChild(element);
    this.notifications.push(notification);

    // Trigger animation
    requestAnimationFrame(() => {
      element.classList.add('show');
    });

    // Auto-dismiss
    if (duration > 0) {
      notification.timeout = setTimeout(() => {
        this.dismiss(notification);
      }, duration);
    }

    // Allow manual dismiss
    const closeBtn = element.querySelector('.notification-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        this.dismiss(notification);
      });
    }

    return notification;
  }

  /**
   * Create notification element
   */
  createNotificationElement(message, type) {
    const div = document.createElement('div');
    div.className = `notification notification-${type}`;

    const content = document.createElement('div');
    content.className = 'notification-content';

    const icon = this.getIconForType(type);
    const iconEl = document.createElement('span');
    iconEl.className = 'notification-icon';
    iconEl.innerHTML = icon;

    const textEl = document.createElement('span');
    textEl.className = 'notification-text';
    textEl.textContent = message;

    content.appendChild(iconEl);
    content.appendChild(textEl);

    const closeBtn = document.createElement('button');
    closeBtn.className = 'notification-close';
    closeBtn.innerHTML = '&times;';
    closeBtn.setAttribute('aria-label', 'Close notification');

    div.appendChild(content);
    div.appendChild(closeBtn);

    return {
      element: div,
      type: type,
      message: message,
      timeout: null,
    };
  }

  /**
   * Get icon for notification type
   */
  getIconForType(type) {
    const icons = {
      success: '✓',
      error: '✕',
      warning: '⚠',
      info: 'ℹ',
    };
    return icons[type] || icons.info;
  }

  /**
   * Dismiss a notification
   */
  dismiss(notification) {
    if (!notification) return;

    // Clear timeout if exists
    if (notification.timeout) {
      clearTimeout(notification.timeout);
    }

    // Trigger fade-out animation
    notification.element.classList.remove('show');

    // Remove from DOM after animation
    setTimeout(() => {
      if (notification.element.parentNode) {
        notification.element.remove();
      }

      // Remove from tracking array
      const index = this.notifications.indexOf(notification);
      if (index > -1) {
        this.notifications.splice(index, 1);
      }
    }, 300);
  }

  /**
   * Dismiss all notifications
   */
  dismissAll() {
    const notifications = [...this.notifications];
    notifications.forEach((notif) => {
      this.dismiss(notif);
    });
  }

  /**
   * Show loading notification that doesn't auto-dismiss
   */
  loading(message) {
    const notification = this.show(message, 'info', 0);
    notification.element.classList.add('loading');

    // Add spinner animation
    const spinner = document.createElement('div');
    spinner.className = 'spinner';
    const icon = notification.element.querySelector('.notification-icon');
    icon.innerHTML = '';
    icon.appendChild(spinner);

    return notification;
  }

  /**
   * Show confirmation dialog
   */
  confirm(message, onConfirm, onCancel) {
    const div = document.createElement('div');
    div.className = 'notification notification-confirm';

    const content = document.createElement('div');
    content.className = 'notification-content';
    content.textContent = message;

    const buttons = document.createElement('div');
    buttons.className = 'notification-buttons';

    const confirmBtn = document.createElement('button');
    confirmBtn.className = 'btn btn-primary btn-sm';
    confirmBtn.textContent = 'Confirm';
    confirmBtn.addEventListener('click', () => {
      div.remove();
      if (onConfirm) onConfirm();
    });

    const cancelBtn = document.createElement('button');
    cancelBtn.className = 'btn btn-secondary btn-sm';
    cancelBtn.textContent = 'Cancel';
    cancelBtn.addEventListener('click', () => {
      div.remove();
      if (onCancel) onCancel();
    });

    buttons.appendChild(confirmBtn);
    buttons.appendChild(cancelBtn);

    content.appendChild(buttons);
    div.appendChild(content);

    this.container.appendChild(div);
    div.classList.add('show');

    return div;
  }
}

// Global notification manager instance
const notificationManager = new NotificationManager();

// Global convenience functions
function showSuccess(message, duration) {
  return notificationManager.success(message, duration);
}

function showError(message, duration) {
  return notificationManager.error(message, duration);
}

function showWarning(message, duration) {
  return notificationManager.warning(message, duration);
}

function showInfo(message, duration) {
  return notificationManager.info(message, duration);
}

function showLoading(message) {
  return notificationManager.loading(message);
}

function dismissAllNotifications() {
  return notificationManager.dismissAll();
}

// Export for use
window.NotificationManager = NotificationManager;
window.notificationManager = notificationManager;
window.showSuccess = showSuccess;
window.showError = showError;
window.showWarning = showWarning;
window.showInfo = showInfo;
window.showLoading = showLoading;
window.dismissAllNotifications = dismissAllNotifications;
