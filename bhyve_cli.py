"""
Example usage of the Bhyve API Client.

This script demonstrates how to use the BhyveClient to control your Bhyve devices.

Usage:
    # Turn on a device
    python example_usage.py -id <device_id> -c on
    
    # Turn off a device
    python example_usage.py -id <device_id> -c off
    
    # Check device status
    python example_usage.py -id <device_id>
"""

from bhyve_client import BhyveClient
import os
import sys
import json
import argparse
import warnings
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Suppress SSL warnings for cleaner output
warnings.filterwarnings('ignore', message='urllib3 v2 only supports OpenSSL')


def get_device_status(client, device_id):
    """Get and display the status of a device in JSON format."""
    try:
        details = client.get_device_details(device_id)
        device_name = details.get('name', 'Unknown')
        device_type = details.get('type', 'Unknown')
        
        # Check zones to determine overall status
        zones = details.get('zones', [])
        any_watering = False
        
        for zone in zones:
            is_watering = zone.get('is_watering', False)
            if is_watering:
                any_watering = True
                break
        
        # Create JSON output
        output = {
            "Device": device_name,
            "ID": device_id,
            "Type": device_type,
            "Status": "on" if any_watering else "off"
        }
        
        print(json.dumps(output, indent=2))
        
        return any_watering
        
    except Exception as e:
        error_output = {
            "error": str(e),
            "Device": "Unknown",
            "ID": device_id,
            "Type": "Unknown",
            "Status": "unknown"
        }
        print(json.dumps(error_output, indent=2))
        return None


def turn_on_device(client, device_id, duration_minutes=10):
    """Turn on all zones of a device."""
    try:
        details = client.get_device_details(device_id)
        zones = details.get('zones', [])
        
        if not zones:
            print("❌ No zones found for this device")
            return False
        
        print(f"\n🌊 Turning ON device (watering all zones for {duration_minutes} minutes)...")
        
        success_count = 0
        for zone in zones:
            zone_num = zone.get('station')
            zone_name = zone.get('name', 'Unnamed')
            
            try:
                client.start_watering(device_id, zone_num, duration_minutes)
                print(f"  ✓ Started zone {zone_num}: {zone_name}")
                success_count += 1
            except Exception as e:
                print(f"  ❌ Failed to start zone {zone_num}: {e}")
        
        if success_count > 0:
            print(f"\n✓ Successfully turned ON {success_count}/{len(zones)} zone(s)")
            return True
        else:
            print("\n❌ Failed to turn on any zones")
            return False
            
    except Exception as e:
        print(f"❌ Error turning on device: {e}")
        return False


def turn_off_device(client, device_id):
    """Turn off all zones of a device."""
    try:
        details = client.get_device_details(device_id)
        zones = details.get('zones', [])
        
        if not zones:
            print("❌ No zones found for this device")
            return False
        
        print(f"\n⏸️  Turning OFF device (stopping all zones)...")
        
        success_count = 0
        for zone in zones:
            zone_num = zone.get('station')
            zone_name = zone.get('name', 'Unnamed')
            is_watering = zone.get('is_watering', False)
            
            if is_watering:
                try:
                    client.stop_watering(device_id, zone_num)
                    print(f"  ✓ Stopped zone {zone_num}: {zone_name}")
                    success_count += 1
                except Exception as e:
                    print(f"  ❌ Failed to stop zone {zone_num}: {e}")
            else:
                print(f"  • Zone {zone_num}: {zone_name} (already off)")
        
        if success_count > 0:
            print(f"\n✓ Successfully turned OFF {success_count} zone(s)")
        else:
            print(f"\n• All zones were already off")
        
        return True
            
    except Exception as e:
        print(f"❌ Error turning off device: {e}")
        return False


def main():
    """Main function with command line argument support."""
    
    # Set up argument parser
    parser = argparse.ArgumentParser(
        description='Control Bhyve water devices',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Turn on a device (water all zones for 10 minutes)
  python example_usage.py -id 6448781073284e10850952d2 -c on
  
  # Turn off a device (stop all zones)
  python example_usage.py -id 6448781073284e10850952d2 -c off
  
  # Check device status
  python example_usage.py -id 6448781073284e10850952d2
        """
    )
    
    parser.add_argument('-id', '--device-id', dest='device_id', 
                        help='Device ID to control')
    parser.add_argument('-c', '--command', dest='command', 
                        choices=['on', 'off'],
                        help='Command: "on" to start watering, "off" to stop')
    parser.add_argument('-d', '--duration', dest='duration', 
                        type=int, default=10,
                        help='Duration in minutes for watering (default: 10)')
    
    args = parser.parse_args()
    
    # Get credentials from environment
    email = os.getenv('BHYVE_EMAIL')
    password = os.getenv('BHYVE_PASSWORD')
    
    if not email or not password:
        print("❌ Error: Please set BHYVE_EMAIL and BHYVE_PASSWORD environment variables")
        print("\nYou can create a .env file with:")
        print("BHYVE_EMAIL=your_email@example.com")
        print("BHYVE_PASSWORD=your_password")
        sys.exit(1)
    
    # Initialize client
    client = BhyveClient(email=email, password=password)
    
    try:
        # Login (suppress output for JSON mode or status check)
        if not args.device_id or (args.device_id and not args.command):
            # Suppress all output (stdout and stderr) for JSON mode
            import io
            import contextlib
            f_out = io.StringIO()
            f_err = io.StringIO()
            with contextlib.redirect_stdout(f_out), contextlib.redirect_stderr(f_err):
                client.login()
        else:
            print("🔐 Logging in...")
            client.login()
        
        # If device ID is provided, control that specific device
        if args.device_id:
            device_id = args.device_id
            
            if args.command == 'on':
                # Turn on the device
                turn_on_device(client, device_id, args.duration)
                
            elif args.command == 'off':
                # Turn off the device
                turn_off_device(client, device_id)
                
            else:
                # No command, just show status
                get_device_status(client, device_id)
        
        else:
            # No device ID provided, show all devices in JSON format with status
            devices = client.get_devices()
            
            # Get detailed info for each device to check status
            devices_with_status = []
            for device in devices:
                device_id = device.get('id')
                device_name = device.get('name', 'Unknown')
                device_type = device.get('type', 'Unknown')
                
                # Get device details to check zone status
                try:
                    details = client.get_device_details(device_id)
                    zones = details.get('zones', [])
                    
                    # Check if any zone is watering
                    any_watering = False
                    for zone in zones:
                        if zone.get('is_watering', False):
                            any_watering = True
                            break
                    
                    status = "on" if any_watering else "off"
                except:
                    status = "unknown"
                
                devices_with_status.append({
                    "Device": device_name,
                    "ID": device_id,
                    "Type": device_type,
                    "Status": status
                })
            
            # Format output as JSON
            output = {
                "Devices": devices_with_status
            }
            
            print(json.dumps(output, indent=2))
        
        # Logout (suppress output for JSON mode or status check)
        if not args.device_id or (args.device_id and not args.command):
            import io
            import contextlib
            f = io.StringIO()
            with contextlib.redirect_stdout(f):
                client.logout()
        else:
            client.logout()
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
