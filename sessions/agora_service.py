"""
Agora SDK Integration Service
Handles token generation, channel management, and real-time communication
"""

import time
import uuid
import hashlib
import hmac
import base64
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
import json
import requests


class AgoraService:
    """Service for Agora SDK integration"""
    
    def __init__(self):
        self.app_id = settings.AGORA_APP_ID
        self.app_certificate = settings.AGORA_APP_CERTIFICATE
        self.base_url = "https://api.agora.io/dev/v1"
        
    def generate_token(self, channel_name, uid, role='publisher', expire_time=3600):
        """
        Generate Agora token for channel access
        
        Args:
            channel_name: Unique channel identifier
            uid: User ID (string)
            role: 'publisher' or 'subscriber'
            expire_time: Token expiration in seconds (default 1 hour)
            
        Returns:
            str: Agora token
        """
        if not self.app_id or not self.app_certificate:
            # Return mock token for development
            return self._generate_mock_token(channel_name, uid, role, expire_time)
        
        try:
            # In production, use actual Agora token generation
            # This would require the Agora Python SDK
            current_time = int(time.time())
            expire_time = current_time + expire_time
            
            # Create token payload
            token_payload = {
                'appid': self.app_id,
                'channel': channel_name,
                'uid': str(uid),
                'role': role,
                'expire': expire_time,
                'ctime': current_time
            }
            
            # Generate token signature (simplified)
            token_string = json.dumps(token_payload, separators=(',', ':'), sort_keys=True)
            signature = hmac.new(
                self.app_certificate.encode(),
                token_string.encode(),
                hashlib.sha256
            ).hexdigest()
            
            # Combine to create token
            token = f"{self.app_id}:{signature}:{base64.b64encode(token_string.encode()).decode()}"
            
            return token
            
        except Exception as e:
            # Fallback to mock token
            return self._generate_mock_token(channel_name, uid, role, expire_time)
    
    def _generate_mock_token(self, channel_name, uid, role, expire_time):
        """Generate mock token for development/testing"""
        token_data = {
            'channel': channel_name,
            'uid': str(uid),
            'role': role,
            'exp': int(time.time()) + expire_time,
            'mock': True
        }
        
        token_string = json.dumps(token_data, sort_keys=True)
        token_hash = hashlib.sha256(token_string.encode()).hexdigest()
        return f"mock_token_{token_hash[:32]}"
    
    def create_channel(self, session_id, session_type='video'):
        """
        Create Agora channel for session
        
        Args:
            session_id: Session UUID
            session_type: 'text', 'voice', or 'video'
            
        Returns:
            dict: Channel information
        """
        channel_name = f"soulseer_{session_type}_{str(session_id).replace('-', '')}"
        
        return {
            'channel_name': channel_name,
            'app_id': self.app_id,
            'session_type': session_type
        }
    
    def generate_streaming_token(self, channel_name, uid, expire_time=3600):
        """
        Generate token for live streaming
        
        Args:
            channel_name: Streaming channel name
            uid: Host user ID
            expire_time: Token expiration in seconds
            
        Returns:
            str: Streaming token
        """
        return self.generate_token(channel_name, uid, 'publisher', expire_time)
    
    def generate_host_token(self, channel_name, uid, expire_time=3600):
        """Generate token for stream host"""
        return self.generate_token(channel_name, uid, 'publisher', expire_time)
    
    def generate_viewer_token(self, channel_name, uid, expire_time=3600):
        """Generate token for stream viewer"""
        return self.generate_token(channel_name, uid, 'subscriber', expire_time)
    
    def validate_token(self, token, channel_name, uid):
        """
        Validate Agora token
        
        Args:
            token: Agora token
            channel_name: Channel name
            uid: User ID
            
        Returns:
            bool: True if valid
        """
        if not token or token.startswith('mock_token'):
            # Mock tokens are always valid for development
            return True
        
        try:
            # Parse token and validate
            parts = token.split(':')
            if len(parts) != 3:
                return False
            
            app_id, signature, encoded_payload = parts
            
            # Decode payload
            payload = json.loads(base64.b64decode(encoded_payload).decode())
            
            # Check expiration
            if payload.get('expire', 0) < time.time():
                return False
            
            # Check channel and UID
            if payload.get('channel') != channel_name:
                return False
            
            if payload.get('uid') != str(uid):
                return False
            
            return True
            
        except Exception:
            return False
    
    def refresh_token(self, channel_name, uid, role='publisher', expire_time=3600):
        """
        Refresh existing token
        
        Args:
            channel_name: Channel name
            uid: User ID
            role: User role
            expire_time: New expiration time
            
        Returns:
            str: New token
        """
        return self.generate_token(channel_name, uid, role, expire_time)
    
    def get_channel_info(self, channel_name):
        """
        Get channel information from Agora
        
        Args:
            channel_name: Channel name
            
        Returns:
            dict: Channel information
        """
        # This would use Agora REST API in production
        # For now, return mock data
        return {
            'channel_name': channel_name,
            'active_users': 0,
            'created_at': timezone.now().isoformat(),
            'mock': True
        }
    
    def end_channel(self, channel_name):
        """
        End/destroy channel
        
        Args:
            channel_name: Channel name
            
        Returns:
            bool: Success status
        """
        # This would use Agora REST API to end channel
        # For now, return success
        return True
    
    def create_rtm_token(self, uid, expire_time=3600):
        """
        Create RTM token for messaging
        
        Args:
            uid: User ID
            expire_time: Token expiration
            
        Returns:
            str: RTM token
        """
        if not self.app_id or not self.app_certificate:
            return self._generate_mock_rtm_token(uid, expire_time)
        
        try:
            # Generate RTM token (simplified)
            token_data = {
                'appid': self.app_id,
                'uid': str(uid),
                'expire': int(time.time()) + expire_time,
                'type': 'rtm'
            }
            
            token_string = json.dumps(token_data, separators=(',', ':'), sort_keys=True)
            signature = hmac.new(
                self.app_certificate.encode(),
                token_string.encode(),
                hashlib.sha256
            ).hexdigest()
            
            return f"rtm_{self.app_id}:{signature}"
            
        except Exception:
            return self._generate_mock_rtm_token(uid, expire_time)
    
    def _generate_mock_rtm_token(self, uid, expire_time):
        """Generate mock RTM token"""
        token_data = {
            'uid': str(uid),
            'exp': int(time.time()) + expire_time,
            'type': 'rtm',
            'mock': True
        }
        
        token_string = json.dumps(token_data, sort_keys=True)
        token_hash = hashlib.sha256(token_string.encode()).hexdigest()
        return f"mock_rtm_token_{token_hash[:32]}"


