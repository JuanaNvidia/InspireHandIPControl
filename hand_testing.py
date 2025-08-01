#!/usr/bin/env python3
"""
Hand Testing Script
Provides smooth movement control with continuous position monitoring.
Splits large movements into small increments and reads positions during movement.
"""

from robot_hand_controller import RobotHandController
import time
import threading
from typing import List, Optional, Callable
import numpy as np


class HandTester:
    """Advanced robot hand controller with smooth movement and position monitoring."""
    
    def __init__(self, host: str = "192.168.137.39", port: int = 2333, hand_id: int = 1):
        """
        Initialize the hand tester.
        
        Args:
            host: IP address of the robot hand
            port: UDP port number
            hand_id: ID of the dexterous hand
        """
        self.controller = RobotHandController(host, port, hand_id)
        self.movement_frequency = 10.0  # Hz - movements per second
        self.increment_size = 20  # Maximum angle change per increment
        self.monitoring_active = False
        self.position_history = []
        self.monitoring_thread = None
        self._stop_monitoring = threading.Event()
        
    def connect(self) -> bool:
        """Connect to the robot hand."""
        return self.controller.connect()
    
    def disconnect(self):
        """Disconnect from the robot hand."""
        self.stop_position_monitoring()
        self.controller.disconnect()
    
    def set_movement_frequency(self, frequency: float):
        """
        Set the movement frequency in Hz.
        
        Args:
            frequency: Movements per second (Hz)
        """
        if frequency <= 0:
            raise ValueError("Frequency must be positive")
        self.movement_frequency = frequency
        print(f"Movement frequency set to {frequency} Hz")
    
    def set_increment_size(self, increment: int):
        """
        Set the maximum angle increment per movement step.
        
        Args:
            increment: Maximum angle change per increment
        """
        if increment <= 0:
            raise ValueError("Increment size must be positive")
        self.increment_size = increment
        print(f"Increment size set to {increment} degrees")
    
    def get_current_positions(self) -> Optional[List[int]]:
        """Get current positions from the robot hand."""
        return self.controller.read_positions()
    
    def print_current_positions(self):
        """Print current positions in a readable format."""
        positions = self.get_current_positions()
        if positions:
            self.controller.print_positions(positions)
        else:
            print("Failed to read current positions")
    
    def smooth_move_to_positions(self, target_positions: List[int], 
                                callback: Optional[Callable[[List[int]], None]] = None) -> bool:
        """
        Smoothly move to target positions with continuous position monitoring.
        
        Args:
            target_positions: Target positions for all 6 DOF
            callback: Optional callback function called after each increment
        
        Returns:
            True if movement completed successfully
        """
        if not self.controller.socket:
            print("Not connected to robot hand")
            return False
        
        if len(target_positions) != 6:
            print("Must provide exactly 6 target positions")
            return False
        
        # Get current positions
        current_positions = self.get_current_positions()
        if current_positions is None:
            print("Failed to get current positions")
            return False
        
        print(f"Current positions: {current_positions}")
        print(f"Target positions: {target_positions}")
        
        # Calculate movement distances
        distances = [abs(target - current) for target, current in zip(target_positions, current_positions)]
        max_distance = max(distances)
        
        if max_distance == 0:
            print("Already at target positions")
            return True
        
        # Calculate number of steps needed
        num_steps = max(1, int(np.ceil(max_distance / self.increment_size)))
        step_delay = 1.0 / self.movement_frequency
        
        print(f"Moving in {num_steps} steps with {step_delay:.3f}s delay between steps")
        
        # Start position monitoring if not already active
        if not self.monitoring_active:
            self.start_position_monitoring()
        
        try:
            # Perform smooth movement
            for step in range(num_steps + 1):
                # Calculate intermediate positions
                progress = step / num_steps
                intermediate_positions = []
                
                for i in range(6):
                    current = current_positions[i]
                    target = target_positions[i]
                    
                    if target == -1:  # No change
                        intermediate_positions.append(current)
                    else:
                        # Linear interpolation
                        intermediate = int(current + (target - current) * progress)
                        intermediate_positions.append(intermediate)
                
                # Set positions
                if not self.controller.set_positions(intermediate_positions):
                    print(f"Failed to set positions at step {step}")
                    return False
                
                # Call callback if provided
                if callback:
                    callback(intermediate_positions)
                
                # Wait for next step (except on last step)
                if step < num_steps:
                    time.sleep(step_delay)
            
            print("Movement completed successfully")
            return True
            
        except Exception as e:
            print(f"Error during movement: {e}")
            return False
    
    def smooth_move_single_dof(self, dof: int, target_position: int,
                              callback: Optional[Callable[[List[int]], None]] = None) -> bool:
        """
        Smoothly move a single degree of freedom.
        
        Args:
            dof: Degree of freedom (0-5)
            target_position: Target position
            callback: Optional callback function called after each increment
        
        Returns:
            True if movement completed successfully
        """
        if dof < 0 or dof > 5:
            print("DOF must be between 0 and 5")
            return False
        
        # Get current positions
        current_positions = self.get_current_positions()
        if current_positions is None:
            return False
        
        # Create target positions (keep others unchanged)
        target_positions = current_positions.copy()
        target_positions[dof] = target_position
        
        return self.smooth_move_to_positions(target_positions, callback)
    
    def start_position_monitoring(self, save_history: bool = True):
        """
        Start continuous position monitoring in a separate thread.
        
        Args:
            save_history: Whether to save position history
        """
        if self.monitoring_active:
            print("Position monitoring already active")
            return
        
        self.monitoring_active = True
        self._stop_monitoring.clear()
        self.position_history = [] if save_history else None
        
        self.monitoring_thread = threading.Thread(
            target=self._monitoring_loop,
            daemon=True
        )
        self.monitoring_thread.start()
        print("Position monitoring started")
    
    def stop_position_monitoring(self):
        """Stop position monitoring."""
        if not self.monitoring_active:
            return
        
        self._stop_monitoring.set()
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=2.0)
        
        self.monitoring_active = False
        print("Position monitoring stopped")
    
    def _monitoring_loop(self):
        """Internal monitoring loop."""
        while not self._stop_monitoring.is_set():
            try:
                positions = self.get_current_positions()
                if positions:
                    if self.position_history is not None:
                        self.position_history.append({
                            'timestamp': time.time(),
                            'positions': positions.copy()
                        })
                    
                    # Print current positions (optional)
                    # self.controller.print_positions(positions)
                
                # Sleep for a short time
                time.sleep(0.1)  # 10 Hz monitoring rate
                
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                time.sleep(0.5)
    
    def get_position_history(self) -> List[dict]:
        """Get the position history."""
        return self.position_history.copy()
    
    def clear_position_history(self):
        """Clear the position history."""
        self.position_history.clear()
        print("Position history cleared")
    
    def print_position_history(self, max_entries: int = 100):
        """Print recent position history."""
        if not self.position_history:
            print("No position history available")
            return
        
        print(f"\nRecent Position History (last {min(max_entries, len(self.position_history))} entries):")
        print("-" * 80)
        
        recent_history = self.position_history[-max_entries:]
        for entry in recent_history:
            timestamp = time.strftime('%H:%M:%S', time.localtime(entry['timestamp']))
            positions = entry['positions']
            print(f"{timestamp}: {positions}")
    
    def demo_smooth_movement(self):
        """Run a demo of smooth movement with position monitoring."""
        print("\n=== Smooth Movement Demo ===")
        
        # Start monitoring
        self.start_position_monitoring()
        
        try:
            # Demo 1: Move all fingers to different positions
            print("\n1. Moving all fingers to different positions...")
            target_positions = [200, 400, 600, 300, 500, 100]
            
            def movement_callback(positions):
                print(f"  Current: {positions}")
            
            self.smooth_move_to_positions(target_positions, movement_callback)
            time.sleep(1)
            
            # Demo 2: Move individual fingers
            print("\n2. Moving individual fingers...")
            self.smooth_move_single_dof(0, 800)  # Little finger
            time.sleep(0.5)
            self.smooth_move_single_dof(1, 100)  # Ring finger
            time.sleep(0.5)
            self.smooth_move_single_dof(2, 900)  # Middle finger
            time.sleep(0.5)
            
            # Demo 3: Return to neutral positions
            print("\n3. Returning to neutral positions...")
            neutral_positions = [500, 500, 500, 500, 500, 500]
            self.smooth_move_to_positions(neutral_positions)
            
            # Print final history
            print("\n4. Position history:")
            self.print_position_history(5)
            
        finally:
            self.stop_position_monitoring()
    
    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


def main():
    """Main function for testing the hand tester."""
    print("Hand Testing Script")
    print("=" * 50)
    
    # Create hand tester
    tester = HandTester()
    
    try:
        # Connect to robot hand
        if not tester.connect():
            print("Failed to connect to robot hand. Exiting.")
            return
        
        # Configure movement parameters
        tester.set_movement_frequency(5.0)  # 5 Hz movement frequency
        tester.set_increment_size(20)       # 20 degree increments
        
        print("\nConfiguration:")
        print(f"  Movement frequency: {tester.movement_frequency} Hz")
        print(f"  Increment size: {tester.increment_size} degrees")
        
        # Show current positions
        print("\nCurrent hand positions:")
        tester.print_current_positions()
        
        # Run demo
        tester.demo_smooth_movement()
        
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        tester.disconnect()


if __name__ == "__main__":
    main() 