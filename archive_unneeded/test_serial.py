import serial
import time

def test_serial():
    try:
        # Try to open the port
        ser = serial.Serial('COM13', 9600, timeout=1)
        print(f"Successfully opened {ser.port}")
        
        # Wait for Arduino reset
        time.sleep(2)
        
        # Try to read data
        print("Reading data (10 attempts):")
        for i in range(10):
            if ser.in_waiting:
                line = ser.readline().decode('utf-8').strip()
                print(f"Read: {line}")
            time.sleep(1)
            
        ser.close()
        print("Port closed successfully")
        
    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    print("Starting serial test...")
    test_serial()