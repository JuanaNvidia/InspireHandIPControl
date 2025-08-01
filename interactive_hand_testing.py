#!/usr/bin/env python3
"""
Interactive Hand Testing Script
Provides an interactive interface for smooth movement control with position monitoring.
"""

from hand_testing import HandTester
import time
import numpy as np
from collections import deque
import threading

# ROS 2 imports
try:
    import rclpy
    from rclpy.node import Node
    from std_msgs.msg import Float64MultiArray
    ROS_AVAILABLE = True
    print("[INFO]: ROS 2 support enabled")
except ImportError:
    print("[WARNING]: ROS 2 not available. Install ROS 2 and rclpy to enable ROS functionality.")
    ROS_AVAILABLE = False


def print_help():
    """Print help information."""
    print("\nHand Testing Commands:")
    print("  read                    - Read current positions")
    print("  move <dof> <position>   - Smooth move single DOF")
    print("  moveall <pos1> <pos2>...- Smooth move all 6 positions")
    print("  tune <dof>              - Sweep joint back and forth (0-1000)")
    print("  tune stop               - Stop tuning")
    print("  freq <frequency>        - Set movement frequency (Hz)")
    print("  inc <increment>         - Set increment size (degrees)")
    print("  monitor start           - Start position monitoring")
    print("  monitor stop            - Stop position monitoring")
    print("  print start             - Start continuous position printing")
    print("  print stop              - Stop continuous position printing")
    print("  history                 - Show position history")
    print("  clear                   - Clear position history")
    print("  ros start               - Start ROS publishing")
    print("  ros stop                - Stop ROS publishing")
    print("  publish                 - Publish current positions to ROS once")
    print("  demo                    - Run smooth movement demo")
    print("  config                  - Show current configuration")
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
    print("\nROS Publishing:")
    print("  When ROS publishing is active, joint positions are published to /real_hand_joints")
    print("  Continuous printing also publishes to ROS when ROS publishing is active")


def print_config(tester, ros_publisher=None, print_thread=None):
    """Print current configuration."""
    print("\nCurrent Configuration:")
    print(f"  Movement frequency: {tester.movement_frequency} Hz")
    print(f"  Increment size: {tester.increment_size} degrees")
    print(f"  Monitoring active: {tester.monitoring_active}")
    print(f"  Position history entries: {len(tester.position_history)}")
    if ros_publisher:
        ros_status = "Enabled" if ros_publisher.ros_enabled else "Disabled"
        print(f"  ROS publishing: {ros_status}")
        if ros_publisher.publishing_active:
            print("  → Publishing joint positions to /real_hand_joints")
    if print_thread:
        print(f"  Continuous printing active: {print_thread.is_alive()}")


class ContinuousPrinter:
    """Continuous position printer that runs in background."""
    
    def __init__(self, tester, frequency=10.0, ros_publisher=None):
        self.tester = tester
        self.frequency = frequency
        self.ros_publisher = ros_publisher
        self.print_thread = None
        self._stop_printing = threading.Event()
        self.finger_names = ["Little", "Ring", "Middle", "Index", "Thumb Bend", "Thumb Rotate"]
    
    def set_frequency(self, frequency):
        """Set the printing frequency."""
        self.frequency = frequency
        print(f"Continuous printing frequency set to {frequency} Hz")
    
    def start_printing(self):
        """Start continuous position printing."""
        if self.print_thread and self.print_thread.is_alive():
            print("Continuous printing already active")
            return
        
        self._stop_printing.clear()
        self.print_thread = threading.Thread(target=self._printing_loop, daemon=True)
        self.print_thread.start()
        print(f"Continuous position printing started at {self.frequency} Hz")
    
    def stop_printing(self):
        """Stop continuous position printing."""
        self._stop_printing.set()
        if self.print_thread:
            self.print_thread.join(timeout=2.0)
        print("Continuous position printing stopped")
    
    def _printing_loop(self):
        """Internal printing loop."""
        sleep_time = 1.0 / self.frequency
        
        while not self._stop_printing.is_set():
            try:
                positions = self.tester.get_current_positions()
                if positions:
                    timestamp = time.strftime('%H:%M:%S.%f')[:-3]  # Include milliseconds
                    print(f"\r[{timestamp}] ", end="")
                    for i, (name, pos) in enumerate(zip(self.finger_names, positions)):
                        print(f"{name}:{pos:4} ", end="")
                    print("", end="", flush=True)
                    
                    # Publish to ROS if active
                    if self.ros_publisher and self.ros_publisher.publishing_active:
                        self.ros_publisher.publish_joint_positions(positions)
                else:
                    print(f"\r[{time.strftime('%H:%M:%S')}] Failed to read positions", end="", flush=True)
                
                time.sleep(sleep_time)
                
            except Exception as e:
                print(f"\r[{time.strftime('%H:%M:%S')}] Error: {e}", end="", flush=True)
                time.sleep(1.0)


