/**
 * Gemini Main - Video Chat Integration for Chuner-256
 * Main entry point and coordinator for video chat functionality
 */

// Global instance
let geminiVideoChat = null;

// Wait for all dependencies to be available
function initializeGeminiVideoChat() {
    // Check if DOM is ready
    if (document.readyState === 'loading') {
        console.log('DOM not ready, waiting...');
        setTimeout(initializeGeminiVideoChat, 100);
        return;
    }
    
    // Check if all required classes are available
    if (typeof VideoManager === 'undefined') {
        console.warn('VideoManager not available, retrying...');
        setTimeout(initializeGeminiVideoChat, 100);
        return;
    }
    
    if (typeof WebSocketClient === 'undefined') {
        console.warn('WebSocketClient not available, retrying...');
        setTimeout(initializeGeminiVideoChat, 100);
        return;
    }
    
    if (typeof UIController === 'undefined') {
        console.warn('UIController not available, retrying...');
        setTimeout(initializeGeminiVideoChat, 100);
        return;
    }
    
    // All dependencies available, create instance
    console.log('All dependencies available, initializing GeminiVideoChat...');
    geminiVideoChat = new GeminiVideoChat();
    
    // Set global instance
    window.geminiVideoChat = geminiVideoChat;
    console.log('Global geminiVideoChat instance set');
}

class GeminiVideoChat {
    constructor() {
        // App state
        this.isStreaming = false;
        this.currentMode = null; // 'camera' or 'screen'
        
        // Initialize managers
        this.videoManager = new VideoManager();
        this.webSocketClient = new WebSocketClient();
        this.uiController = new UIController();
        
        // Initialize immediately
        this.init();
    }
    
    /**
     * Initialize the video chat application
     */
    init() {
        console.log('Initializing Gemini Video Chat...');
        
        // Initialize video manager
        if (!this.videoManager.initialize('videoPreviewContainer')) {
            console.error('Failed to initialize video manager');
            return;
        }
        
        // Set up event listeners
        this.initEventListeners();
        
        console.log('Gemini Video Chat initialized successfully');
    }
    
    /**
     * Set up event listeners for UI buttons
     */
    initEventListeners() {
        // Camera button
        const startCameraBtn = document.getElementById('startCameraBtn');
        if (startCameraBtn) {
            startCameraBtn.addEventListener('click', () => this.startVideoChat('camera'));
        } else {
            console.warn('startCameraBtn not found');
        }
        
        // Screen share button
        const startScreenBtn = document.getElementById('startScreenBtn');
        if (startScreenBtn) {
            startScreenBtn.addEventListener('click', () => this.startVideoChat('screen'));
        } else {
            console.warn('startScreenBtn not found');
        }
        
        // Stop button
        const stopVideoBtn = document.getElementById('stopVideoBtn');
        if (stopVideoBtn) {
            stopVideoBtn.addEventListener('click', () => this.stopVideoChat());
        } else {
            console.warn('stopVideoBtn not found');
        }
        
        console.log('Event listeners initialized');
    }
    
