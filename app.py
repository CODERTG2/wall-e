from flask import Flask, render_template, request, jsonify
import wiringpi
import time
import sys

app = Flask(__name__)

# --- HARDWARE CONFIGURATION ---
LEFT_PWM_PIN = 2  # Verify this matches your wPi pinout
RIGHT_PWM_PIN = 3 # Verify this matches your wPi pinout

# PWM Setup for 50Hz FRC Controllers
PWM_DIVISOR = 24
PWM_RANGE = 20000
NEUTRAL = 1500
FWD_SPEED = 1650  # Slow forward for testing
REV_SPEED = 1350  # Slow reverse for testing

def setup_hardware():
    """Initializes the GPIO pins and arms the Talon SRXs."""
    print("System Diagnostic Initiated: Calibrating PWM Signals...")
    wiringpi.wiringPiSetup()
    
    wiringpi.pinMode(LEFT_PWM_PIN, wiringpi.PWM_OUTPUT)
    wiringpi.pinMode(RIGHT_PWM_PIN, wiringpi.PWM_OUTPUT)
    
    wiringpi.pwmSetMode(wiringpi.PWM_MODE_MS)
    wiringpi.pwmSetClock(PWM_DIVISOR)
    wiringpi.pwmSetRange(PWM_RANGE)
    
    # CRITICAL: Talons must see neutral on boot to arm safely (solid orange light)
    wiringpi.pwmWrite(LEFT_PWM_PIN, NEUTRAL)
    wiringpi.pwmWrite(RIGHT_PWM_PIN, NEUTRAL)
    time.sleep(2) 
    print("Hardware Armed. Ready for commands.")

def set_motors(left_pulse, right_pulse):
    """Sends the raw pulse width to the motor controllers."""
    wiringpi.pwmWrite(LEFT_PWM_PIN, left_pulse)
    wiringpi.pwmWrite(RIGHT_PWM_PIN, right_pulse)

# --- WEB SERVER ROUTES ---
@app.route('/')
def index():
    return render_template('index.html') # Loads your existing dashboard

@app.route('/drive', methods=['POST'])
def drive():
    data = request.get_json()
    direction = data.get('direction')
    
    print(f"Executing: {direction}")
    
    # Motor Logic
    if direction == "FORWARD":
        # Note: If Wall-E spins in a circle, flip one of these to REV_SPEED 
        # (motors are usually mirrored on tank drives).
        set_motors(FWD_SPEED, FWD_SPEED) 
    elif direction == "REVERSE":
        set_motors(REV_SPEED, REV_SPEED)
    elif direction == "LEFT":
        set_motors(REV_SPEED, FWD_SPEED)
    elif direction == "RIGHT":
        set_motors(FWD_SPEED, REV_SPEED)
    elif direction == "STOP":
        set_motors(NEUTRAL, NEUTRAL)
    
    return jsonify({"status": "success", "command": direction})

if __name__ == '__main__':
    setup_hardware()
    # Runs the server locally. Since you have a monitor plugged in, 
    # you can open the browser directly on the Orange Pi.
    app.run(host='0.0.0.0', port=5000, debug=False)