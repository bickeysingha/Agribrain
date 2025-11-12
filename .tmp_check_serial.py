import serial, sys
try:
    s = serial.Serial('COM13', 9600, timeout=2)
    print('opened', s.is_open)
    line = s.readline()
    print('line:', line)
    s.close()
except Exception as e:
    print('ERROR:', repr(e))
    sys.exit(1)
