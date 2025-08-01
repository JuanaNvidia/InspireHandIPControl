#!/usr/bin/env python3
"""
Robot Hand Controller
Communicates with a dexterous robot hand using UDP protocol.
Supports reading and writing position values for all 6 degrees of freedom.
"""

import socket
import time
import struct
from typing import List, Tuple, Optional
import threading
import numpy as np


class RobotHandController:
    """Controller for communicating with a dexterous robot hand via UDP."""
    
    # Protocol constants
    PACKET_HEADER_1 = 0xEB
    PACKET_HEADER_2 = 0x90
    READ_FLAG = 0x11
    WRITE_FLAG = 0x12
    
    # Register addresses
    ANGLE_SET_START = 0x05CE  # 1486 - Set angle register start address
    ANGLE_ACT_START = 0x060A  # 1546 - Actual angle register start address
    REGISTER_LENGTH = 0x0C    # 12 bytes for 6 DOF (2 bytes each)
    
    def __init__(self, host: str = "192.168.137.39", port: int = 2333, hand_id: int = 1):
        """
        Initialize the robot hand controller.
        
        Args:
            host: IP address of the robot hand
            port: UDP port number
            hand_id: ID of the dexterous hand
        """
        self.host = host
        self.port = port
        self.hand_id = hand_id
        self.socket = None
        self._lock = threading.Lock()
        
    def connect(self) -> bool:
        """Establish UDP connection to the robot hand and verify communication."""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.bind(('0.0.0.0', 0))  # Bind to any available port
            self.socket.settimeout(2.0)  # 2 second timeout
            
            # Test the connection by attempting to read current positions
            print(f"Attempting to connect to robot hand at {self.host}:{self.port}...")
            
            # Try to read positions to verify communication
            test_positions = self.read_positions()
            if test_positions is not None:
                print(f"Connected to robot hand at {self.host}:{self.port}")
                print(f"Current positions: {test_positions}")
                return True
            else:
                print(f"Failed to communicate with robot hand at {self.host}:{self.port}")
                print("Check if the robot hand is powered on and the IP address is correct")
                self.socket.close()
                self.socket = None
                return False
                
        except Exception as e:
            print(f"Failed to connect: {e}")
            if self.socket:
                self.socket.close()
                self.socket = None
            return False
    
    def disconnect(self):
        """Close the UDP connection."""
        if self.socket:
            self.socket.close()
            self.socket = None
            print("Disconnected from robot hand")
    
    def _calculate_checksum(self, data: bytearray) -> int:
        """Calculate checksum for the data packet."""
        return sum(data[2:]) & 0xFF
    
    def _create_read_packet(self, address: int, length: int) -> bytearray:
        """Create a read register packet."""
        packet = bytearray()
        packet.append(self.PACKET_HEADER_1)
        packet.append(self.PACKET_HEADER_2)
        packet.append(self.hand_id)
        packet.append(0x04)  # Frame data length
        packet.append(self.READ_FLAG)
        packet.append(address & 0xFF)  # Address_L
        packet.append((address >> 8) & 0xFF)  # Address_H
        packet.append(length)
        packet.append(self._calculate_checksum(packet))
        return packet
    
    def _create_write_packet(self, address: int, data: List[int]) -> bytearray:
        """Create a write register packet."""
        packet = bytearray()
        packet.append(self.PACKET_HEADER_1)
        packet.append(self.PACKET_HEADER_2)
        packet.append(self.hand_id)
        packet.append(len(data) * 2 + 3)  # Frame data length
        packet.append(self.WRITE_FLAG)
        packet.append(address & 0xFF)  # Address_L
        packet.append((address >> 8) & 0xFF)  # Address_H
        
        # Add data bytes (little-endian format)
        for value in data:
            packet.append(value & 0xFF)  # Low byte
            packet.append((value >> 8) & 0xFF)  # High byte
        
        packet.append(self._calculate_checksum(packet))
        return packet
    
    def _send_packet(self, packet: bytearray) -> bool:
        """Send a packet to the robot hand."""
        try:
            with self._lock:
                self.socket.sendto(packet, (self.host, self.port))
            return True
        except Exception as e:
            print(f"Failed to send packet: {e}")
            return False
    
    def _receive_response(self) -> Optional[Tuple[bytes, Tuple[str, int]]]:
        """Receive response from the robot hand."""
        try:
            with self._lock:
                data, addr = self.socket.recvfrom(1024)
            return data, addr
        except socket.timeout:
            print("Timeout waiting for response")
            return None
        except Exception as e:
            print(f"Failed to receive response: {e}")
            return None
    
    def read_positions(self) -> Optional[List[int]]:
        """
        Read current position values for all 6 degrees of freedom.
        
        Returns:
            List of 6 position values (0-1000) or None if failed
        """
        if not self.socket:
            print("Not connected to robot hand")
            return None
        
        # Create read packet for actual angles
        packet = self._create_read_packet(self.ANGLE_ACT_START, self.REGISTER_LENGTH)
        
        # Send packet
        if not self._send_packet(packet):
            return None
        
        # Receive response
        response = self._receive_response()
        if not response:
            return None
        
        data, addr = response
        
        # Parse response (skip header and extract 6 position values)
        if len(data) < 19:  # Minimum expected length
            print(f"Invalid response length: {len(data)}")
            return None
        
        # Extract position values (little-endian format)
        positions = []
        for i in range(6):
            offset = 7 + i * 2
            if offset + 1 < len(data):
                value = data[offset] | (data[offset + 1] << 8)
                positions.append(value)
            else:
                print(f"Invalid data format at position {i}")
                return None
        
        return positions
    
    def set_positions(self, positions: List[int]) -> bool:
        """
        Set position values for all 6 degrees of freedom.
        
        Args:
            positions: List of 6 position values (0-1000, or -1 for no change)
        
        Returns:
            True if successful, False otherwise
        """
        if not self.socket:
            print("Not connected to robot hand")
            return False
        
        if len(positions) != 6:
            print("Must provide exactly 6 position values")
            return False
        
        # Validate position values
        for i, pos in enumerate(positions):
            if pos != -1 and (pos < 0 or pos > 1000):
                print(f"Invalid position value {pos} for DOF {i}. Must be -1 or 0-1000")
                return False
        
        # Create write packet for set angles
        packet = self._create_write_packet(self.ANGLE_SET_START, positions)
        
        # Send packet
        if not self._send_packet(packet):
            return False
        
        # Receive response
        response = self._receive_response()
        if not response:
            return False
        
        data, addr = response
        
        # Check if write was successful
        if len(data) >= 9 and data[7] == 1:
            print("Position values set successfully")
            return True
        else:
            print("Failed to set position values")
            return False
    
    def set_single_position(self, dof: int, position: int) -> bool:
        """
        Set position for a single degree of freedom.
        
        Args:
            dof: Degree of freedom (0-5)
            position: Position value (0-1000, or -1 for no change)
        
        Returns:
            True if successful, False otherwise
        """
        if dof < 0 or dof > 5:
            print("DOF must be between 0 and 5")
            return False
        
        # Read current positions
        current_positions = self.read_positions()
        if current_positions is None:
            return False
        
        # Update the specified DOF
        current_positions[dof] = position
        
        # Set all positions
        return self.set_positions(current_positions)
    
    def get_finger_names(self) -> List[str]:
        """Get names of the fingers/DOF."""
        return ["Little Finger", "Ring Finger", "Middle Finger", 
                "Index Finger", "Thumb Bend", "Thumb Rotate"]
    
    def print_positions(self, positions: List[int]):
        """Print position values in a readable format."""
        finger_names = self.get_finger_names()
        print("\nCurrent Hand Positions:")
        print("-" * 40)
        for i, (name, pos) in enumerate(zip(finger_names, positions)):
            print(f"{name:12}: {pos:4}")
        print("-" * 40)
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


