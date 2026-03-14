/**
 * Frontend utility functions for the appointment chat system
 */

// ============================================================================
// API UTILITIES
// ============================================================================

/**
 * Make an API request with proper error handling
 * @param {string} url - API endpoint URL
 * @param {object} options - Fetch options (method, body, headers, etc)
 * @returns {Promise<object>} - Response data
 */
async function apiRequest(url, options = {}) {
    const defaultOptions = {
        method: 'GET',
        headers: {
            'Content-Type': 'application/json',
            ...getAuthHeaders(),
        },
    };

    const finalOptions = { ...defaultOptions, ...options };

    try {
        const response = await fetch(url, finalOptions);

        if (!response.ok) {
            const error = await response.json().catch(() => ({
                detail: `HTTP ${response.status}`,
            }));
            throw new Error(error.detail || 'API request failed');
        }

        const data = await response.json().catch(() => ({}));
        return data;
    } catch (error) {
        console.error('API request error:', error);
        throw error;
    }
}

/**
 * Get authentication headers for API requests
 * @returns {object} - Headers object
 */
function getAuthHeaders() {
    const headers = {};

    // Check for user context in localStorage or session
    const userId = localStorage.getItem('user_id') || sessionStorage.getItem('user_id');
    const userEmail = localStorage.getItem('user_email') || sessionStorage.getItem('user_email');
    const userRole = localStorage.getItem('user_role') || sessionStorage.getItem('user_role') || 'patient';

    if (userId && userEmail) {
        headers['X-User-ID'] = userId;
        headers['X-User-Email'] = userEmail;
        headers['X-User-Role'] = userRole;
    }

    return headers;
}

/**
 * Set user context in storage
 * @param {string} userId - User ID
 * @param {string} email - User email
 * @param {string} role - User role
 * @param {boolean} persist - Whether to persist across browser sessions
 */
function setAuthContext(userId, email, role = 'patient', persist = false) {
    const storage = persist ? localStorage : sessionStorage;
    storage.setItem('user_id', userId);
    storage.setItem('user_email', email);
    storage.setItem('user_role', role);
}

/**
 * Clear user context from storage
 */
function clearAuthContext() {
    localStorage.removeItem('user_id');
    localStorage.removeItem('user_email');
    localStorage.removeItem('user_role');
    sessionStorage.removeItem('user_id');
    sessionStorage.removeItem('user_email');
    sessionStorage.removeItem('user_role');
}

// ============================================================================
// DOM UTILITIES
// ============================================================================

/**
 * Get element by ID
 * @param {string} id - Element ID
 * @returns {Element|null} - Element or null
 */
function getById(id) {
    return document.getElementById(id);
}

/**
 * Get elements by class name
 * @param {string} className - Class name
 * @returns {HTMLCollection} - Collection of elements
 */
function getByClass(className) {
    return document.getElementsByClassName(className);
}

/**
 * Query selector
 * @param {string} selector - CSS selector
 * @returns {Element|null} - Element or null
 */
function query(selector) {
    return document.querySelector(selector);
}

/**
 * Query selector all
 * @param {string} selector - CSS selector
 * @returns {NodeList} - List of elements
 */
function queryAll(selector) {
    return document.querySelectorAll(selector);
}

/**
 * Create element with optional attributes
 * @param {string} tag - HTML tag name
 * @param {object} attrs - Element attributes
 * @param {string} content - Element content
 * @returns {Element} - Created element
 */
function createElement(tag, attrs = {}, content = '') {
    const element = document.createElement(tag);

    Object.entries(attrs).forEach(([key, value]) => {
        if (key === 'class') {
            element.className = value;
        } else if (key === 'data') {
            Object.entries(value).forEach(([dataKey, dataValue]) => {
                element.dataset[dataKey] = dataValue;
            });
        } else {
            element.setAttribute(key, value);
        }
    });

    if (content) {
        element.textContent = content;
    }

    return element;
}

/**
 * Add event listener (with delegation support)
 * @param {Element|string} target - Target element or selector
 * @param {string} event - Event type
 * @param {function} handler - Event handler
 * @param {string} selector - Optional: selector for event delegation
 */
function on(target, event, handler, selector = null) {
    const element = typeof target === 'string' ? query(target) : target;

    if (!element) return;

    if (selector) {
        element.addEventListener(event, (e) => {
            if (e.target.closest(selector)) {
                handler.call(e.target, e);
            }
        });
    } else {
        element.addEventListener(event, handler);
    }
}

/**
 * Remove element from DOM
 * @param {Element|string} target - Element or selector
 */
function remove(target) {
    const element = typeof target === 'string' ? query(target) : target;
    if (element) {
        element.remove();
    }
}

