/**
 * WebSocket client for Chuner-256 Gemini video chat
 * Handles connection setup, data transmission, and event handling
 */
class WebSocketClient {
    constructor() {
        this.websocket = null;
        this.clientId = null;
        this.callbacks = {
            onMessage: null,
            onClose: null,
            onError: null
        };
        this.heartbeatInterval = null;
    }
  
    /**
     * Establish WebSocket connection and configure event handlers
     * @param {Object} config - Configuration for Gemini
     * @param {Object} callbacks - Event callbacks
     * @returns {Promise} - Resolves when connection is established
     */
    connect(config, callbacks) {
        return new Promise((resolve, reject) => {
            // Generate a unique ID for this client session
            this.clientId = crypto.randomUUID();
            
            // Store callbacks
            this.callbacks = callbacks;
            
            // Create WebSocket connection to Chuner-256 server
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const host = window.location.host;
            this.websocket = new WebSocket(`${protocol}//${host}/ws/${this.clientId}`);
            
            this.websocket.onopen = () => {
                console.log("WebSocket connection established");
                
                // Send initial configuration
                this.websocket.send(JSON.stringify({
                    type: 'config',
                    data: config
                }));
                
                // Start heartbeat
                this.startHeartbeat();
                
                resolve();
            };
            
            this.websocket.onmessage = (event) => {
                try {
                    const response = JSON.parse(event.data);
                    if (this.callbacks.onMessage) {
                        this.callbacks.onMessage(response);
                    }
                } catch (error) {
                    console.error('Error parsing WebSocket message:', error);
                }
            };
            
            this.websocket.onclose = () => {
                console.log("WebSocket connection closed");
                this.stopHeartbeat();
                if (this.callbacks.onClose) {
                    this.callbacks.onClose();
                }
            };
            
            this.websocket.onerror = (error) => {
                console.error("WebSocket error:", error);
                this.stopHeartbeat();
                if (this.callbacks.onError) {
                    this.callbacks.onError(error);
                }
                reject(error);
            };
        });
    }
    
    /**
     * Check if websocket is connected
     * @returns {boolean} - True if connected
     */
    isConnected() {
        return this.websocket && this.websocket.readyState === WebSocket.OPEN;
    }
    
    /**
     * Send image data to the server
     * @param {string} base64Image - Base64 encoded image data
     */
    sendImage(base64Image) {
        if (!this.isConnected()) return;
        
        this.websocket.send(JSON.stringify({
            type: 'image',
            data: base64Image
        }));
    }
    
    /**
     * Send audio data to the server
     * @param {string} base64Audio - Base64 encoded audio data
     */
    sendAudio(base64Audio) {
        if (!this.isConnected()) {
            console.warn('WebSocket not connected, cannot send audio');
            return;
        }
        
        console.log(`Sending audio data: ${base64Audio.length} bytes`);
        
        this.websocket.send(JSON.stringify({
            type: 'audio',
            data: base64Audio
        }));
    }
    
    /**
     * Send control message to the server
     * @param {string} action - Control action ('start' or 'stop')
     */
    sendControl(action) {
        if (!this.isConnected()) return;
        
        this.websocket.send(JSON.stringify({
            type: 'control',
            action: action
        }));
    }
    
    /**
     * Send ping message for heartbeat
     */
    sendPing() {
        if (!this.isConnected()) return;
        
        this.websocket.send(JSON.stringify({
            type: 'ping'
        }));
    }
    
    /**
     * Start heartbeat interval
     */
    startHeartbeat() {
        this.heartbeatInterval = setInterval(() => {
            this.sendPing();
        }, 30000); // Send ping every 30 seconds
    }
    
    /**
     * Stop heartbeat interval
     */
    stopHeartbeat() {
        if (this.heartbeatInterval) {
            clearInterval(this.heartbeatInterval);
            this.heartbeatInterval = null;
        }
    }
    
    /**
     * Update session ID for digital human integration
     * @param {string} sessionId - New session ID
     */
    updateSessionId(sessionId) {
        if (!this.isConnected()) return;
        
        console.log('Sending session update:', sessionId);
        this.websocket.send(JSON.stringify({
            type: 'session_update',
            sessionid: sessionId
        }));
    }
    
    /**
     * Close the WebSocket connection
     */
    disconnect() {
        this.stopHeartbeat();
        if (this.websocket) {
            this.websocket.close();
            this.websocket = null;
        }
    }
}