    /**
     * Start video chat with specified mode
     * @param {string} mode - 'camera' or 'screen'
     */
    async startVideoChat(mode) {
        if (this.isStreaming) {
            console.log('Already streaming, ignoring start request');
            return;
        }
        
        console.log('Starting video chat in mode:', mode);
        this.currentMode = mode;
        
        try {
            // Update UI to loading state
            this.uiController.showButtonLoading(`start${mode.charAt(0).toUpperCase() + mode.slice(1)}Btn`);
            
            // Get configuration
            const config = this.uiController.getConfig();
            console.log('Using config:', config);
            
            // Initialize WebSocket connection
            await this.webSocketClient.connect(config, {
                onMessage: this.handleWebSocketMessage.bind(this),
                onClose: this.handleWebSocketClose.bind(this),
                onError: this.handleWebSocketError.bind(this)
            });
            console.log('WebSocket connected');
            
            // Initialize video capture with audio
            await this.videoManager.startCapture(mode, 
                (imageData) => {
                    this.webSocketClient.sendImage(imageData);
                },
                (audioData) => {
                    this.webSocketClient.sendAudio(audioData);
                }
            );
            console.log('Video and audio capture initialized');
            
            // Show video preview
            this.videoManager.showPreview();
            this.uiController.showVideoPreview();
            
            // Update UI state
            this.isStreaming = true;
            this.uiController.updateUIForStreaming(true);
            
            // Reset button states
            this.uiController.resetButton(`start${mode.charAt(0).toUpperCase() + mode.slice(1)}Btn`, 
                mode === 'camera' ? '视频聊天' : '屏幕共享');
            
            console.log('Video chat started successfully');
            this.uiController.showSuccess(`视频聊天已启动 (${mode === 'camera' ? '摄像头' : '屏幕共享'})`);
            
        } catch (error) {
            console.error('Error starting video chat:', error);
            this.uiController.showError(`启动失败: ${error.message}`);
            
            // Reset button states
            this.uiController.resetButton(`start${mode.charAt(0).toUpperCase() + mode.slice(1)}Btn`, 
                mode === 'camera' ? '视频聊天' : '屏幕共享');
            
            // Clean up on error
            this.cleanup();
        }
    }
    
    /**
     * Stop video chat
     */
    stopVideoChat() {
        if (!this.isStreaming) {
            console.log('Not streaming, ignoring stop request');
            return;
        }
        
        console.log('Stopping video chat');
        
        // Send stop control message
        this.webSocketClient.sendControl('stop');
        
        // Clean up resources
        this.cleanup();
        
        console.log('Video chat stopped');
        this.uiController.showSuccess('视频聊天已停止');
    }
    
    /**
     * Clean up resources
     */
    cleanup() {
        // Stop video capture
        this.videoManager.stopCapture();
        this.videoManager.hidePreview();
        
        // Close WebSocket connection
        this.webSocketClient.disconnect();
        
        // Hide video preview
        this.uiController.hideVideoPreview();
        
        // Update UI state
        this.isStreaming = false;
        this.uiController.updateUIForStreaming(false);
        
        // Reset state
        this.currentMode = null;
    }
    
    /**
     * Handle WebSocket messages
     * @param {Object} message - Received message
     */
    handleWebSocketMessage(message) {
        console.log('Received WebSocket message:', message.type);
        
        switch (message.type) {
            case 'text':
                // Display text response
                if (message.text) {
                    this.uiController.appendMessage(message.text, 'assistant');
                }
                break;
                
            case 'turn_complete':
                // Turn completed
                console.log('Turn completed');
                break;
                
            case 'status':
                // Display status message
                if (message.message) {
                    this.uiController.appendMessage(message.message, 'status');
                    console.log('Status:', message.message);
                }
                break;
                
            case 'error':
                // Display error message
                if (message.message) {
                    this.uiController.showError(message.message);
                }
                break;
                
            case 'pong':
                // Heartbeat response
                console.log('Received pong');
                break;
                
            default:
                console.log('Unknown message type:', message.type);
        }
    }
    
    /**
     * Handle WebSocket connection close
     */
    handleWebSocketClose() {
        console.log('WebSocket connection closed');
        if (this.isStreaming) {
            this.uiController.showError('连接已断开');
            this.cleanup();
        }
    }
    
    /**
     * Handle WebSocket errors
     * @param {Error} error - Error object
     */
    handleWebSocketError(error) {
        console.error('WebSocket error:', error);
        this.uiController.showError(`连接错误: ${error.message}`);
        if (this.isStreaming) {
            this.cleanup();
        }
    }
}

// Export for potential external use
window.GeminiVideoChat = GeminiVideoChat;

// Start initialization when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initializeGeminiVideoChat);
} else {
    // DOM is already ready
    initializeGeminiVideoChat();
}