def main():
    """Example usage of the RobotHandController."""
    
    # Create controller instance
    controller = RobotHandController()
    
    try:
        # Connect to the robot hand
        if not controller.connect():
            return
        
        print("Robot Hand Controller Demo")
        print("=" * 50)
        
        # Read current positions
        print("\n1. Reading current positions...")
        positions = controller.read_positions()
        if positions:
            controller.print_positions(positions)
        
        # Set all positions to a test pattern
        print("\n2. Setting test positions...")
        test_positions = [500, 500, 500, 500, 500, 500]
        if controller.set_positions(test_positions):
            time.sleep(1)  # Wait for movement
            
            # Read positions again to confirm
            print("\n3. Reading positions after setting...")
            new_positions = controller.read_positions()
            if new_positions:
                controller.print_positions(new_positions)
        
        # Set individual finger positions
        print("\n4. Setting individual finger positions...")
        controller.set_single_position(0, 300)  # Little finger
        controller.set_single_position(1, 700)  # Ring finger
        controller.set_single_position(2, -1)   # Middle finger (no change)
        
        time.sleep(1)
        
        # Read final positions
        print("\n5. Final positions...")
        final_positions = controller.read_positions()
        if final_positions:
            controller.print_positions(final_positions)
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        controller.disconnect()


if __name__ == "__main__":
    main() 