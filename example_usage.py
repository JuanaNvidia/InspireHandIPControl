#!/usr/bin/env python3
"""
Example usage of the RobotHandController class.
This demonstrates the proper way to communicate with the robot hand.
"""

from robot_hand_controller import RobotHandController
import time

def main():
    """Example usage of the RobotHandController."""
    
    # Create controller instance (uses default IP and port)
    controller = RobotHandController(host="192.168.137.39", port=2333)
    
    try:
        # Connect to the robot hand
        print("Connecting to robot hand...")
        if not controller.connect():
            print("Failed to connect to robot hand")
            return
        
        print("Successfully connected to robot hand!")
        
        # Read current positions
        print("\nReading current positions...")
        positions = controller.read_positions()
        if positions:
            controller.print_positions(positions)
        else:
            print("Failed to read positions")
            return
        
        # Set all fingers to a test pattern
        print("\nSetting test positions...")
        test_positions = [500, 500, 500, 500, 500, 500]  # All fingers to middle position
        if controller.set_positions(test_positions):
            print("Test positions set successfully")
            time.sleep(1)  # Wait for movement
            
            # Read positions again to confirm
            print("\nReading positions after setting...")
            new_positions = controller.read_positions()
            if new_positions:
                controller.print_positions(new_positions)
        
        # Set individual finger positions
        print("\nSetting individual finger positions...")
        controller.set_single_position(0, 300)  # Little finger to 300
        controller.set_single_position(1, 700)  # Ring finger to 700
        controller.set_single_position(2, -1)   # Middle finger (no change)
        
        time.sleep(1)
        
        # Read final positions
        print("\nFinal positions...")
        final_positions = controller.read_positions()
        if final_positions:
            controller.print_positions(final_positions)
        
        # Demonstrate finger names
        print(f"\nFinger names: {controller.get_finger_names()}")
        
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        controller.disconnect()
        print("Disconnected from robot hand")

if __name__ == "__main__":
    main() 