/**
 * Add class to element
 * @param {Element|string} target - Element or selector
 * @param {string} className - Class name
 */
function addClass(target, className) {
    const element = typeof target === 'string' ? query(target) : target;
    if (element) {
        element.classList.add(className);
    }
}

/**
 * Remove class from element
 * @param {Element|string} target - Element or selector
 * @param {string} className - Class name
 */
function removeClass(target, className) {
    const element = typeof target === 'string' ? query(target) : target;
    if (element) {
        element.classList.remove(className);
    }
}

/**
 * Toggle class on element
 * @param {Element|string} target - Element or selector
 * @param {string} className - Class name
 */
function toggleClass(target, className) {
    const element = typeof target === 'string' ? query(target) : target;
    if (element) {
        element.classList.toggle(className);
    }
}

// ============================================================================
// NOTIFICATION UTILITIES
// ============================================================================

/**
 * Show notification message
 * @param {string} message - Message text
 * @param {string} type - Type (success, error, warning, info)
 * @param {number} duration - Duration in ms (0 = persistent)
 */
function showNotification(message, type = 'info', duration = 5000) {
    const container = getById('notifications');
    if (!container) return;

    const notification = createElement('div', {
        class: `notification notification-${type}`,
    });

    notification.textContent = message;
    container.appendChild(notification);

    if (duration > 0) {
        setTimeout(() => {
            notification.style.animation = 'slideOut 0.3s ease-in';
            setTimeout(() => notification.remove(), 300);
        }, duration);
    }
}

/**
 * Show success notification
 * @param {string} message - Message text
 * @param {number} duration - Duration in ms
 */
function showSuccess(message, duration = 5000) {
    showNotification(message, 'success', duration);
}

/**
 * Show error notification
 * @param {string} message - Message text
 * @param {number} duration - Duration in ms
 */
function showError(message, duration = 5000) {
    showNotification(message, 'error', duration);
}

/**
 * Show warning notification
 * @param {string} message - Message text
 * @param {number} duration - Duration in ms
 */
function showWarning(message, duration = 5000) {
    showNotification(message, 'warning', duration);
}

/**
 * Show info notification
 * @param {string} message - Message text
 * @param {number} duration - Duration in ms
 */
function showInfo(message, duration = 5000) {
    showNotification(message, 'info', duration);
}

// ============================================================================
// TIME & DATE UTILITIES
// ============================================================================

/**
 * Format date as relative time (e.g., "2 minutes ago")
 * @param {Date|string|number} date - Date to format
 * @returns {string} - Formatted relative time
 */
function formatRelativeTime(date) {
    const d = new Date(date);
    const now = new Date();
    const seconds = Math.floor((now - d) / 1000);

    if (seconds < 60) return 'just now';
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
    if (seconds < 604800) return `${Math.floor(seconds / 86400)}d ago`;

    return d.toLocaleDateString();
}

/**
 * Format date as ISO string
 * @param {Date|string|number} date - Date to format
 * @returns {string} - ISO formatted date
 */
function formatISO(date) {
    return new Date(date).toISOString();
}

/**
 * Format date as human-readable string
 * @param {Date|string|number} date - Date to format
 * @returns {string} - Human-readable date
 */
function formatDate(date) {
    return new Date(date).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
    });
}

// ============================================================================
// VALIDATION UTILITIES
// ============================================================================

/**
 * Validate email address
 * @param {string} email - Email to validate
 * @returns {boolean} - True if valid
 */
function isValidEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

/**
 * Validate required field
 * @param {string} value - Value to validate
 * @returns {boolean} - True if valid
 */
function isRequired(value) {
    return value !== null && value !== undefined && value.toString().trim() !== '';
}

/**
 * Validate message length
 * @param {string} message - Message text
 * @param {number} maxLength - Maximum length
 * @returns {boolean} - True if valid
 */
function isValidMessage(message, maxLength = 5000) {
    return isRequired(message) && message.length <= maxLength;
}

// ============================================================================
// STORAGE UTILITIES
// ============================================================================

/**
 * Get from localStorage
 * @param {string} key - Storage key
 * @param {any} defaultValue - Default value if not found
 * @returns {any} - Stored value or default
 */
function getStorage(key, defaultValue = null) {
    const value = localStorage.getItem(key);
    return value ? JSON.parse(value) : defaultValue;
}

/**
 * Set in localStorage
 * @param {string} key - Storage key
 * @param {any} value - Value to store
 */
function setStorage(key, value) {
    localStorage.setItem(key, JSON.stringify(value));
}

/**
 * Remove from localStorage
 * @param {string} key - Storage key
 */
function removeStorage(key) {
    localStorage.removeItem(key);
}

/**
 * Clear localStorage
 */
function clearStorage() {
    localStorage.clear();
}

console.log('Utils loaded');
