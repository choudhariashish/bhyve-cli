"""
Bhyve API Client for controlling Orbit Bhyve water control devices.

This module provides a Python interface to interact with Bhyve smart irrigation systems.
"""

import requests
import json
import websocket
import threading
import time
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta


class BhyveClient:
    """Client for interacting with the Orbit Bhyve API."""
    
    BASE_URL = "https://api.orbitbhyve.com/v1"
    
    def __init__(self, email: Optional[str] = None, password: Optional[str] = None):
        """
        Initialize the Bhyve client.
        
        Args:
            email: Bhyve account email
            password: Bhyve account password
        """
        self.email = email
        self.password = password
        self.token = None
        self.user_id = None
        self.ws = None
        self.ws_connected = False
        self.ws_thread = None
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'orbit-api-key': 'null'  # Required header for API
        })
    
    def login(self, email: Optional[str] = None, password: Optional[str] = None) -> Dict[str, Any]:
        """
        Authenticate with the Bhyve API.
        
        Args:
            email: Bhyve account email (optional if provided in __init__)
            password: Bhyve account password (optional if provided in __init__)
            
        Returns:
            Dictionary containing user information and session token
            
        Raises:
            Exception: If authentication fails
        """
        email = email or self.email
        password = password or self.password
        
        if not email or not password:
            raise ValueError("Email and password are required for authentication")
        
        url = f"{self.BASE_URL}/session"
        payload = {
            "session": {
                "email": email,
                "password": password
            }
        }
        
        response = self.session.post(url, json=payload)
        
        if response.status_code == 200:
            data = response.json()
            self.token = data.get('orbit_session_token')
            self.user_id = data.get('user_id')
            
            # Update session headers with auth token
            self.session.headers.update({
                'orbit-session-token': self.token
            })
            
            print(f"✓ Successfully authenticated as {email}")
            return data
        else:
            raise Exception(f"Authentication failed: {response.status_code} - {response.text}")
    
    def get_devices(self) -> List[Dict[str, Any]]:
        """
        Get all devices associated with the account.
        
        Returns:
            List of device dictionaries
            
        Raises:
            Exception: If not authenticated or request fails
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        url = f"{self.BASE_URL}/devices"
        response = self.session.get(url)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Failed to get devices: {response.status_code} - {response.text}")
    
    def get_device_details(self, device_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific device.
        
        Args:
            device_id: The device ID
            
        Returns:
            Dictionary containing device details
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        url = f"{self.BASE_URL}/devices/{device_id}"
        response = self.session.get(url)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Failed to get device details: {response.status_code} - {response.text}")
    
    def _connect_websocket(self, device_id: str) -> None:
        """Connect to the Bhyve WebSocket for real-time control."""
        if self.ws_connected and self.ws:
            return
        
        def on_message(ws, message):
            # Handle incoming WebSocket messages
            pass
        
        def on_error(ws, error):
            print(f"WebSocket error: {error}")
        
        def on_close(ws, close_status_code, close_msg):
            self.ws_connected = False
        
        def on_open(ws):
            # Send connection event
            auth_message = {
                "event": "app_connection",
                "orbit_session_token": self.token,
                "subscribe_device_id": device_id
            }
            ws.send(json.dumps(auth_message))
            self.ws_connected = True
        
        ws_url = f"{self.BASE_URL.replace('https', 'wss')}/events"
        self.ws = websocket.WebSocketApp(
            ws_url,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
            on_open=on_open
        )
        
        # Run WebSocket in a separate thread
        self.ws_thread = threading.Thread(target=self.ws.run_forever)
        self.ws_thread.daemon = True
        self.ws_thread.start()
        
        # Wait for connection
        timeout = 5
        start_time = time.time()
        while not self.ws_connected and (time.time() - start_time) < timeout:
            time.sleep(0.1)
        
        if not self.ws_connected:
            raise Exception("Failed to connect to WebSocket")
    
    def start_watering(self, device_id: str, zone: int, duration_minutes: int) -> Dict[str, Any]:
        """
        Start watering a specific zone.
        
        Args:
            device_id: The device ID
            zone: Zone number to water (1-based index)
            duration_minutes: Duration in minutes
            
        Returns:
            Dictionary containing the response
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        # Connect to WebSocket
        self._connect_websocket(device_id)
        
        # Send change_mode event to start watering
        message = {
            "event": "change_mode",
            "mode": "manual",
            "device_id": device_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "stations": [
                {
                    "station": zone,
                    "run_time": duration_minutes
                }
            ]
        }
        
        if self.ws and self.ws_connected:
            self.ws.send(json.dumps(message))
            print(f"✓ Started watering zone {zone} for {duration_minutes} minutes")
            return {"status": "success", "message": "Watering started"}
        else:
            raise Exception("WebSocket not connected")
    
    def stop_watering(self, device_id: str, zone: Optional[int] = None) -> Dict[str, Any]:
        """
        Stop watering a specific zone or all zones.
        
        Args:
            device_id: The device ID
            zone: Zone number to stop (optional, stops all if not specified)
            
        Returns:
            Dictionary containing the response
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        # Connect to WebSocket
        self._connect_websocket(device_id)
        
        # Send change_mode event to stop watering (empty stations array)
        message = {
            "event": "change_mode",
            "mode": "manual",
            "device_id": device_id,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "stations": []
        }
        
        if self.ws and self.ws_connected:
            self.ws.send(json.dumps(message))
            if zone:
                print(f"✓ Stopped watering zone {zone}")
            else:
                print(f"✓ Stopped all watering")
            return {"status": "success", "message": "Watering stopped"}
        else:
            raise Exception("WebSocket not connected")
    
    def get_zone_status(self, device_id: str) -> List[Dict[str, Any]]:
        """
        Get the status of all zones for a device.
        
        Args:
            device_id: The device ID
            
        Returns:
            List of zone status dictionaries
        """
        device_details = self.get_device_details(device_id)
        zones = device_details.get('zones', [])
        return zones
    
    def get_watering_history(self, device_id: str) -> List[Dict[str, Any]]:
        """
        Get watering history for a device.
        
        Args:
            device_id: The device ID
            
        Returns:
            List of watering history events
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        url = f"{self.BASE_URL}/watering_history/{device_id}"
        response = self.session.get(url)
        
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Failed to get watering history: {response.status_code} - {response.text}")
    
    def get_programs(self, device_id: str) -> List[Dict[str, Any]]:
        """
        Get watering programs for a device.
        
        Args:
            device_id: The device ID
            
        Returns:
            List of program dictionaries
        """
        device_details = self.get_device_details(device_id)
        programs = device_details.get('programs', [])
        return programs
    
    def enable_program(self, device_id: str, program_id: str) -> Dict[str, Any]:
        """
        Enable a watering program.
        
        Args:
            device_id: The device ID
            program_id: The program ID
            
        Returns:
            Dictionary containing the response
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        url = f"{self.BASE_URL}/devices/{device_id}/programs/{program_id}/enable"
        response = self.session.post(url)
        
        if response.status_code in [200, 201]:
            print(f"✓ Enabled program {program_id}")
            return response.json() if response.text else {"status": "success"}
        else:
            raise Exception(f"Failed to enable program: {response.status_code} - {response.text}")
    
    def disable_program(self, device_id: str, program_id: str) -> Dict[str, Any]:
        """
        Disable a watering program.
        
        Args:
            device_id: The device ID
            program_id: The program ID
            
        Returns:
            Dictionary containing the response
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        url = f"{self.BASE_URL}/devices/{device_id}/programs/{program_id}/disable"
        response = self.session.post(url)
        
        if response.status_code in [200, 201]:
            print(f"✓ Disabled program {program_id}")
            return response.json() if response.text else {"status": "success"}
        else:
            raise Exception(f"Failed to disable program: {response.status_code} - {response.text}")
    
    def set_rain_delay(self, device_id: str, hours: int) -> Dict[str, Any]:
        """
        Set a rain delay for the device.
        
        Args:
            device_id: The device ID
            hours: Number of hours to delay (0 to cancel)
            
        Returns:
            Dictionary containing the response
        """
        if not self.token:
            raise Exception("Not authenticated. Please call login() first.")
        
        url = f"{self.BASE_URL}/devices/{device_id}/rain_delay"
        payload = {
            "delay": hours
        }
        
        response = self.session.post(url, json=payload)
        
        if response.status_code in [200, 201]:
            if hours > 0:
                print(f"✓ Set rain delay for {hours} hours")
            else:
                print(f"✓ Cancelled rain delay")
            return response.json() if response.text else {"status": "success"}
        else:
            raise Exception(f"Failed to set rain delay: {response.status_code} - {response.text}")
    
    def logout(self) -> None:
        """Logout and clear session."""
        # Close WebSocket connection
        if self.ws:
            try:
                self.ws.close()
            except:
                pass
            self.ws = None
            self.ws_connected = False
        
        if self.token:
            try:
                url = f"{self.BASE_URL}/session"
                self.session.delete(url)
            except:
                pass
        
        self.token = None
        self.user_id = None
        self.session.headers.pop('orbit-session-token', None)
        print("✓ Logged out successfully")
