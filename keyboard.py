import os
import sys
import tty
import termios
import time

# --- OS HARDWARE PATHS ---
# In Linux, hardware PWM is controlled via the sysfs directory.
# You may need to change 'pwmchip0' and the channel '0' or '1' depending 
# on which specific pins you enabled in the orangepi-config tool.
LEFT_CHIP = "/sys/class/pwm/pwmchip0"
LEFT_CHAN = 0
RIGHT_CHIP = "/sys/class/pwm/pwmchip0"
RIGHT_CHAN = 1

# --- PULSE MATH (Nanoseconds) ---
# The OS requires values in nanoseconds, not milliseconds.
# 50Hz Frequency = 20 milliseconds = 20,000,000 nanoseconds
PERIOD_NS = 20000000  

# Motor Pulses
NEUTRAL_NS = 1500000  # 1.5ms
FWD_NS = 1650000      # 1.65ms
REV_NS = 1350000      # 1.35ms

def write_os_file(path, value):
    """Writes a value directly to a Linux system file."""
    try:
        with open(path, 'w') as f:
            f.write(str(value))
    except PermissionError:
        print(f"\n[!] PERMISSION DENIED: You must run this script with 'sudo'.")
        sys.exit(1)
    except FileNotFoundError:
        print(f"\n[!] OS FILE MISSING: Cannot find {path}.")
        print("Did you enable hardware PWM in the orangepi-config overlay?")
        sys.exit(1)

def setup_pwm(chip, channel):
    """Tells the OS to activate the pin and sets the base 50Hz frequency."""
    pwm_dir = f"{chip}/pwm{channel}"
    
    # 1. Export the pin if the OS hasn't made the folder yet
    if not os.path.exists(pwm_dir):
        write_os_file(f"{chip}/export", channel)
        time.sleep(0.2) # Give Linux a split second to create the files
        
    # 2. Configure the signal
    write_os_file(f"{pwm_dir}/period", PERIOD_NS)
    write_os_file(f"{pwm_dir}/duty_cycle", NEUTRAL_NS)
    write_os_file(f"{pwm_dir}/enable", 1)
    
    return pwm_dir

def set_motors(left_dir, right_dir, left_val, right_val):
    """Updates the duty_cycle file to change the motor speed."""
    write_os_file(f"{left_dir}/duty_cycle", left_val)
    write_os_file(f"{right_dir}/duty_cycle", right_val)

def getch():
    """Reads a single keystroke from the terminal without needing to press Enter."""
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(sys.stdin.fileno())
        ch = sys.stdin.read(1)
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
    return ch

def main():
    print("Initializing OS Hardware PWM...")
    left_pwm_dir = setup_pwm(LEFT_CHIP, LEFT_CHAN)
    right_pwm_dir = setup_pwm(RIGHT_CHIP, RIGHT_CHAN)
    
    # Arm the Talons
    set_motors(left_pwm_dir, right_pwm_dir, NEUTRAL_NS, NEUTRAL_NS)
    print("Talons armed (1.5ms sent). Wait 2 seconds for solid orange lights...")
    time.sleep(2)
    
    print("\n--- Wall-E Keyboard Control ---")
    print("Controls:")
    print(" [1] : Forward")
    print(" [2] : Reverse")
    print(" [3] : Left")
    print(" [4] : Right")
    print(" [Space] : E-STOP / Neutral")
    print(" [q] : Quit and disarm")
    print("-------------------------------\n")

    while True:
        char = getch()
        
        if char == '1':
            print("Action: FORWARD\r")
            set_motors(left_pwm_dir, right_pwm_dir, FWD_NS, FWD_NS)
        elif char == '2':
            print("Action: REVERSE\r")
            set_motors(left_pwm_dir, right_pwm_dir, REV_NS, REV_NS)
        elif char == '3':
            print("Action: LEFT\r")
            set_motors(left_pwm_dir, right_pwm_dir, REV_NS, FWD_NS)
        elif char == '4':
            print("Action: RIGHT\r")
            set_motors(left_pwm_dir, right_pwm_dir, FWD_NS, REV_NS)
        elif char == ' ':
            print("Action: STOP\r")
            set_motors(left_pwm_dir, right_pwm_dir, NEUTRAL_NS, NEUTRAL_NS)
        elif char.lower() == 'q':
            print("Shutting down and disarming motors...\r")
            set_motors(left_pwm_dir, right_pwm_dir, NEUTRAL_NS, NEUTRAL_NS)
            time.sleep(0.5)
            # Disable the hardware at the OS level
            write_os_file(f"{left_pwm_dir}/enable", 0)
            write_os_file(f"{right_pwm_dir}/enable", 0)
            break

if __name__ == "__main__":
    main()