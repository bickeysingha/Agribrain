from calibrate_soil import calibrate_sensor

# Run auto calibration (uses CH340 detection in find_arduino_port)
calibrate_sensor(auto=True)
