/**
 * Video Manager class for Chuner-256
 * Handles video/screen capture and frame extraction at 1fps
 * Also handles audio capture for video chat functionality
 */
class VideoManager {
    constructor() {
        this.videoStream = null;
        this.audioStream = null;
        this.videoElement = null;
        this.canvasElement = null;
        this.videoInterval = null;
        this.audioInterval = null;
        this.onImageData = null;
        this.onAudioData = null;
        this.previewContainer = null;
        this.audioContext = null;
        this.audioProcessor = null;
        this.audioSource = null;
    }
    
    /**
     * Initialize video elements
     * @param {string} previewContainerId - ID of the preview container
     */
    initialize(previewContainerId) {
        this.previewContainer = document.getElementById(previewContainerId);
        if (!this.previewContainer) {
            console.error('Preview container not found:', previewContainerId);
            return false;
        }
        
        // Create video and canvas elements
        this.videoElement = document.createElement('video');
        this.videoElement.autoplay = true;
        this.videoElement.muted = true;
        this.videoElement.style.width = '100%';
        this.videoElement.style.height = '100%';
        this.videoElement.style.objectFit = 'cover';
        
        this.canvasElement = document.createElement('canvas');
        this.canvasElement.style.display = 'none';
        
        // Add elements to container
        this.previewContainer.appendChild(this.videoElement);
        this.previewContainer.appendChild(this.canvasElement);
        
        return true;
    }
    
    /**
     * Start video capture from camera or screen
     * @param {string} mode - 'camera' or 'screen'
     * @param {Function} onImageData - Callback for captured image data
     * @param {Function} onAudioData - Callback for captured audio data
     * @returns {Promise} - Resolves when video capture is initialized
     */
    async startCapture(mode, onImageData, onAudioData) {
        this.onImageData = onImageData;
        this.onAudioData = onAudioData;
        
        if (!this.videoElement || !this.canvasElement) {
            throw new Error('Video elements not initialized');
        }
        
        try {
            // Get video stream based on mode
            if (mode === 'camera') {
                this.videoStream = await navigator.mediaDevices.getUserMedia({
                    video: { 
                        width: { ideal: 320 }, 
                        height: { ideal: 240 },
                        frameRate: { ideal: 1 }
                    },
                    audio: {
                        echoCancellation: true,
                        noiseSuppression: true,
                        autoGainControl: true,
                        sampleRate: 16000
                    }
                });
            } else if (mode === 'screen') {
                this.videoStream = await navigator.mediaDevices.getDisplayMedia({
                    video: { 
                        width: { ideal: 640 }, 
                        height: { ideal: 360 },
                        frameRate: { ideal: 1 }
                    },
                    audio: {
                        echoCancellation: true,
                        noiseSuppression: true,
                        autoGainControl: true,
                        sampleRate: 16000
                    }
                });
            } else {
                throw new Error(`Invalid capture mode: ${mode}`);
            }
            
            // Set video source
            this.videoElement.srcObject = this.videoStream;
            
            // Wait for video to be ready
            await new Promise((resolve) => {
                this.videoElement.onloadedmetadata = () => {
                    this.videoElement.play();
                    resolve();
                };
            });
            
            // Start capturing frames at 1fps
            this.videoInterval = setInterval(() => {
                this.captureAndSendFrame();
            }, 1000); // 1 second per frame
            
            // Start audio capture
            await this.startAudioCapture();
            
            console.log(`Video capture started in ${mode} mode at 1fps with audio`);
            
        } catch (error) {
            console.error('Error initializing video capture:', error);
            throw new Error(`Video capture failed: ${error.message}`);
        }
    }
    
    /**
     * Start audio capture and processing
     * @private
     */
    async startAudioCapture() {
        try {
            // Get audio tracks from the video stream
            const audioTracks = this.videoStream.getAudioTracks();
            if (audioTracks.length === 0) {
                console.warn('No audio tracks found in video stream');
                return;
            }
            
            // Create audio context for processing
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
            
            // Create audio stream from video stream
            const audioStream = new MediaStream(audioTracks);
            
            // Create audio source from stream
            this.audioSource = this.audioContext.createMediaStreamSource(audioStream);
            
            // Create script processor for audio data
            this.audioProcessor = this.audioContext.createScriptProcessor(4096, 1, 1);
            
            // Connect audio nodes
            this.audioSource.connect(this.audioProcessor);
            this.audioProcessor.connect(this.audioContext.destination);
            
            // Process audio data
            this.audioProcessor.onaudioprocess = (event) => {
                this.processAudioData(event);
            };
            
            console.log('Audio capture started');
            
        } catch (error) {
            console.error('Error starting audio capture:', error);
        }
    }
    
