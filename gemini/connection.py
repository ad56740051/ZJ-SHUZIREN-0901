import json
import os
from websockets import connect
from typing import Dict, Optional, Any
import asyncio
from logger import logger

class GeminiConnection:
    """
    Client for connecting to the Gemini Multimodal API
    Adapted for chuner-256 integration - NO EdgeTTS, only text responses
    Handles WebSocket communication and image streaming
    """
    
    def __init__(self):
        """
        Initialize the Gemini connection
        API key validation is deferred to connect() time
        """
        self.api_key = None  # Will be read from environment at connect time
        self.model = "gemini-2.0-flash-live-001"
        self.uri = None  # Will be set when API key is available
        self.ws = None
        self.config = None
        self.system_prompt = (
            "你的名字叫春儿,英文名Chuner,你的爸爸叫张静,今年2025年。你18岁，"
            "你来自南宋奉贤，你是从2024年穿越到奉贤张静爸爸家。你擅长弹古筝和琵琶，"
            "擅长舞剑。喜欢古典文学。每次回答问题你都要喊一声爸爸。"
        )

    def set_config(self, config_data: Dict[str, Any]) -> None:
        """
        Store configuration options
        
        Args:
            config_data: Dict containing configuration like:
                {
                  'googleSearch': True,
                  'allowInterruptions': False
                }
        """
        self.config = {
            'googleSearch': config_data.get('googleSearch', True),
            'allowInterruptions': config_data.get('allowInterruptions', False)
        }

    async def connect(self) -> None:
        """
        Establish WebSocket connection and send initial setup message
        API key validation happens here
        
        Raises:
            ValueError: If GEMINI_API_KEY is not set or configuration is not set
            ConnectionError: If connection fails
        """
        # Validate API key at connect time
        self.api_key = os.environ.get("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY environment variable is not set")
            
        if not self.config:
            raise ValueError("Configuration must be set before connecting.")

        # Build URI with API key
        self.uri = (
            "wss://generativelanguage.googleapis.com/ws/"
            "google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent"
            f"?key={self.api_key}"
        )

        try:
            self.ws = await connect(
                self.uri, 
                additional_headers={"Content-Type": "application/json"}
            )

            # Build 'setup' payload from config
            setup_message = {
                "setup": {
                    "model": f"models/{self.model}",
                    "generation_config": {
                        "response_modalities": ["TEXT"],  # Only request text responses
                    },
                    "system_instruction": {
                        "parts": [
                            {
                                "text": self.system_prompt
                            }
                        ]
                    }
                }
            }

            # Send setup as the first message
            await self.ws.send(json.dumps(setup_message))

            # Read the initial response from Gemini (often just an ack)
            setup_response = await self.ws.recv()
            logger.info(f"Gemini setup response: {setup_response}")
            
        except Exception as e:
            raise ConnectionError(f"Failed to connect to Gemini API: {str(e)}")

    async def send_text(self, text: str) -> None:
        """
        Send text message to Gemini.
        Can be used for system prompts or instructions.
        
        Args:
            text: Text content to send
        """
        if not self.ws:
            return
            
        text_msg = {
            "client_content": {
                "turns": [
                    {
                        "role": "user",
                        "parts": [{"text": text}]
                    }
                ],
                "turn_complete": True
            }
        }
        await self.ws.send(json.dumps(text_msg))

    async def send_image(self, base64_jpeg: str) -> None:
        """
        Send image data to Gemini.
        This is the primary method for video chat functionality.
        
        Args:
            base64_jpeg: Base64 encoded JPEG image data
        """
        if not self.ws:
            return
            
        payload = {
            "realtime_input": {
                "media_chunks": [
                    {
                        "data": base64_jpeg,
                        "mime_type": "image/jpeg"
                    }
                ]
            }
        }
        await self.ws.send(json.dumps(payload))

    async def send_audio(self, base64_audio: str) -> None:
        """
        Send audio data to Gemini.
        This is used for voice input in video chat functionality.
        
        Args:
            base64_audio: Base64 encoded audio data (16-bit PCM)
        """
        if not self.ws:
            return
            
        payload = {
            "realtime_input": {
                "media_chunks": [
                    {
                        "data": base64_audio,
                        "mime_type": "audio/pcm"
                    }
                ]
            }
        }
        await self.ws.send(json.dumps(payload))

    async def send_multimodal(self, base64_jpeg: str, base64_audio: str) -> None:
        """
        Send both image and audio data to Gemini in a single message.
        This is the preferred method for video chat functionality.
        
        Args:
            base64_jpeg: Base64 encoded JPEG image data
            base64_audio: Base64 encoded audio data (16-bit PCM)
        """
        if not self.ws:
            return
            
        payload = {
            "realtime_input": {
                "media_chunks": [
                    {
                        "data": base64_jpeg,
                        "mime_type": "image/jpeg"
                    },
                    {
                        "data": base64_audio,
                        "mime_type": "audio/pcm"
                    }
                ]
            }
        }
        await self.ws.send(json.dumps(payload))

    async def receive(self) -> Optional[str]:
        """
        Wait for next message from Gemini.
        Returns text content from Gemini responses.
        
        Returns:
            Text response string or None if connection is closed
        """
        if not self.ws:
            return None
            
        try:
            response = await self.ws.recv()
            response_data = json.loads(response)
            
            # Extract text content from Gemini response using correct structure
            # Based on AI-video-chat project's working implementation
            try:
                server_content = response_data.get("serverContent", {})
                if "modelTurn" in server_content:
                    parts = server_content["modelTurn"].get("parts", [])
                elif "parts" in server_content:
                    parts = server_content["parts"]
                else:
                    # Fallback to old structure for compatibility
                    if "content" in response_data:
                        content = response_data["content"]
                        if "parts" in content and len(content["parts"]) > 0:
                            text_part = content["parts"][0]
                            if "text" in text_part:
                                return text_part["text"]
                    return None
                
                # Extract text from parts
                for part in parts:
                    if "text" in part:
                        text_data = part["text"]
                        logger.info(f"Extracted text from Gemini response: {text_data[:50]}...")
                        return text_data
                
                # If no text found, return None
                logger.warning("No text content found in Gemini response")
                return None
                
            except Exception as parse_error:
                logger.error(f"Error parsing Gemini response structure: {parse_error}")
                # Return raw response for debugging
                return str(response_data)
            
        except json.JSONDecodeError:
            # If response is not JSON, return as-is
            logger.warning("Received non-JSON response from Gemini")
            return response
        except Exception as e:
            logger.error(f"Error parsing Gemini response: {e}")
            return None

    def is_connected(self) -> bool:
        """Check if the WebSocket connection is active."""
        if self.ws is None:
            return False
        try:
            # 尝试访问closed属性，如果不存在则使用其他方法
            return not self.ws.closed
        except AttributeError:
            # 如果closed属性不存在，检查其他可能的属性
            try:
                return hasattr(self.ws, 'state') and self.ws.state.name == 'OPEN'
            except:
                # 最后的备选方案：假设连接存在就是连接的
                return True

    async def close(self) -> None:
        """Close the WebSocket connection."""
        if self.ws:
            await self.ws.close()
            self.ws = None
            logger.info("Gemini WebSocket connection closed")
