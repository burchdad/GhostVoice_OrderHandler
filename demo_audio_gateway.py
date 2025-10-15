"""
Demo-friendly Audio Configuration
Simplified audio config for demo without complex hardware dependencies
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any

@dataclass
class AudioConfig:
    """Audio configuration for demo mode"""
    sample_rate: int = 16000
    channels: int = 1
    chunk_size: int = 1024
    format: str = "int16"
    
    # Demo mode settings
    demo_mode: bool = True
    mock_audio: bool = True
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "sample_rate": self.sample_rate,
            "channels": self.channels,
            "chunk_size": self.chunk_size,
            "format": self.format,
            "demo_mode": self.demo_mode,
            "mock_audio": self.mock_audio
        }

class DemoAudioGateway:
    """Demo version of audio gateway without hardware dependencies"""
    
    def __init__(self, config: AudioConfig = None):
        self.config = config or AudioConfig()
        self.is_recording = False
        self.connected_clients = set()
    
    async def start_audio_stream(self, websocket):
        """Mock audio stream for demo"""
        self.connected_clients.add(websocket)
        
        # Send demo audio status
        await websocket.send_json({
            "type": "audio_status",
            "status": "connected",
            "config": self.config.to_dict(),
            "message": "Demo audio gateway connected"
        })
    
    async def stop_audio_stream(self, websocket):
        """Stop mock audio stream"""
        self.connected_clients.discard(websocket)
        
        await websocket.send_json({
            "type": "audio_status", 
            "status": "disconnected",
            "message": "Demo audio gateway disconnected"
        })
    
    def start_recording(self):
        """Mock start recording"""
        self.is_recording = True
        return True
    
    def stop_recording(self):
        """Mock stop recording"""
        self.is_recording = False
        return True

# For backward compatibility
EdgeAudioGateway = DemoAudioGateway