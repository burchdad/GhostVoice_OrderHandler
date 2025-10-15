"""
Edge Audio Gateway for Drive-Thru Intercom Systems
Ultra-low latency audio bridge between intercom hardware and GhostVoice
"""

import asyncio
import websockets
import sounddevice as sd
import numpy as np
import json
import struct
import logging
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import queue
import threading
import time
import os

logger = logging.getLogger(__name__)

# ================================
# AUDIO CONFIGURATION
# ================================

@dataclass
class AudioConfig:
    """Audio processing configuration"""
    sample_rate: int = 16000
    channels: int = 1
    frame_ms: int = 20  # 20ms frames for low latency
    bit_depth: int = 16
    device_in: Optional[int] = None  # Input device index (mic from intercom)
    device_out: Optional[int] = None  # Output device index (speaker to intercom)
    buffer_frames: int = 4  # Number of frames to buffer
    enable_noise_suppression: bool = True
    enable_agc: bool = True  # Automatic Gain Control
    enable_vad: bool = True  # Voice Activity Detection
    
    @property
    def frame_samples(self) -> int:
        return int(self.sample_rate * self.frame_ms / 1000)
    
    @property
    def bytes_per_frame(self) -> int:
        return self.frame_samples * self.channels * (self.bit_depth // 8)

@dataclass
class AudioStats:
    """Audio quality statistics"""
    packets_sent: int = 0
    packets_received: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    latency_samples: list = field(default_factory=list)
    last_activity: Optional[datetime] = None
    connection_time: Optional[datetime] = None
    
    @property
    def avg_latency_ms(self) -> float:
        if not self.latency_samples:
            return 0.0
        return sum(self.latency_samples) / len(self.latency_samples)

# ================================
# AUDIO PROCESSING
# ================================

class AudioProcessor:
    """Audio processing pipeline with noise suppression and VAD"""
    
    def __init__(self, config: AudioConfig):
        self.config = config
        self.noise_suppressor = None
        self.vad_detector = None
        
        if config.enable_noise_suppression:
            self._init_noise_suppression()
        
        if config.enable_vad:
            self._init_vad()
    
    def _init_noise_suppression(self):
        """Initialize noise suppression (placeholder for actual implementation)"""
        # In production, you would use rnnoise, WebRTC NS, or similar
        logger.info("Noise suppression initialized (placeholder)")
    
    def _init_vad(self):
        """Initialize Voice Activity Detection"""
        # In production, you would use WebRTC VAD or similar
        logger.info("VAD initialized (placeholder)")
    
    def process_input_audio(self, audio_data: np.ndarray) -> tuple[np.ndarray, bool]:
        """Process input audio and return processed audio + voice activity flag"""
        processed_audio = audio_data.copy()
        
        # Apply noise suppression
        if self.config.enable_noise_suppression and self.noise_suppressor:
            processed_audio = self._apply_noise_suppression(processed_audio)
        
        # Apply AGC
        if self.config.enable_agc:
            processed_audio = self._apply_agc(processed_audio)
        
        # Detect voice activity
        has_voice = True  # Placeholder - always true for demo
        if self.config.enable_vad and self.vad_detector:
            has_voice = self._detect_voice_activity(processed_audio)
        
        return processed_audio, has_voice
    
    def process_output_audio(self, audio_data: np.ndarray) -> np.ndarray:
        """Process output audio before sending to speaker"""
        processed_audio = audio_data.copy()
        
        # Apply output processing (volume normalization, etc.)
        processed_audio = self._normalize_volume(processed_audio)
        
        return processed_audio
    
    def _apply_noise_suppression(self, audio: np.ndarray) -> np.ndarray:
        """Apply noise suppression (placeholder)"""
        # Placeholder - in production use rnnoise or WebRTC
        return audio
    
    def _apply_agc(self, audio: np.ndarray) -> np.ndarray:
        """Apply Automatic Gain Control"""
        # Simple AGC implementation
        max_val = np.max(np.abs(audio))
        if max_val > 0:
            target_level = 0.7
            gain = min(target_level / max_val, 4.0)  # Max 4x gain
            audio = audio * gain
        return audio
    
    def _detect_voice_activity(self, audio: np.ndarray) -> bool:
        """Detect voice activity (placeholder)"""
        # Simple energy-based VAD
        energy = np.mean(audio ** 2)
        threshold = 0.001  # Adjust based on environment
        return energy > threshold
    
    def _normalize_volume(self, audio: np.ndarray) -> np.ndarray:
        """Normalize audio volume"""
        max_val = np.max(np.abs(audio))
        if max_val > 0.95:  # Prevent clipping
            audio = audio * (0.95 / max_val)
        return audio

# ================================
# EDGE GATEWAY
# ================================

class EdgeAudioGateway:
    """Main edge gateway class for drive-thru audio processing"""
    
    def __init__(self, config: AudioConfig, websocket_url: str, lane_id: str = "lane_1"):
        self.config = config
        self.websocket_url = websocket_url
        self.lane_id = lane_id
        self.processor = AudioProcessor(config)
        self.stats = AudioStats()
        
        # Audio streams
        self.input_stream: Optional[sd.InputStream] = None
        self.output_stream: Optional[sd.OutputStream] = None
        
        # WebSocket connection
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.is_connected = False
        self.is_running = False
        
        # Audio queues
        self.audio_input_queue = queue.Queue(maxsize=self.config.buffer_frames * 2)
        self.audio_output_queue = queue.Queue(maxsize=self.config.buffer_frames * 2)
        
        # Threading
        self.audio_thread: Optional[threading.Thread] = None
        self.websocket_thread: Optional[threading.Thread] = None
        
        # Callbacks
        self.on_voice_activity: Optional[Callable[[bool], None]] = None
        self.on_connection_status: Optional[Callable[[bool], None]] = None
    
    async def start(self):
        """Start the edge gateway"""
        logger.info(f"Starting EdgeAudioGateway for {self.lane_id}")
        
        try:
            # Initialize audio devices
            self._init_audio_devices()
            
            # Start audio processing thread
            self.is_running = True
            self.audio_thread = threading.Thread(target=self._audio_worker, daemon=True)
            self.audio_thread.start()
            
            # Connect to WebSocket
            await self._connect_websocket()
            
            logger.info(f"EdgeAudioGateway started successfully for {self.lane_id}")
            
        except Exception as e:
            logger.error(f"Failed to start EdgeAudioGateway: {e}")
            await self.stop()
            raise
    
    async def stop(self):
        """Stop the edge gateway"""
        logger.info("Stopping EdgeAudioGateway")
        
        self.is_running = False
        
        # Close WebSocket
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
            self.is_connected = False
        
        # Stop audio streams
        if self.input_stream:
            self.input_stream.stop()
            self.input_stream.close()
            self.input_stream = None
        
        if self.output_stream:
            self.output_stream.stop()
            self.output_stream.close()
            self.output_stream = None
        
        # Wait for threads to finish
        if self.audio_thread and self.audio_thread.is_alive():
            self.audio_thread.join(timeout=2.0)
        
        logger.info("EdgeAudioGateway stopped")
    
    def _init_audio_devices(self):
        """Initialize audio input and output devices"""
        try:
            # List available devices for debugging
            devices = sd.query_devices()
            logger.info(f"Available audio devices: {len(devices)}")
            for i, device in enumerate(devices):
                logger.debug(f"Device {i}: {device['name']} (in:{device['max_input_channels']}, out:{device['max_output_channels']})")
            
            # Create input stream (microphone from intercom)
            self.input_stream = sd.InputStream(
                device=self.config.device_in,
                channels=self.config.channels,
                samplerate=self.config.sample_rate,
                dtype=np.int16,
                blocksize=self.config.frame_samples,
                callback=self._audio_input_callback,
                latency='low'
            )
            
            # Create output stream (speaker to intercom)
            self.output_stream = sd.OutputStream(
                device=self.config.device_out,
                channels=self.config.channels,
                samplerate=self.config.sample_rate,
                dtype=np.int16,
                blocksize=self.config.frame_samples,
                callback=self._audio_output_callback,
                latency='low'
            )
            
            # Start streams
            self.input_stream.start()
            self.output_stream.start()
            
            logger.info("Audio devices initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize audio devices: {e}")
            raise
    
    def _audio_input_callback(self, indata: np.ndarray, frames: int, time_info, status):
        """Callback for audio input (microphone)"""
        if status:
            logger.warning(f"Audio input status: {status}")
        
        try:
            # Process audio
            processed_audio, has_voice = self.processor.process_input_audio(indata[:, 0])
            
            # Update voice activity
            if has_voice:
                self.stats.last_activity = datetime.now()
                if self.on_voice_activity:
                    self.on_voice_activity(True)
            
            # Queue for WebSocket transmission
            if not self.audio_input_queue.full():
                self.audio_input_queue.put(processed_audio.tobytes())
                
        except Exception as e:
            logger.error(f"Audio input callback error: {e}")
    
    def _audio_output_callback(self, outdata: np.ndarray, frames: int, time_info, status):
        """Callback for audio output (speaker)"""
        if status:
            logger.warning(f"Audio output status: {status}")
        
        try:
            # Get audio from queue
            if not self.audio_output_queue.empty():
                audio_bytes = self.audio_output_queue.get_nowait()
                audio_data = np.frombuffer(audio_bytes, dtype=np.int16)
                
                if len(audio_data) == frames:
                    # Process and play audio
                    processed_audio = self.processor.process_output_audio(audio_data)
                    outdata[:, 0] = processed_audio
                else:
                    # Size mismatch, fill with silence
                    outdata.fill(0)
            else:
                # No audio available, output silence
                outdata.fill(0)
                
        except Exception as e:
            logger.error(f"Audio output callback error: {e}")
            outdata.fill(0)
    
    def _audio_worker(self):
        """Worker thread for audio processing and WebSocket communication"""
        while self.is_running:
            try:
                # Send audio to WebSocket
                if self.is_connected and not self.audio_input_queue.empty():
                    audio_data = self.audio_input_queue.get(timeout=0.1)
                    asyncio.run_coroutine_threadsafe(
                        self._send_audio_to_websocket(audio_data),
                        asyncio.get_event_loop()
                    )
                    
                time.sleep(0.001)  # Small delay to prevent busy waiting
                
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Audio worker error: {e}")
                time.sleep(0.1)
    
    async def _connect_websocket(self):
        """Connect to WebSocket server"""
        try:
            # Add lane ID and audio config to URL parameters
            url_with_params = f"{self.websocket_url}?lane_id={self.lane_id}&sample_rate={self.config.sample_rate}"
            
            self.websocket = await websockets.connect(
                url_with_params,
                ping_interval=10,
                ping_timeout=10,
                max_size=None  # Allow large audio frames
            )
            
            self.is_connected = True
            self.stats.connection_time = datetime.now()
            
            if self.on_connection_status:
                self.on_connection_status(True)
            
            logger.info(f"Connected to WebSocket: {self.websocket_url}")
            
            # Start receiving audio
            await self._websocket_receiver()
            
        except Exception as e:
            logger.error(f"WebSocket connection error: {e}")
            self.is_connected = False
            if self.on_connection_status:
                self.on_connection_status(False)
            raise
    
    async def _websocket_receiver(self):
        """Receive audio and control messages from WebSocket"""
        try:
            while self.is_connected and self.websocket:
                message = await self.websocket.recv()
                
                if isinstance(message, bytes):
                    # Audio data from TTS
                    if not self.audio_output_queue.full():
                        self.audio_output_queue.put(message)
                        self.stats.packets_received += 1
                        self.stats.bytes_received += len(message)
                else:
                    # JSON control message
                    await self._handle_control_message(json.loads(message))
                    
        except websockets.exceptions.ConnectionClosed:
            logger.info("WebSocket connection closed")
            self.is_connected = False
        except Exception as e:
            logger.error(f"WebSocket receiver error: {e}")
            self.is_connected = False
    
    async def _send_audio_to_websocket(self, audio_data: bytes):
        """Send audio data to WebSocket"""
        if not self.is_connected or not self.websocket:
            return
        
        try:
            # Send metadata first
            metadata = {
                "type": "audio",
                "format": "pcm16",
                "sample_rate": self.config.sample_rate,
                "channels": self.config.channels,
                "timestamp": datetime.now().isoformat(),
                "lane_id": self.lane_id
            }
            
            await self.websocket.send(json.dumps(metadata))
            await self.websocket.send(audio_data)
            
            self.stats.packets_sent += 1
            self.stats.bytes_sent += len(audio_data)
            
        except Exception as e:
            logger.error(f"Error sending audio to WebSocket: {e}")
            self.is_connected = False
    
    async def _handle_control_message(self, message: Dict[str, Any]):
        """Handle control messages from server"""
        msg_type = message.get("type")
        
        if msg_type == "tts_start":
            logger.debug("TTS started")
        elif msg_type == "tts_end":
            logger.debug("TTS ended")
        elif msg_type == "barge_in":
            logger.debug("Barge-in detected")
            # Clear output queue to stop current TTS
            while not self.audio_output_queue.empty():
                try:
                    self.audio_output_queue.get_nowait()
                except queue.Empty:
                    break
        elif msg_type == "status_request":
            await self._send_status_update()
        else:
            logger.warning(f"Unknown control message type: {msg_type}")
    
    async def _send_status_update(self):
        """Send status update to server"""
        if not self.is_connected or not self.websocket:
            return
        
        status = {
            "type": "status",
            "lane_id": self.lane_id,
            "connected": self.is_connected,
            "audio_config": {
                "sample_rate": self.config.sample_rate,
                "channels": self.config.channels,
                "frame_ms": self.config.frame_ms
            },
            "stats": {
                "packets_sent": self.stats.packets_sent,
                "packets_received": self.stats.packets_received,
                "bytes_sent": self.stats.bytes_sent,
                "bytes_received": self.stats.bytes_received,
                "avg_latency_ms": self.stats.avg_latency_ms,
                "last_activity": self.stats.last_activity.isoformat() if self.stats.last_activity else None,
                "uptime_seconds": (datetime.now() - self.stats.connection_time).total_seconds() if self.stats.connection_time else 0
            }
        }
        
        try:
            await self.websocket.send(json.dumps(status))
        except Exception as e:
            logger.error(f"Error sending status update: {e}")

# ================================
# CONFIGURATION AND DEPLOYMENT
# ================================

def get_audio_config_from_env() -> AudioConfig:
    """Get audio configuration from environment variables"""
    return AudioConfig(
        sample_rate=int(os.getenv("AUDIO_SAMPLE_RATE", "16000")),
        channels=int(os.getenv("AUDIO_CHANNELS", "1")),
        frame_ms=int(os.getenv("AUDIO_FRAME_MS", "20")),
        device_in=int(os.getenv("AUDIO_DEVICE_IN")) if os.getenv("AUDIO_DEVICE_IN") else None,
        device_out=int(os.getenv("AUDIO_DEVICE_OUT")) if os.getenv("AUDIO_DEVICE_OUT") else None,
        enable_noise_suppression=os.getenv("ENABLE_NOISE_SUPPRESSION", "true").lower() == "true",
        enable_agc=os.getenv("ENABLE_AGC", "true").lower() == "true",
        enable_vad=os.getenv("ENABLE_VAD", "true").lower() == "true"
    )

async def main():
    """Main entry point for edge gateway"""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Get configuration
    config = get_audio_config_from_env()
    websocket_url = os.getenv("GHOSTVOICE_WS_URL", "ws://localhost:8000/ws/drive_thru")
    lane_id = os.getenv("LANE_ID", "lane_1")
    
    logger.info(f"Starting EdgeAudioGateway for {lane_id}")
    logger.info(f"WebSocket URL: {websocket_url}")
    logger.info(f"Audio config: {config}")
    
    # Create and start gateway
    gateway = EdgeAudioGateway(config, websocket_url, lane_id)
    
    # Setup callbacks
    def on_voice_activity(active: bool):
        if active:
            logger.debug("Voice activity detected")
    
    def on_connection_status(connected: bool):
        logger.info(f"Connection status: {'connected' if connected else 'disconnected'}")
    
    gateway.on_voice_activity = on_voice_activity
    gateway.on_connection_status = on_connection_status
    
    try:
        await gateway.start()
        
        # Keep running until interrupted
        while True:
            await asyncio.sleep(1)
            
            # Print stats every 30 seconds
            if gateway.stats.connection_time:
                uptime = (datetime.now() - gateway.stats.connection_time).total_seconds()
                if int(uptime) % 30 == 0:
                    logger.info(f"Stats - Sent: {gateway.stats.packets_sent} packets, "
                              f"Received: {gateway.stats.packets_received} packets, "
                              f"Uptime: {uptime:.0f}s")
    
    except KeyboardInterrupt:
        logger.info("Shutdown requested")
    except Exception as e:
        logger.error(f"Gateway error: {e}")
    finally:
        await gateway.stop()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown complete")
    except Exception as e:
        print(f"Error: {e}")
        exit(1)