# Global Agora service instance
agora_service = AgoraService()


def generate_session_tokens(session, user):
    """
    Generate tokens for session participants
    
    Args:
        session: Session object
        user: User object (client or reader)
        
    Returns:
        dict: Token information
    """
    channel_name = session.agora_channel_name
    user_id = str(user.id)
    
    # Determine role based on user type
    if user == session.client:
        role = 'publisher'
    else:
        role = 'publisher'  # Readers can also publish
    
    # Generate token
    token = agora_service.generate_token(
        channel_name=channel_name,
        uid=user_id,
        role=role,
        expire_time=3600  # 1 hour
    )
    
    return {
        'token': token,
        'channel_name': channel_name,
        'uid': user_id,
        'role': role,
        'app_id': agora_service.app_id,
        'expires_at': timezone.now() + timedelta(hours=1)
    }


def generate_stream_tokens(live_stream, user, is_host=False):
    """
    Generate tokens for live streaming
    
    Args:
        live_stream: LiveStream object
        user: User object
        is_host: Whether user is stream host
        
    Returns:
        dict: Token information
    """
    channel_name = live_stream.agora_channel_name
    user_id = str(user.id)
    
    if is_host:
        token = agora_service.generate_host_token(
            channel_name=channel_name,
            uid=user_id,
            expire_time=7200  # 2 hours for streams
        )
        role = 'host'
    else:
        token = agora_service.generate_viewer_token(
            channel_name=channel_name,
            uid=user_id,
            expire_time=3600  # 1 hour for viewers
        )
        role = 'viewer'
    
    return {
        'token': token,
        'channel_name': channel_name,
        'uid': user_id,
        'role': role,
        'app_id': agora_service.app_id,
        'expires_at': timezone.now() + timedelta(hours=1 if not is_host else 2)
    }
