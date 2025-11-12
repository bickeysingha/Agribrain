import serial
import time
from serial.tools import list_ports


class ArduinoSensor:
    """Helper to connect and read CSV sensor lines from an Arduino over serial.

    Expected CSV format per line: moisture,temperature,nitrogen
    """

    @staticmethod
    def list_ports():
        """Return a list of available serial ports (device, description)."""
        ports = list_ports.comports()
        return [f"{p.device} ({p.description})" for p in ports]

    def __init__(self, port: str | None = None, baudrate: int = 9600, timeout: float = 1.0):
        """Initialize connection with Arduino.

        If port is None, try to auto-detect by probing available ports.
        """
        self.serial_conn = None
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout

        # Clean up any existing connections first
        self._cleanup_ports()

        # Default to COM13 if available and no port specified
        if self.port is None:
            if any(p.device == "COM13" for p in list_ports.comports()):
                self.port = "COM13"

        self._connect_to_arduino()
        # live-reading thread fields
        self._reader_thread = None
        self._stop_reader = False
        self._latest_raw_line = None
        self._latest_parsed = None

    def _cleanup_ports(self):
        """Attempt to clean up any stuck serial connections"""
        import psutil
        import os
        import stat

        # First try to identify any process using our target port
        target_port = self.port or "COM13"
        
        # Close our own connection if it exists
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.close()
            except:
                pass
            self.serial_conn = None

        # Try to release all COM ports
        for p in list_ports.comports():
            try:
                # Try to open and immediately close each port to release it
                tmp_conn = serial.Serial(p.device, baudrate=9600, timeout=0.1)
                tmp_conn.close()
                # Small delay to ensure port is released
                time.sleep(0.1)
            except:
                pass  # Skip if can't open

    def _connect_to_arduino(self):
        """Establish connection to Arduino on specified or auto-detected port"""
        if self.port is None:
            # Try to auto-detect by probing available ports
            ports = list_ports.comports()
            if not ports:
                raise Exception("No COM ports found. Is the Arduino connected?")
                
            last_err = None
            for p in ports:
                try:
                    # Skip ports that are already open
                    try:
                        test_conn = serial.Serial(p.device, self.baudrate, timeout=0.5)
                        test_conn.close()
                    except:
                        print(f"Skipping {p.device} - already in use")
                        continue
                        
                    self.serial_conn = serial.Serial(p.device, self.baudrate, timeout=self.timeout)
                    print(f"Trying {p.device}...")
                    time.sleep(2)  # Wait for Arduino reset
                    
                    # Flush any pending data
                    self.serial_conn.reset_input_buffer()
                    
                    # Try to read a line (wait up to timeout seconds)
                    line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                    if line and "," in line:
                        print(f"Success! Got data from {p.device}: {line}")
                        self.port = p.device
                        return
                    else:
                        print(f"No valid data from {p.device}")
                        self.serial_conn.close()
                        self.serial_conn = None
                except Exception as e:
                    print(f"Error trying {p.device}: {e}")
                    last_err = e
                    if self.serial_conn:
                        try:
                            self.serial_conn.close()
                        except:
                            pass
                        self.serial_conn = None

            raise Exception(f"Could not find Arduino on any port. Last error: {last_err}")
        else:
            # explicit port requested
            try:
                self.serial_conn = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
                time.sleep(2)  # Wait for Arduino reset
                self.serial_conn.reset_input_buffer()  # Flush any pending data
                print(f"Connected to {self.port}")
            except serial.SerialException as e:
                raise Exception(f"Could not connect to Arduino on {self.port}: {e}")

    def read_sensor_data(self):
        """Read one CSV line from Arduino and return a dict or None.
        Format from agri_uno.ino: moisture_pct,temperature_c,air_quality_raw
        """
        if not self.serial_conn:
            return None

        try:
            # Read a single line (non-blocking because timeout is set)
            line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
            if not line:
                return None

            # Try JSON format first
            try:
                import json
                data = json.loads(line)
                if all(k in data for k in ['soil_pct', 'temp_c', 'mq_raw']):
                    return {
                        'moisture': float(data['soil_pct']),
                        'temperature': float(data['temp_c']),
                        'nitrogen': (float(data['mq_raw']) / 1023.0) * 500.0
                    }
            except:
                # Fall back to CSV format: "moisture,temperature,air_quality"
                parts = [p.strip() for p in line.split(',') if p.strip() != ""]
                if len(parts) < 3:
                    return None

                # Use first three values; ignore extras
                moisture = float(parts[0])    # soil moisture percentage
                temperature = float(parts[1])  # temperature in Celsius from DHT11
                air_quality = float(parts[2])  # MQ135 raw value (0-1023)

            # Convert air quality raw value to a nitrogen-equivalent ppm range
            # This is an approximation - MQ135 measures air quality in general
            # Map 0-1023 to 0-500 ppm range for compatibility
            nitrogen_equiv = (air_quality / 1023.0) * 500.0

            return {
                'moisture': moisture,
                'temperature': temperature,
                'nitrogen': nitrogen_equiv  # Using air quality as nitrogen proxy
            }

        except Exception as e:
            # Log and continue - do not raise to keep UI responsive
            print(f"Error reading from Arduino: {e} (raw line: {line if 'line' in locals() else ''})")
            return None

    # --- Background reader support ---
    def _reader_loop(self, interval: float = 1.0):
        """Internal: continuously read serial lines and cache latest parsed dict."""
        while not self._stop_reader:
            try:
                line = self.serial_conn.readline().decode('utf-8', errors='ignore').strip()
                if line:
                    self._latest_raw_line = line
                    # Attempt to parse using the same rules as read_sensor_data()
                    parsed = None

                    # Try CSV first: moisture,temperature,air_quality
                    parts = [p.strip() for p in line.split(',') if p.strip() != ""]
                    if len(parts) >= 3:
                        try:
                            moisture = float(parts[0])
                            temperature = float(parts[1])
                            air_quality = float(parts[2])
                            nitrogen_equiv = (air_quality / 1023.0) * 500.0
                            parsed = {'moisture': moisture, 'temperature': temperature, 'nitrogen': nitrogen_equiv}
                        except Exception:
                            parsed = None

                    # If CSV parsing failed, try JSON formats used by sketches
                    if parsed is None:
                        try:
                            import json
                            obj = json.loads(line)
                            # Handle JSON keys produced by agri_uno.ino / calibration sketches
                            # Prefer soil_pct/temp_c/mq_raw, fall back to soil_raw/temp/mq
                            if 'soil_pct' in obj and 'temp_c' in obj and 'mq_raw' in obj:
                                moisture = float(obj.get('soil_pct'))
                                temperature = float(obj.get('temp_c'))
                                mq = float(obj.get('mq_raw'))
                                nitrogen_equiv = (mq / 1023.0) * 500.0
                                parsed = {'moisture': moisture, 'temperature': temperature, 'nitrogen': nitrogen_equiv}
                            elif 'soil_raw' in obj:
                                # Some sketches send raw ADC values; store as moisture_raw
                                try:
                                    moisture_raw = int(obj.get('soil_raw'))
                                    parsed = {'moisture_raw': moisture_raw}
                                except Exception:
                                    parsed = None
                            elif 'moisture' in obj or 'temperature' in obj or 'nitrogen' in obj:
                                # Generic mapping if authors used friendly keys
                                moisture = float(obj.get('moisture', 0))
                                temperature = float(obj.get('temperature', 0))
                                nitrogen = float(obj.get('nitrogen', 0))
                                parsed = {'moisture': moisture, 'temperature': temperature, 'nitrogen': nitrogen}
                        except Exception:
                            parsed = None

                    if parsed:
                        self._latest_parsed = parsed
            except Exception:
                pass
            time.sleep(interval)

    def start_background_reader(self, interval: float = 1.0):
        """Start a background thread that continuously reads serial input and caches latest value.

        Safe to call multiple times; will only start one thread.
        """
        if not self.serial_conn:
            raise Exception("Serial connection not established")
        if self._reader_thread and self._reader_thread.is_alive():
            return
        import threading
        self._stop_reader = False
        t = threading.Thread(target=self._reader_loop, args=(interval,), daemon=True)
        t.start()
        self._reader_thread = t

    def stop_background_reader(self):
        self._stop_reader = True
        if self._reader_thread:
            try:
                self._reader_thread.join(timeout=1.0)
            except Exception:
                pass
            self._reader_thread = None

    def get_latest(self):
        """Return the latest cached parsed reading (or None)."""
        return self._latest_parsed

    def close(self):
        """Close the serial connection"""
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.close()
            except Exception:
                pass

    def __del__(self):
        """Destructor to ensure serial connection is closed"""
        self.close()