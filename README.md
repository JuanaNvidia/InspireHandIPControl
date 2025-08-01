# Robot Hand Controller

This project provides Python scripts to control a dexterous robot hand using UDP communication protocol.

## Features

- **Read Positions**: Get current position values for all 6 degrees of freedom
- **Write Positions**: Set position values for individual or all fingers
- **Interactive Control**: Command-line interface for manual control
- **Demo Mode**: Automated demonstration sequences
- **Thread-Safe**: Supports concurrent operations

## Files

- `robot_hand_controller.py` - Main controller class with all communication logic
- `interactive_hand_control.py` - Interactive command-line interface
- `README.md` - This documentation file

## Requirements

- Python 3.6+
- Network connection to the robot hand
- Robot hand IP address: `192.168.137.39` (default)
- Robot hand port: `2333` (default)

## Installation

1. Make sure you have Python 3.6+ installed
2. Download the script files to your local machine
3. Ensure your computer can ping the robot hand: `ping 192.168.137.39`

## Usage

### Basic Usage

```python
from robot_hand_controller import RobotHandController

# Create controller instance
controller = RobotHandController()

# Connect to robot hand
if controller.connect():
    # Read current positions
    positions = controller.read_positions()
    if positions:
        controller.print_positions(positions)
    
    # Set all positions
    controller.set_positions([500, 500, 500, 500, 500, 500])
    
    # Set single finger position
    controller.set_single_position(0, 300)  # Little finger to position 300
    
    # Disconnect
    controller.disconnect()
```

### Using Context Manager

```python
with RobotHandController() as controller:
    positions = controller.read_positions()
    if positions:
        controller.print_positions(positions)
```

### Interactive Control

Run the interactive script for manual control:

```bash
python interactive_hand_control.py
```

Available commands:
- `read` - Read current positions
- `set <dof> <position>` - Set single DOF position
- `setall <pos1> <pos2> <pos3> <pos4> <pos5> <pos6>` - Set all 6 positions
- `demo` - Run demo sequence
- `help` - Show help
- `quit` - Exit program

## Degrees of Freedom (DOF) Mapping

| DOF | Finger/Component |
|-----|------------------|
| 0   | Little Finger    |
| 1   | Ring Finger      |
| 2   | Middle Finger    |
| 3   | Index Finger     |
| 4   | Thumb Bend       |
| 5   | Thumb Rotate     |

## Position Values

- **Range**: 0-1000 (dimensionless)
- **Special value**: -1 (no change, maintain current position)
- **0**: Fully extended/neutral position
- **1000**: Fully bent/rotated position

## Protocol Details

The controller implements the RS485 communication protocol with:
- **Baud rate**: 115200 bps
- **Data bits**: 8
- **Stop bits**: 1
- **Parity**: None
- **Transport**: UDP over Ethernet

### Packet Format

**Read Register Packet:**
```
[0xEB][0x90][Hand_ID][0x04][0x11][Addr_L][Addr_H][Length][Checksum]
```

**Write Register Packet:**
```
[0xEB][0x90][Hand_ID][Length+3][0x12][Addr_L][Addr_H][Data...][Checksum]
```

### Register Addresses

- **ANGLE_SET**: 0x05CE (1486) - Set angle values
- **ANGLE_ACT**: 0x060A (1546) - Actual angle values

## Examples

### Example 1: Read Current Positions

```python
from robot_hand_controller import RobotHandController

with RobotHandController() as controller:
    positions = controller.read_positions()
    if positions:
        controller.print_positions(positions)
```

### Example 2: Set All Fingers to Different Positions

```python
from robot_hand_controller import RobotHandController

with RobotHandController() as controller:
    # Set each finger to a different position
    positions = [200, 400, 600, 300, 500, 100]
    if controller.set_positions(positions):
        print("Positions set successfully")
```

### Example 3: Move Individual Fingers

```python
from robot_hand_controller import RobotHandController
import time

with RobotHandController() as controller:
    # Move little finger
    controller.set_single_position(0, 800)
    time.sleep(1)
    
    # Move ring finger
    controller.set_single_position(1, 200)
    time.sleep(1)
    
    # Keep middle finger unchanged
    controller.set_single_position(2, -1)
```

## Troubleshooting

### Connection Issues

1. **Check network connectivity**:
   ```bash
   ping 192.168.137.39
   ```

2. **Verify port availability**:
   ```bash
   netstat -an | grep 2333
   ```

3. **Check firewall settings**:
   Ensure UDP port 2333 is not blocked

### Communication Issues

1. **Timeout errors**: Increase timeout value in the controller
2. **Invalid responses**: Check robot hand power and network connection
3. **Checksum errors**: Verify packet format and data integrity

### Position Issues

1. **Invalid position values**: Ensure values are between 0-1000 or -1
2. **No movement**: Check if robot hand is powered and responsive
3. **Unexpected movements**: Verify DOF mapping and position values

## Error Handling

The controller includes comprehensive error handling for:
- Network connection failures
- Timeout errors
- Invalid packet formats
- Communication errors
- Invalid position values

## Thread Safety

The controller uses threading locks to ensure thread-safe operations when multiple threads access the same controller instance.

## License

This project is provided as-is for educational and research purposes.

## Support

For issues related to the robot hand hardware or protocol, refer to the manufacturer's documentation. For issues with this Python implementation, check the error messages and ensure proper network connectivity. 