class JointTuner:
    """Joint tuning sweeper that runs in background."""
    
    def __init__(self, tester, ros_publisher=None, movement_callback=None):
        self.tester = tester
        self.ros_publisher = ros_publisher
        self.movement_callback = movement_callback
        self.tune_thread = None
        self._stop_tuning = threading.Event()
        self.finger_names = ["Little", "Ring", "Middle", "Index", "Thumb Bend", "Thumb Rotate"]
    
    def start_tuning(self, dof):
        """Start tuning a specific DOF."""
        if dof < 0 or dof > 5:
            print(f"Invalid DOF: {dof}. Must be 0-5")
            return False
        
        if self.tune_thread and self.tune_thread.is_alive():
            print("Tuning already active. Stop current tuning first.")
            return False
        
        self._stop_tuning.clear()
        self.tune_thread = threading.Thread(target=self._tuning_loop, args=(dof,), daemon=True)
        self.tune_thread.start()
        
        finger_name = self.finger_names[dof]
        print(f"Started tuning {finger_name} (DOF {dof}) - alternating between 0 and 1000")
        return True
    
    def stop_tuning(self):
        """Stop tuning."""
        self._stop_tuning.set()
        if self.tune_thread:
            self.tune_thread.join(timeout=2.0)
        print("Tuning stopped")
    
    def _tuning_loop(self, dof):
        """Internal tuning loop."""
        target_position = 1000  # Start with 1000
        threshold = 50  # Consider "close" if within 50 units
        
        while not self._stop_tuning.is_set():
            try:
                # Get current positions
                current_positions = self.tester.get_current_positions()
                if current_positions:
                    current_position = current_positions[dof]
                    
                    # Check if we're close to the current target
                    if target_position == 1000 and current_position >= 1000 - threshold:
                        # Close to 1000, switch to 0
                        target_position = 0
                        print(f"DOF {dof} close to 1000, switching to 0")
                    elif target_position == 0 and current_position <= 0 + threshold:
                        # Close to 0, switch to 1000
                        target_position = 1000
                        print(f"DOF {dof} close to 0, switching to 1000")
                    
                    # Use smooth_move_single_dof for smooth movement with callback
                    if self.tester.smooth_move_single_dof(dof, target_position, self.movement_callback):
                        pass  # Movement completed successfully
                    else:
                        print(f"Failed to move DOF {dof} to position {target_position}")
                        time.sleep(1.0)
                    
                else:
                    print(f"Failed to read current positions during tuning")
                    time.sleep(1.0)
                    
            except Exception as e:
                print(f"Error during tuning: {e}")
                time.sleep(1.0)


class ROSPublisher:
    """ROS 2 publisher for joint positions."""
    
    def __init__(self, topic_name="/real_hand_joints"):
        self.ros_enabled = ROS_AVAILABLE
        self.node = None
        self.publisher = None
        self.publishing_active = False
        
        if self.ros_enabled:
            try:
                # Initialize ROS 2 if not already initialized
                try:
                    rclpy.init()
                except Exception:
                    pass  # Already initialized
                
                # Create node
                self.node = rclpy.create_node('interactive_hand_testing', parameter_overrides=[])
                
                # Create publisher for joint positions
                self.publisher = self.node.create_publisher(Float64MultiArray, topic_name, 10)
                
                print(f"[INFO]: ROS 2 publisher initialized on topic: {topic_name}")
                
            except Exception as e:
                print(f"[ERROR]: Failed to initialize ROS 2: {e}")
                self.ros_enabled = False
        else:
            print("[WARNING]: ROS 2 publisher disabled")
    
    def publish_joint_positions(self, positions):
        """Publish joint positions to ROS topic."""
        if not self.ros_enabled or not self.publisher or not self.publishing_active:
            return
            
        try:
            # Create message with joint positions
            joint_msg = Float64MultiArray()
            
            # Ensure we have exactly 6 values (hand positions are already in 0-1000 range)
            joint_data = []
            for i in range(6):
                if i < len(positions):
                    joint_data.append(float(positions[i]))
                else:
                    joint_data.append(500.0)  # Default center position
            
            joint_msg.data = joint_data
            
            # Publish positions
            self.publisher.publish(joint_msg)
            
            # Process ROS messages (non-blocking)
            try:
                if self.node:
                    rclpy.spin_once(self.node, timeout_sec=0.0)
            except Exception:
                pass  # Ignore spin errors
                
        except Exception as e:
            print(f"[ERROR]: Failed to publish joint positions: {e}")
    
    def start_publishing(self):
        """Start publishing joint positions to ROS."""
        if not self.ros_enabled:
            print("ROS not available")
            return
        
        if self.publishing_active:
            print("ROS publishing already active")
            return
        
        self.publishing_active = True
        print("ROS publishing started - joint positions will be published to /real_hand_joints")
    
    def stop_publishing(self):
        """Stop publishing joint positions to ROS."""
        if not self.publishing_active:
            print("ROS publishing not active")
            return
        
        self.publishing_active = False
        print("ROS publishing stopped")
    
    def cleanup(self):
        """Cleanup ROS 2 resources."""
        if self.ros_enabled and self.node:
            try:
                self.node.destroy_node()
                rclpy.shutdown()
            except Exception as e:
                print(f"[ERROR]: Failed to cleanup ROS 2 resources: {e}")


