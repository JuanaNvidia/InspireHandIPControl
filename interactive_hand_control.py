#!/usr/bin/env python3
"""
Interactive Robot Hand Controller
Provides a command-line interface for controlling the robot hand.
"""

from robot_hand_controller import RobotHandController
import time


def print_help():
    """Print help information."""
    print("\nRobot Hand Control Commands:")
    print("  read                    - Read current positions")
    print("  set <dof> <position>    - Set single DOF position (0-5, 0-1000 or -1)")
    print("  setall <pos1> <pos2>... - Set all 6 positions")
    print("  demo                    - Run demo sequence")
    print("  help                    - Show this help")
    print("  quit                    - Exit program")
    print("\nDOF mapping:")
    print("  0: Little Finger")
    print("  1: Ring Finger") 
    print("  2: Middle Finger")
    print("  3: Index Finger")
    print("  4: Thumb Bend")
    print("  5: Thumb Rotate")
    print("\nPosition values: 0-1000 (or -1 for no change)")


def run_demo(controller):
    """Run a demo sequence."""
    print("\nRunning demo sequence...")
    
    # Read initial positions
    print("1. Reading initial positions...")
    positions = controller.read_positions()
    if positions:
        controller.print_positions(positions)
    
    # Set all fingers to different positions
    print("\n2. Setting fingers to different positions...")
    demo_positions = [200, 400, 600, 300, 500, 100]
    if controller.set_positions(demo_positions):
        time.sleep(2)
        
        # Read positions again
        print("\n3. Reading positions after movement...")
        new_positions = controller.read_positions()
        if new_positions:
            controller.print_positions(new_positions)
    
    # Move individual fingers
    print("\n4. Moving individual fingers...")
    controller.set_single_position(0, 800)  # Little finger
    time.sleep(1)
    controller.set_single_position(1, 100)  # Ring finger
    time.sleep(1)
    controller.set_single_position(2, -1)   # Middle finger (no change)
    time.sleep(1)
    
    # Read final positions
    print("\n5. Final positions...")
    final_positions = controller.read_positions()
    if final_positions:
        controller.print_positions(final_positions)


def main():
    """Main interactive loop."""
    print("Robot Hand Interactive Controller")
    print("=" * 40)
    
    # Create controller
    controller = RobotHandController()
    
    try:
        # Connect to robot hand
        if not controller.connect():
            print("Failed to connect to robot hand. Exiting.")
            return
        
        print_help()
        
        while True:
            try:
                # Get user input
                command = input("\n> ").strip().lower().split()
                
                if not command:
                    continue
                
                cmd = command[0]
                
                if cmd == "quit" or cmd == "exit":
                    break
                elif cmd == "help":
                    print_help()
                elif cmd == "read":
                    positions = controller.read_positions()
                    if positions:
                        controller.print_positions(positions)
                elif cmd == "set":
                    if len(command) != 3:
                        print("Usage: set <dof> <position>")
                        continue
                    try:
                        dof = int(command[1])
                        position = int(command[2])
                        if controller.set_single_position(dof, position):
                            print(f"Set DOF {dof} to position {position}")
                        time.sleep(0.5)  # Wait for movement
                    except ValueError:
                        print("Invalid DOF or position value")
                elif cmd == "setall":
                    if len(command) != 7:
                        print("Usage: setall <pos1> <pos2> <pos3> <pos4> <pos5> <pos6>")
                        continue
                    try:
                        positions = [int(x) for x in command[1:]]
                        if controller.set_positions(positions):
                            print("Set all positions successfully")
                        time.sleep(1)  # Wait for movement
                    except ValueError:
                        print("Invalid position values")
                elif cmd == "demo":
                    run_demo(controller)
                else:
                    print(f"Unknown command: {cmd}")
                    print("Type 'help' for available commands")
                    
            except KeyboardInterrupt:
                print("\nUse 'quit' to exit")
            except Exception as e:
                print(f"Error: {e}")
    
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        controller.disconnect()
        print("Disconnected from robot hand")


if __name__ == "__main__":
    main() 