#!/usr/bin/env python3
"""
Hand Plotter
Real-time plotting of robot hand finger angles during monitoring.
"""

import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.widgets import Button
import numpy as np
import threading
import time
from collections import deque
from typing import List, Optional
import tkinter as tk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from hand_testing import HandTester


class HandPlotter:
    """Real-time plotter for robot hand finger angles."""
    
    def __init__(self, max_points: int = 1000, update_interval: int = 100):
        """
        Initialize the hand plotter.
        
        Args:
            max_points: Maximum number of points to display on the graph
            update_interval: Animation update interval in milliseconds
        """
        self.max_points = max_points
        self.update_interval = update_interval
        self.finger_names = ["Little Finger", "Ring Finger", "Middle Finger", 
                            "Index Finger", "Thumb Bend", "Thumb Rotate"]
        self.colors = ['red', 'blue', 'green', 'orange', 'purple', 'brown']
        
        # Data storage
        self.timestamps = deque(maxlen=max_points)
        self.positions = {i: deque(maxlen=max_points) for i in range(6)}
        
        # Plotting setup
        self.fig, self.ax = plt.subplots(figsize=(12, 8))
        self.lines = []
        self.animation = None
        self.plotting_active = False
        
        # Setup the plot
        self._setup_plot()
        
    def _setup_plot(self):
        """Setup the matplotlib plot."""
        self.ax.set_xlabel('Time (s)')
        self.ax.set_ylabel('Position')
        self.ax.set_title('Robot Hand Finger Positions - Real Time')
        self.ax.grid(True, alpha=0.3)
        self.ax.set_ylim(0, 1000)
        
        # Create lines for each finger
        for i in range(6):
            line, = self.ax.plot([], [], color=self.colors[i], 
                               label=self.finger_names[i], linewidth=2)
            self.lines.append(line)
        
        self.ax.legend(loc='upper right')
        
    def add_data_point(self, timestamp: float, positions: List[int]):
        """
        Add a new data point to the plot.
        
        Args:
            timestamp: Time of the measurement
            positions: List of 6 position values
        """
        if len(positions) != 6:
            return
        
        self.timestamps.append(timestamp)
        for i in range(6):
            self.positions[i].append(positions[i])
    
    def update_plot(self, frame):
        """Update the plot with new data."""
        if not self.timestamps:
            return self.lines
        
        # Convert to numpy arrays for plotting
        times = np.array(list(self.timestamps))
        
        # Update each line
        for i in range(6):
            if len(self.positions[i]) > 0:
                pos_data = np.array(list(self.positions[i]))
                self.lines[i].set_data(times, pos_data)
        
        # Auto-scale x-axis to show recent data
        if len(times) > 1:
            time_range = times[-1] - times[0]
            if time_range > 0:
                self.ax.set_xlim(times[0], times[-1])
        
        return self.lines
    
    def start_plotting(self):
        """Start the real-time plotting animation."""
        if self.plotting_active:
            print("Plotting already active")
            return
        
        self.plotting_active = True
        self.animation = animation.FuncAnimation(
            self.fig, self.update_plot, interval=self.update_interval,
            blit=True, cache_frame_data=False
        )
        plt.show(block=False)
        print("Real-time plotting started")
    
    def stop_plotting(self):
        """Stop the real-time plotting."""
        if self.animation:
            self.animation.event_source.stop()
            self.animation = None
        self.plotting_active = False
        print("Real-time plotting stopped")
    
    def clear_data(self):
        """Clear all plotted data."""
        self.timestamps.clear()
        for i in range(6):
            self.positions[i].clear()
        print("Plot data cleared")
    
    def save_plot(self, filename: str = "hand_positions.png"):
        """Save the current plot to a file."""
        self.fig.savefig(filename, dpi=300, bbox_inches='tight')
        print(f"Plot saved as {filename}")


