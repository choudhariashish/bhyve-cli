# Bhyve Connect - Python API Client

A Python library for controlling Orbit Bhyve smart irrigation devices programmatically using WebSocket and REST API.

## Features

- 🔐 **Authentication** - Secure login with your Bhyve account
- 🌊 **Zone Control** - Start and stop watering for individual zones via WebSocket
- 📊 **Device Management** - List and monitor all your Bhyve devices
- ⏰ **Program Control** - Enable/disable watering programs
- 🌧️ **Rain Delay** - Set or cancel rain delays
- 📈 **Status Monitoring** - Check zone status and watering history
- ⚡ **Real-time Control** - WebSocket-based communication for instant device control

## Installation

1. Clone or download this repository
2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Configuration

1. Copy the example environment file:

```bash
cp .env.example .env
```

2. Edit `.env` and add your Bhyve credentials:

```
BHYVE_EMAIL=your_email@example.com
BHYVE_PASSWORD=your_password
```

## Quick Start

### Basic Usage

```python
from bhyve_client import BhyveClient

# Initialize and login
client = BhyveClient(email="your_email@example.com", password="your_password")
client.login()

# Get all devices
devices = client.get_devices()
for device in devices:
    print(f"Device: {device['name']} (ID: {device['id']})")

# Get device details
device_id = devices[0]['id']
details = client.get_device_details(device_id)

# Start watering zone 1 for 10 minutes
client.start_watering(device_id, zone=1, duration_minutes=10)

# Stop watering
client.stop_watering(device_id, zone=1)

# Set a 24-hour rain delay
client.set_rain_delay(device_id, hours=24)

# Logout
client.logout()
```

### Command Line Usage

The `example_usage.py` script supports command-line arguments for easy device control:

```bash
# List all devices
python example_usage.py

# Check device status
python example_usage.py -id <device_id>

# Turn ON a device (water all zones for 10 minutes by default)
python example_usage.py -id <device_id> -c on

# Turn ON with custom duration (in minutes)
python example_usage.py -id <device_id> -c on -d 15

# Turn OFF a device (stop all zones)
python example_usage.py -id <device_id> -c off
```

**Example:**
```bash
# Turn on device for 5 minutes
python example_usage.py -id 66e4e01b4f26113f7e6604fd -c on -d 5

# Check status
python example_usage.py -id 66e4e01b4f26113f7e6604fd

# Turn off device
python example_usage.py -id 66e4e01b4f26113f7e6604fd -c off
```

## API Reference

### BhyveClient

#### Authentication

- `login(email, password)` - Authenticate with the Bhyve API
- `logout()` - End the session

#### Device Management

- `get_devices()` - Get all devices on your account
- `get_device_details(device_id)` - Get detailed information about a device
- `get_zone_status(device_id)` - Get status of all zones

#### Zone Control

- `start_watering(device_id, zone, duration_minutes)` - Start watering a zone
- `stop_watering(device_id, zone)` - Stop watering a zone

#### Program Management

- `get_programs(device_id)` - Get all watering programs
- `enable_program(device_id, program_id)` - Enable a program
- `disable_program(device_id, program_id)` - Disable a program

#### Weather Control

- `set_rain_delay(device_id, hours)` - Set rain delay (use 0 to cancel)

#### History

- `get_watering_history(device_id)` - Get watering history

## Example Use Cases

### 1. Water a specific zone for 15 minutes

```python
client = BhyveClient()
client.login(email="your_email", password="your_password")

devices = client.get_devices()
device_id = devices[0]['id']

client.start_watering(device_id, zone=1, duration_minutes=15)
```

### 2. Check if any zones are currently watering

```python
zones = client.get_zone_status(device_id)
for zone in zones:
    if zone.get('is_watering'):
        print(f"Zone {zone['station']} is currently watering!")
```

### 3. Disable all programs before vacation

```python
programs = client.get_programs(device_id)
for program in programs:
    if program.get('enabled'):
        client.disable_program(device_id, program['id'])
```

### 4. Set a rain delay after checking weather

```python
# After checking weather forecast...
client.set_rain_delay(device_id, hours=48)  # Skip watering for 2 days
```

## Security Notes

- Never commit your `.env` file with real credentials
- The `.env` file is already in `.gitignore` for safety
- Store credentials securely and use environment variables in production

## API Architecture

This client uses the Orbit Bhyve API v1:
- **Base URL**: `https://api.orbitbhyve.com/v1`
- **WebSocket URL**: `wss://api.orbitbhyve.com/v1/events`
- **Authentication**: Session token-based (REST) and WebSocket connection with token
- **Device Control**: WebSocket-based using `change_mode` events
- **Device Info**: REST API endpoints for device discovery and status

## Troubleshooting

### Authentication Failed
- Verify your email and password are correct
- Check if you can login to the Bhyve mobile app
- Ensure you have an active internet connection

### Device Not Found
- Make sure your device is online in the Bhyve app
- Check that the device_id is correct
- Try refreshing the device list

### Zone Control Not Working
- **WebSocket Connection Issues**: The client uses WebSocket for real-time control. If you see connection errors, check your firewall settings
- Verify the zone number is correct (1-based index)
- Check if the device has power and connectivity
- Ensure the device is a `sprinkler_timer` type (not a `bridge`)
- Wait a few seconds after starting watering to check status, as it may take time to reflect

### SSL/TLS Warnings
- The urllib3 OpenSSL warning is harmless and doesn't affect functionality
- To suppress it, upgrade your Python SSL libraries or ignore the warning

## Technical Details

### How It Works

The Bhyve API uses two communication methods:

1. **REST API** (for device discovery and status):
   - Login and authentication
   - Listing devices
   - Getting device details and zone status
   - Retrieving watering history

2. **WebSocket** (for real-time device control):
   - Starting/stopping watering zones
   - The client establishes a WebSocket connection to `wss://api.orbitbhyve.com/v1/events`
   - Sends `change_mode` events with station information
   - Maintains connection in a background thread

### WebSocket Message Format

**Start Watering:**
```json
{
  "event": "change_mode",
  "mode": "manual",
  "device_id": "your_device_id",
  "timestamp": "2024-01-01T12:00:00Z",
  "stations": [
    {
      "station": 1,
      "run_time": 10
    }
  ]
}
```

**Stop Watering:**
```json
{
  "event": "change_mode",
  "mode": "manual",
  "device_id": "your_device_id",
  "timestamp": "2024-01-01T12:00:00Z",
  "stations": []
}
```

## Contributing

Feel free to submit issues, fork the repository, and create pull requests for any improvements.

## License

MIT License - feel free to use this in your own projects!

## Disclaimer

This is an unofficial API client. Orbit and Bhyve are trademarks of their respective owners. Use at your own risk.

## Acknowledgments

- Based on research of the Orbit Bhyve API
- Inspired by community projects like [pybhyve](https://github.com/sebr/pybhyve) and [orbit-bhyve-remote](https://github.com/blacksmithlabs/orbit-bhyve-remote)


# List all devices with status
python3 bhyve_cli.py 2>/dev/null

# Check specific device status
python3 bhyve_cli.py -id <device_id> 2>/dev/null

# Turn device ON
python3 bhyve_cli.py -id <device_id> -c on -d 10

# Turn device OFF
python3 bhyve_cli.py -id <device_id> -c off