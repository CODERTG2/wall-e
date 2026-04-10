import os
import sys
import tty
import termios
import time

# --- OS HARDWARE PATHS ---
LEFT_CHIP = "/sys/class/pwm/pwmchip0"
LEFT_CHAN = 0
RIGHT_CHIP = "/sys/class/pwm/pwmchip1"
RIGHT_CHAN = 0

# --- PULSE MATH (Nanoseconds) ---
PERIOD_NS = 20000000  
NEUTRAL_NS = 1500000  
FWD_NS = 1650000      
REV_NS = 1350000      

def write_os_file(path, value):
    """Writes a value directly to a Linux system file."""
    try:
        with open(path, 'w') as f:
            f.write(str(value))
    except Exception as e:
        print(f"\n[!] Error writing to {path}: {e}")
        sys.exit(1)

def setup_pwm(chip, channel):
    """Safely configures the pin by turning it off before making changes."""
    pwm_dir = f"{chip}/pwm{channel}"
    
    # 1. Export the pin if it isn't open yet
    if not os.path.exists(pwm_dir):
        write_os_file(f"{chip}/export", channel)
        time.sleep(0.2)
        
    # 2. THE LOCK PICK: Turn the pin OFF so Linux lets us change the settings
    write_os_file(f"{pwm_dir}/enable", 0)
    time.sleep(0.1)
    
    # 3. Configure the signal properly
    write_os_file(f"{pwm_dir}/polarity", "normal")
    write_os_file(f"{pwm_dir}/period", PERIOD_NS)
    write_os_file(f"{pwm_dir}/duty_cycle", NEUTRAL_NS)
    
    # 4. Turn it back on
    write_os_file(f"{pwm_dir}/enable", 1)
    
    return pwm_dir

def set_motors(left_dir, right_dir, left_val, right_val):
    write_os_file(f"{left_dir}/duty_cycle", left_val)
    write_os_file(f"{right_dir}/duty_cycle", right_val)

def getch():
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
    
    set_motors(left_pwm_dir, right_pwm_dir, NEUTRAL_NS, NEUTRAL_NS)
    print("Talons armed (1.5ms sent). Wait 2 seconds for solid orange lights...")
    time.sleep(2)
    
    print("\n--- Wall-E Keyboard Control ---")
    print("Controls: [1] Fwd | [2] Rev | [3] Left | [4] Right | [Space] STOP | [q] Quit")
    print("-------------------------------\n")

    while True:
        char = getch()
        
        # INVERTED DRIVE LOGIC (Right Motor needs to be inverted)
        
        if char == '1':
            print("Action: FORWARD\r")
            # Left goes normal FWD. Right needs REV to physically spin forward.
            set_motors(left_pwm_dir, right_pwm_dir, FWD_NS, REV_NS)
            
        elif char == '2':
            print("Action: REVERSE\r")
            # Left goes normal REV. Right needs FWD to physically spin backward.
            set_motors(left_pwm_dir, right_pwm_dir, REV_NS, FWD_NS)
            
        elif char == '3':
            print("Action: LEFT (Spin in place)\r")
            # Left goes backward (REV). Right goes forward (REV).
            set_motors(left_pwm_dir, right_pwm_dir, REV_NS, REV_NS)
            
        elif char == '4':
            print("Action: RIGHT (Spin in place)\r")
            # Left goes forward (FWD). Right goes backward (FWD).
            set_motors(left_pwm_dir, right_pwm_dir, FWD_NS, FWD_NS)
            
        elif char == ' ':
            print("Action: STOP\r")
            set_motors(left_pwm_dir, right_pwm_dir, NEUTRAL_NS, NEUTRAL_NS)
            
        elif char.lower() == 'q':
            print("Shutting down and disarming motors...\r")
            set_motors(left_pwm_dir, right_pwm_dir, NEUTRAL_NS, NEUTRAL_NS)
            time.sleep(0.5)
            write_os_file(f"{left_pwm_dir}/enable", 0)
            write_os_file(f"{right_pwm_dir}/enable", 0)
            break

if __name__ == "__main__":
    main()