class HandPlotterGUI:
    """GUI wrapper for the hand plotter with controls."""
    
    def __init__(self, hand_tester: HandTester):
        """
        Initialize the GUI plotter.
        
        Args:
            hand_tester: HandTester instance for data collection
        """
        self.hand_tester = hand_tester
        self.plotter = HandPlotter()
        self.monitoring_thread = None
        self._stop_monitoring = threading.Event()
        
        # Create GUI window
        self.root = tk.Tk()
        self.root.title("Robot Hand Position Monitor")
        self.root.geometry("1400x900")
        
        # Create matplotlib figure in tkinter
        self.canvas = FigureCanvasTkAgg(self.plotter.fig, master=self.root)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)
        
        # Create control panel
        self._create_control_panel()
        
        # Bind window close event
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        
    def _create_control_panel(self):
        """Create the control panel with buttons."""
        control_frame = tk.Frame(self.root)
        control_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)
        
        # Control buttons
        tk.Button(control_frame, text="Start Monitoring", 
                 command=self.start_monitoring, bg='green', fg='white').pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="Stop Monitoring", 
                 command=self.stop_monitoring, bg='red', fg='white').pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="Clear Data", 
                 command=self.clear_data, bg='orange').pack(side=tk.LEFT, padx=5)
        tk.Button(control_frame, text="Save Plot", 
                 command=self.save_plot, bg='blue', fg='white').pack(side=tk.LEFT, padx=5)
        
        # Status label
        self.status_label = tk.Label(control_frame, text="Status: Ready", fg='blue')
        self.status_label.pack(side=tk.RIGHT, padx=5)
        
    def start_monitoring(self):
        """Start monitoring and plotting."""
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            print("Monitoring already active")
            return
        
        self._stop_monitoring.clear()
        self.monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitoring_thread.start()
        
        self.plotter.start_plotting()
        self.status_label.config(text="Status: Monitoring Active", fg='green')
        print("Monitoring and plotting started")
    
    def stop_monitoring(self):
        """Stop monitoring and plotting."""
        self._stop_monitoring.set()
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=2.0)
        
        self.plotter.stop_plotting()
        self.status_label.config(text="Status: Stopped", fg='red')
        print("Monitoring and plotting stopped")
    
    def clear_data(self):
        """Clear all data."""
        self.plotter.clear_data()
        self.status_label.config(text="Status: Data Cleared", fg='orange')
    
    def save_plot(self):
        """Save the current plot."""
        filename = f"hand_positions_{int(time.time())}.png"
        self.plotter.save_plot(filename)
        self.status_label.config(text=f"Status: Saved {filename}", fg='blue')
    
    def _monitoring_loop(self):
        """Internal monitoring loop."""
        while not self._stop_monitoring.is_set():
            try:
                positions = self.hand_tester.get_current_positions()
                if positions:
                    timestamp = time.time()
                    self.plotter.add_data_point(timestamp, positions)
                
                time.sleep(0.1)  # 10 Hz monitoring rate
                
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                time.sleep(0.5)
    
    def _on_closing(self):
        """Handle window closing."""
        self.stop_monitoring()
        self.root.destroy()
    
    def run(self):
        """Run the GUI."""
        self.root.mainloop()


def create_simple_plotter(hand_tester: HandTester):
    """
    Create a simple plotter that works with the existing hand tester.
    
    Args:
        hand_tester: HandTester instance
    """
    plotter = HandPlotter()
    
    def monitoring_callback(positions):
        """Callback to add data to plotter."""
        plotter.add_data_point(time.time(), positions)
    
    # Start plotting
    plotter.start_plotting()
    
    # Start monitoring with callback
    hand_tester.start_position_monitoring(save_history=False)
    
    # Override the monitoring loop to also update the plot
    original_loop = hand_tester._monitoring_loop
    
    def enhanced_monitoring_loop():
        while not hand_tester._stop_monitoring.is_set():
            try:
                positions = hand_tester.get_current_positions()
                if positions:
                    timestamp = time.time()
                    plotter.add_data_point(timestamp, positions)
                    
                    if hand_tester.position_history is not None:
                        hand_tester.position_history.append({
                            'timestamp': timestamp,
                            'positions': positions.copy()
                        })
                
                time.sleep(0.1)  # 10 Hz monitoring rate
                
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                time.sleep(0.5)
    
    hand_tester._monitoring_loop = enhanced_monitoring_loop
    
    return plotter


def main():
    """Main function for testing the plotter."""
    print("Hand Plotter")
    print("=" * 30)
    
    # Create hand tester
    tester = HandTester()
    
    try:
        # Connect to robot hand
        if not tester.connect():
            print("Failed to connect to robot hand. Exiting.")
            return
        
        print("Choose plotting mode:")
        print("1. Simple plotter (matplotlib window)")
        print("2. GUI plotter (tkinter window with controls)")
        
        choice = input("Enter choice (1 or 2): ").strip()
        
        if choice == "1":
            # Simple plotter
            plotter = create_simple_plotter(tester)
            print("Simple plotter started. Press Ctrl+C to stop.")
            
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                print("\nStopping plotter...")
                plotter.stop_plotting()
                tester.stop_position_monitoring()
        
        elif choice == "2":
            # GUI plotter
            gui = HandPlotterGUI(tester)
            print("GUI plotter started. Use the controls to start/stop monitoring.")
            gui.run()
        
        else:
            print("Invalid choice")
    
    except Exception as e:
        print(f"Error: {e}")
    finally:
        tester.disconnect()


if __name__ == "__main__":
    main() 