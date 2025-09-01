/**
 * UI Controller class for Chuner-256
 * Handles UI updates and user interactions for video chat
 */
class UIController {
    constructor() {
        // Initialize elements cache
        this.elements = {};
        
        // Default configuration
        this.defaultConfig = {
            googleSearch: true,
            allowInterruptions: false
        };
        
        // Cache DOM elements when needed
        this.cacheElements();
    }
    
    /**
     * Cache DOM elements for better performance
     */
    cacheElements() {
        this.elements = {
            startCameraBtn: document.getElementById('startCameraBtn'),
            startScreenBtn: document.getElementById('startScreenBtn'),
            stopVideoBtn: document.getElementById('stopVideoBtn'),
            videoPreviewContainer: document.getElementById('videoPreviewContainer'),
            messages: document.getElementById('messages')
        };
        
        // Log element status for debugging
        console.log('UIController elements cached:', {
            startCameraBtn: !!this.elements.startCameraBtn,
            startScreenBtn: !!this.elements.startScreenBtn,
            stopVideoBtn: !!this.elements.stopVideoBtn,
            videoPreviewContainer: !!this.elements.videoPreviewContainer,
            messages: !!this.elements.messages
        });
    }
    
    /**
     * Get current configuration
     * @returns {Object} Configuration object
     */
    getConfig() {
        return { ...this.defaultConfig };
    }
    
    /**
     * Update UI elements based on video streaming state
     * @param {boolean} isStreaming - Whether video streaming is active
     */
    updateUIForStreaming(isStreaming) {
        if (this.elements.startCameraBtn) {
            this.elements.startCameraBtn.disabled = isStreaming;
            this.elements.startCameraBtn.style.display = isStreaming ? 'none' : 'inline-block';
        }
        if (this.elements.startScreenBtn) {
            this.elements.startScreenBtn.disabled = isStreaming;
            this.elements.startScreenBtn.style.display = isStreaming ? 'none' : 'inline-block';
        }
        if (this.elements.stopVideoBtn) {
            this.elements.stopVideoBtn.disabled = !isStreaming;
            this.elements.stopVideoBtn.style.display = isStreaming ? 'inline-block' : 'none';
        }
    }
    
    /**
     * Show video preview container
     */
    showVideoPreview() {
        if (this.elements.videoPreviewContainer) {
            this.elements.videoPreviewContainer.style.display = 'block';
            this.elements.videoPreviewContainer.classList.add('show');
        }
        if (this.elements.messages) {
            this.elements.messages.style.display = 'block';
            this.elements.messages.classList.add('show');
        }
    }
    
    /**
     * Hide video preview container
     */
    hideVideoPreview() {
        if (this.elements.videoPreviewContainer) {
            this.elements.videoPreviewContainer.style.display = 'none';
            this.elements.videoPreviewContainer.classList.remove('show');
        }
        if (this.elements.messages) {
            this.elements.messages.style.display = 'none';
            this.elements.messages.classList.remove('show');
        }
    }
    
    /**
     * Append a message to the conversation area
     * @param {string} message - Message text to display
     * @param {string} type - Message type ('user', 'assistant', 'error', 'status')
     */
    appendMessage(message, type = 'assistant') {
        if (!this.elements.messages) {
            console.warn('Messages container not found');
            return;
        }
        
        // Ensure messages container is visible
        this.elements.messages.style.display = 'block';
        this.elements.messages.classList.add('show');
        
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message';
        
        // Add type-specific styling
        if (type === 'error') {
            messageDiv.classList.add('error');
        } else if (type === 'user') {
            messageDiv.classList.add('user');
        } else if (type === 'status') {
            messageDiv.classList.add('status');
        }
        
        messageDiv.textContent = message;
        
        this.elements.messages.appendChild(messageDiv);
        this.elements.messages.scrollTop = this.elements.messages.scrollHeight;
    }
    
    /**
     * Show an error message
     * @param {string} errorText - Error message to display
     */
    showError(errorText) {
        this.appendMessage(`Error: ${errorText}`, 'error');
        console.error('UI Error:', errorText);
    }
    
    /**
     * Show a success message
     * @param {string} message - Success message to display
     */
    showSuccess(message) {
        this.appendMessage(message, 'assistant');
        console.log('UI Success:', message);
    }
    
    /**
     * Clear all messages
     */
    clearMessages() {
        if (this.elements.messages) {
            this.elements.messages.innerHTML = '';
        }
    }
    
    /**
     * Update button text
     * @param {string} buttonId - Button ID
     * @param {string} text - New text
     */
    updateButtonText(buttonId, text) {
        const button = document.getElementById(buttonId);
        if (button) {
            button.textContent = text;
        }
    }
    
    /**
     * Show loading state for a button
     * @param {string} buttonId - Button ID
     */
    showButtonLoading(buttonId) {
        const button = document.getElementById(buttonId);
        if (button) {
            button.disabled = true;
            button.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span> 连接中...';
        }
    }
    
    /**
     * Reset button to normal state
     * @param {string} buttonId - Button ID
     * @param {string} originalText - Original button text
     */
    resetButton(buttonId, originalText) {
        const button = document.getElementById(buttonId);
        if (button) {
            button.disabled = false;
            button.textContent = originalText;
        }
    }
}