    /**
     * Process audio data and send through callback
     * @param {AudioProcessingEvent} event - Audio processing event
     * @private
     */
    processAudioData(event) {
        if (!this.onAudioData) {
            console.warn('Audio callback not set, skipping audio processing');
            return;
        }
        
        try {
            // Get audio data from input channel
            const inputData = event.inputBuffer.getChannelData(0);
            
            // Check if audio data has meaningful content
            // Much lower threshold for better sensitivity
            let hasAudio = false;
            let maxAmplitude = 0;
            let rms = 0;
            
            // Calculate RMS (Root Mean Square) for better audio detection
            for (let i = 0; i < inputData.length; i++) {
                const amplitude = Math.abs(inputData[i]);
                rms += amplitude * amplitude;
                if (amplitude > maxAmplitude) {
                    maxAmplitude = amplitude;
                }
            }
            rms = Math.sqrt(rms / inputData.length);
            
            // Use both RMS and peak amplitude for detection
            const threshold = 0.0001; // Very low threshold for maximum sensitivity
            if (rms > threshold || maxAmplitude > threshold * 5) {
                hasAudio = true;
            }
            
            if (!hasAudio) {
                console.debug(`No meaningful audio detected, RMS: ${rms.toFixed(6)}, max amplitude: ${maxAmplitude.toFixed(6)}, skipping`);
                return;
            }
            
            // Convert to 16-bit PCM
            const pcmData = new Int16Array(inputData.length);
            for (let i = 0; i < inputData.length; i++) {
                pcmData[i] = Math.max(-32768, Math.min(32767, inputData[i] * 32768));
            }
            
            // Convert to base64
            const base64Audio = btoa(String.fromCharCode(...new Uint8Array(pcmData.buffer)));
            
            console.log(`Audio processed: ${inputData.length} samples, base64 length: ${base64Audio.length}, RMS: ${rms.toFixed(6)}, max amplitude: ${maxAmplitude.toFixed(6)}`);
            
            // Send through callback
            if (this.onAudioData) {
                this.onAudioData(base64Audio);
                console.log('Audio data sent to callback');
            } else {
                console.warn('Audio callback not set, audio data not sent');
            }
            
        } catch (error) {
            console.error('Error processing audio data:', error);
        }
    }
    
    /**
     * Stop video capture and release resources
     */
    stopCapture() {
        // Stop frame capture
        if (this.videoInterval) {
            clearInterval(this.videoInterval);
            this.videoInterval = null;
        }
        
        // Stop audio capture
        this.stopAudioCapture();
        
        // Stop video tracks
        if (this.videoStream) {
            this.videoStream.getTracks().forEach(track => track.stop());
            this.videoStream = null;
        }
        
        // Clear video source
        if (this.videoElement) {
            this.videoElement.srcObject = null;
        }
        
        console.log('Video capture stopped');
    }
    
    /**
     * Stop audio capture and release resources
     * @private
     */
    stopAudioCapture() {
        if (this.audioProcessor) {
            this.audioProcessor.disconnect();
            this.audioProcessor = null;
        }
        
        if (this.audioSource) {
            this.audioSource.disconnect();
            this.audioSource = null;
        }
        
        if (this.audioContext) {
            this.audioContext.close();
            this.audioContext = null;
        }
        
        console.log('Audio capture stopped');
    }
    
    /**
     * Capture current video frame and send through callback
     * @private
     */
    captureAndSendFrame() {
        if (!this.videoStream || !this.onImageData || !this.videoElement || !this.canvasElement) {
            return;
        }
        
        try {
            const ctx = this.canvasElement.getContext('2d');
            if (!ctx) {
                console.error('Failed to get canvas context');
                return;
            }
            
            // Set canvas size to match video dimensions
            this.canvasElement.width = this.videoElement.videoWidth;
            this.canvasElement.height = this.videoElement.videoHeight;
            
            // Draw video frame to canvas
            ctx.drawImage(this.videoElement, 0, 0, this.videoElement.videoWidth, this.videoElement.videoHeight);
            
            // Get JPEG image as base64
            const base64Image = this.canvasElement.toDataURL('image/jpeg', 0.8).split(',')[1];
            
            // Send through callback
            this.onImageData(base64Image);
        } catch (error) {
            console.error('Error capturing frame:', error);
        }
    }
    
    /**
     * Show video preview
     */
    showPreview() {
        if (this.previewContainer) {
            this.previewContainer.style.display = 'block';
        }
    }
    
    /**
     * Hide video preview
     */
    hidePreview() {
        if (this.previewContainer) {
            this.previewContainer.style.display = 'none';
        }
    }
}