def main():
    """Main interactive loop."""
    print("Interactive Hand Testing")
    print("=" * 40)
    
    # Create ROS publisher for joint positions
    ros_publisher = ROSPublisher(topic_name="/real_hand_joints")
    
    # Create hand tester, plotter, continuous printer, and joint tuner
    tester = HandTester()
    printer = ContinuousPrinter(tester, frequency=10.0, ros_publisher=ros_publisher)  # 10 Hz default
    
    def movement_callback(positions):
        """Callback function for movement progress."""
        print(f"  → {positions}")
        # Publish to ROS if active
        if ros_publisher.publishing_active:
            ros_publisher.publish_joint_positions(positions)
    
    tuner = JointTuner(tester, ros_publisher, movement_callback)
    
    try:
        # Connect to robot hand
        if not tester.connect():
            print("Failed to connect to robot hand. Exiting.")
            return
        
        print_config(tester, ros_publisher, printer.print_thread)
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
                    tester.print_current_positions()
                elif cmd == "move":
                    if len(command) != 3:
                        print("Usage: move <dof> <position>")
                        continue
                    try:
                        dof = int(command[1])
                        position = int(command[2])
                        print(f"Moving DOF {dof} to position {position}...")
                        if tester.smooth_move_single_dof(dof, position, movement_callback):
                            print("Movement completed")
                    except ValueError:
                        print("Invalid DOF or position value")
                elif cmd == "moveall":
                    if len(command) != 7:
                        print("Usage: moveall <pos1> <pos2> <pos3> <pos4> <pos5> <pos6>")
                        continue
                    try:
                        positions = [int(x) for x in command[1:]]
                        print(f"Moving all DOF to positions {positions}...")
                        if tester.smooth_move_to_positions(positions, movement_callback):
                            print("Movement completed")
                    except ValueError:
                        print("Invalid position values")
                elif cmd == "tune":
                    if len(command) != 2:
                        print("Usage: tune <dof>")
                        print("       tune stop")
                        continue
                    subcmd = command[1]
                    if subcmd == "stop":
                        tuner.stop_tuning()
                    else:
                        try:
                            dof = int(subcmd)
                            tuner.start_tuning(dof)
                        except ValueError:
                            print("Invalid DOF value. Use 0-5 or 'stop'")
                elif cmd == "freq":
                    if len(command) != 2:
                        print("Usage: freq <frequency>")
                        continue
                    try:
                        frequency = float(command[1])
                        tester.set_movement_frequency(frequency)
                    except ValueError:
                        print("Invalid frequency value")
                elif cmd == "inc":
                    if len(command) != 2:
                        print("Usage: inc <increment>")
                        continue
                    try:
                        increment = int(command[1])
                        tester.set_increment_size(increment)
                    except ValueError:
                        print("Invalid increment value")
                elif cmd == "monitor":
                    if len(command) != 2:
                        print("Usage: monitor <start|stop>")
                        continue
                    subcmd = command[1]
                    if subcmd == "start":
                        tester.start_position_monitoring()
                    elif subcmd == "stop":
                        tester.stop_position_monitoring()
                    else:
                        print("Usage: monitor <start|stop>")
                elif cmd == "print":
                    if len(command) != 2:
                        print("Usage: print <start|stop>")
                        continue
                    subcmd = command[1]
                    if subcmd == "start":
                        printer.start_printing()
                    elif subcmd == "stop":
                        printer.stop_printing()
                    else:
                        print("Usage: print <start|stop>")
                elif cmd == "history":
                    tester.print_position_history(100)
                elif cmd == "clear":
                    tester.clear_position_history()
                elif cmd == "ros":
                    if len(command) != 2:
                        print("Usage: ros <start|stop>")
                        continue
                    subcmd = command[1]
                    if subcmd == "start":
                        ros_publisher.start_publishing()
                    elif subcmd == "stop":
                        ros_publisher.stop_publishing()
                    else:
                        print("Usage: ros <start|stop>")
                elif cmd == "publish":
                    positions = tester.get_current_positions()
                    print(f"Publishing current positions: {positions}")
                    ros_publisher.publish_joint_positions(positions)
                elif cmd == "demo":
                    tester.demo_smooth_movement()
                elif cmd == "config":
                    print_config(tester, ros_publisher, printer.print_thread)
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
        printer.stop_printing()
        tuner.stop_tuning()
        tester.disconnect()
        ros_publisher.cleanup()
        print("Disconnected from robot hand")


if __name__ == "__main__":
    main() 