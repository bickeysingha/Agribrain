import serial
import time
import argparse
from serial.tools import list_ports

def find_arduino_port():
    ports = list_ports.comports()
    for port in ports:
        if "CH340" in port.description:
            return port.device
    return None

def calibrate_sensor(auto=False, seconds_per_condition=5):
    port = find_arduino_port()
    if not port:
        print("Arduino not found! Please connect the Arduino.")
        return
    
    print(f"\nConnecting to Arduino on {port}")
    ser = serial.Serial(port, 9600, timeout=1)
    time.sleep(2)  # Wait for Arduino to reset
    
    try:
        print("\n=== Soil Moisture Sensor Calibration ===")
        print("\nStep 1: Prepare three conditions:")
        print("1. Dry soil or sensor in air")
        print("2. Optimally moist soil")
        print("3. Water (fully saturated)")
        
        if not auto:
            input("\nPress Enter when ready to start readings...")

        for condition in ["DRY", "OPTIMAL", "SATURATED"]:
            print(f"\nPlace sensor in {condition} condition")
            if not auto:
                input("Press Enter when ready to take readings...")
            else:
                print(f"Auto mode: waiting 2s before starting {condition} reads...")
                time.sleep(2)

            readings = []
            print("\nTaking readings...")
            start_time = time.time()
            # Read for a configurable number of seconds (default 5, auto uses 10)
            duration = seconds_per_condition if not auto else max(10, seconds_per_condition)
            while time.time() - start_time < duration:
                try:
                    line = ser.readline().decode().strip()
                except UnicodeDecodeError:
                    line = ""

                if not line:
                    # still show we polled if in verbose auto mode
                    time.sleep(0.1)
                    continue

                # Echo serial lines for debugging
                print(f"SERIAL: {line}")

                value = None
                # Handle different possible Arduino outputs
                try:
                    if line.startswith("Raw sensor value:"):
                        # e.g. "Raw sensor value: 644 (52.0%)"
                        value = int(line.split(":")[1].split("(")[0].strip())
                    elif line.startswith("{") and '"soil_raw"' in line:
                        import json
                        try:
                            obj = json.loads(line)
                            value = int(obj.get("soil_raw"))
                        except Exception:
                            value = None
                    else:
                        # Try plain integer line
                        try:
                            value = int(line)
                        except Exception:
                            value = None

                except Exception:
                    value = None

                if value is not None:
                    readings.append(value)
                    print(f"Reading: {value}")

                time.sleep(0.1)
            
            if readings:
                avg = sum(readings) / len(readings)
                print(f"\nAverage {condition} reading: {avg:.0f}")
            
            print("-" * 40)
            
        print("\nCalibration readings complete!")
        print("Use these values to update the mapping in your Arduino code.")
        
    except KeyboardInterrupt:
        print("\nCalibration interrupted!")
    
    finally:
        ser.close()
        print("Port closed")

if __name__ == "__main__":
    calibrate_sensor()