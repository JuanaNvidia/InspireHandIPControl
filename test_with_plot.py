#!/usr/bin/env python3
"""
Test with Plot
Simple script to test robot hand with real-time plotting.
"""

from hand_testing import HandTester
from hand_plotter import HandPlotter
import time


def main():
    """Main function for testing with plotting."""
    print("Robot Hand Test with Real-time Plotting")
    print("=" * 50)
    
    # Create hand tester and plotter
    tester = HandTester()
    plotter = HandPlotter()
    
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
        
        # Start plotting
        print("\nStarting real-time plotting...")
        plotter.start_plotting()
        
        # Start monitoring with plot updates
        tester.start_position_monitoring()
        
        # Override monitoring loop to update plot
        original_loop = tester._monitoring_loop
        
        def enhanced_monitoring_loop():
            while not tester._stop_monitoring.is_set():
                try:
                    positions = tester.get_current_positions()
                    if positions:
                        timestamp = time.time()
                        plotter.add_data_point(timestamp, positions)
                        
                        if tester.position_history is not None:
                            tester.position_history.append({
                                'timestamp': timestamp,
                                'positions': positions.copy()
                            })
                    
                    time.sleep(0.1)  # 10 Hz monitoring rate
                    
                except Exception as e:
                    print(f"Error in monitoring loop: {e}")
                    time.sleep(0.5)
        
        tester._monitoring_loop = enhanced_monitoring_loop
        
        print("Plotting and monitoring started!")
        print("Press Enter to start movement demo, or Ctrl+C to exit...")
        input()
        
        # Run movement demo
        print("\nRunning movement demo with plotting...")
        
        # Demo 1: Move all fingers to different positions
        print("\n1. Moving all fingers to different positions...")
        target_positions = [200, 400, 600, 300, 500, 100]
        
        def movement_callback(positions):
            print(f"  Current: {positions}")
        
        tester.smooth_move_to_positions(target_positions, movement_callback)
        time.sleep(2)
        
        # Demo 2: Move individual fingers
        print("\n2. Moving individual fingers...")
        tester.smooth_move_single_dof(0, 800)  # Little finger
        time.sleep(1)
        tester.smooth_move_single_dof(1, 100)  # Ring finger
        time.sleep(1)
        tester.smooth_move_single_dof(2, 900)  # Middle finger
        time.sleep(1)
        
        # Demo 3: Return to neutral positions
        print("\n3. Returning to neutral positions...")
        neutral_positions = [500, 500, 500, 500, 500, 500]
        tester.smooth_move_to_positions(neutral_positions)
        time.sleep(2)
        
        # Save the plot
        print("\n4. Saving plot...")
        filename = f"hand_test_{int(time.time())}.png"
        plotter.save_plot(filename)
        
        print(f"\nDemo completed! Plot saved as {filename}")
        print("Press Enter to exit...")
        input()
        
    except KeyboardInterrupt:
        print("\nInterrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        plotter.stop_plotting()
        tester.disconnect()
        print("Disconnected from robot hand")


if __name__ == "__main__":
    main() 