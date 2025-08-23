#!/usr/bin/env python3
import rospy
import subprocess
import time
from std_msgs.msg import Float32

# GPIOピン番号 (BCM)
IN1 = 17
IN2 = 27
ENA = 22  # PWMピン

# PWM制御用
PWM_FREQ = 1000  # Hz
PWM_RES = 100    # 0~100% duty cycle
PWM_INTERVAL = 1.0 / PWM_FREQ

pwm_duty = 0
pwm_running = True

def pwm_thread():
    global pwm_duty, pwm_running
    while pwm_running:
        if pwm_duty > 0:
            subprocess.run(["gpioset", "gpiochip4", f"{ENA}=1"])
            time.sleep(PWM_INTERVAL * pwm_duty / PWM_RES)
            subprocess.run(["gpioset", "gpiochip4", f"{ENA}=0"])
            time.sleep(PWM_INTERVAL * (PWM_RES - pwm_duty) / PWM_RES)
        else:
            subprocess.run(["gpioset", "gpiochip4", f"{ENA}=0"])
            time.sleep(PWM_INTERVAL)

def setup():
    # 出力モードに設定
    subprocess.run(["gpiodetect"])  # チップ確認用（無くてもOK）
    subprocess.run(["gpioset", "gpiochip4", f"{IN1}=0"])
    subprocess.run(["gpioset", "gpiochip4", f"{IN2}=0"])
    subprocess.run(["gpioset", "gpiochip4", f"{ENA}=0"])

def set_motor(speed):
    global pwm_duty
    duty = int(min(abs(speed) * 100, 100))
    pwm_duty = duty
    if speed > 0:
        subprocess.run(["gpioset", "gpiochip4", f"{IN1}=1"])
        subprocess.run(["gpioset", "gpiochip4", f"{IN2}=0"])
    elif speed < 0:
        subprocess.run(["gpioset", "gpiochip4", f"{IN1}=0"])
        subprocess.run(["gpioset", "gpiochip4", f"{IN2}=1"])
    else:
        subprocess.run(["gpioset", "gpiochip4", f"{IN1}=0"])
        subprocess.run(["gpioset", "gpiochip4", f"{IN2}=0"])

def callback(msg):
    rospy.loginfo("Motor speed command: %f", msg.data)
    set_motor(msg.data)

def listener():
    rospy.init_node('motor_driver')
    rospy.Subscriber("motor_speed", Float32, callback)
    rospy.spin()

if __name__ == "__main__":
    import threading
    setup()
    t = threading.Thread(target=pwm_thread)
    t.start()
    try:
        listener()
    finally:
        pwm_running = False
        t.join()
        subprocess.run(["gpioset", "gpiochip4", f"{IN1}=0"])
        subprocess.run(["gpioset", "gpiochip4", f"{IN2}=0"])
        subprocess.run(["gpioset", "gpiochip4", f"{ENA}=0"])