#!/usr/bin/env python3
import rospy
import threading
import gpiod
from std_msgs.msg import Float32
import time

# gpiod チップ初期化
chip = gpiod.Chip("gpiochip4")

# モータ設定リスト
motors_config = [
    {
        'name': 'motor1_node',
        'IN1_pin': 'GPIO22',
        'IN2_pin': 'GPIO27',
        'PWM_pin': 'GPIO13',  # PWM 用も gpiod ライン
        'topic': 'motor1_speed'
    },
    {
        'name': 'motor2_node',
        'IN1_pin': 'GPIO23',
        'IN2_pin': 'GPIO24',
        'PWM_pin': 'GPIO12',
        'topic': 'motor2_speed'
    }
]

# モータ制御オブジェクト格納用
motors = []

# PWM 更新ループ制御
pwm_running = True
PWM_FREQ_HZ = 1000  # 1kHz

def pwm_thread():
    global pwm_running
    interval = 1.0 / PWM_FREQ_HZ
    while pwm_running:
        for m in motors:
            duty = m['duty']
            # PWM emulation: HIGH時間
            m['PWM_line'].set_value(1)
            time.sleep(interval * duty)
            m['PWM_line'].set_value(0)
            time.sleep(interval * (1 - duty))
        # CPU負荷軽減
        # rospy.sleep(0) は使わない（PWM emulation中は sleep）

def setup():
    global motors
    rospy.init_node("dual_motor_node")  # ここでノード初期化

    for cfg in motors_config:
        # GPIO ライン確保
        line1 = chip.find_line(cfg['IN1_pin'])
        line2 = chip.find_line(cfg['IN2_pin'])
        pwm_line = chip.find_line(cfg['PWM_pin'])

        line1.request(consumer=cfg['name'], type=gpiod.LINE_REQ_DIR_OUT, default_vals=[0])
        line2.request(consumer=cfg['name'], type=gpiod.LINE_REQ_DIR_OUT, default_vals=[0])
        pwm_line.request(consumer=cfg['name'], type=gpiod.LINE_REQ_DIR_OUT, default_vals=[0])

        line1.set_value(0)
        line2.set_value(0)
        pwm_line.set_value(0)

        motors.append({
            'name': cfg['name'],
            'line1': line1,
            'line2': line2,
            'PWM_line': pwm_line,
            'duty': 0.0,
            'topic': cfg['topic']
        })

def set_motor(motor, speed):
    duty = min(abs(speed), 1.0)
    motor['duty'] = duty

    if speed > 0:
        motor['line1'].set_value(1)
        motor['line2'].set_value(0)
    elif speed < 0:
        motor['line1'].set_value(0)
        motor['line2'].set_value(1)
    else:
        motor['line1'].set_value(0)
        motor['line2'].set_value(0)

def make_callback(motor):
    def callback(msg):
        rospy.loginfo("[%s] Motor speed command: %f", motor['name'], msg.data)
        set_motor(motor, msg.data)
    return callback

def listener():
    for m in motors:
        rospy.Subscriber(m['topic'], Float32, make_callback(m))
    rospy.spin()

if __name__ == "__main__":
    setup()
    t = threading.Thread(target=pwm_thread)
    t.start()
    try:
        listener()
    finally:
        pwm_running = False
        t.join()
        for m in motors:
            m['line1'].set_value(0)
            m['line2'].set_value(0)
            m['PWM_line'].set_value(0)
            m['line1'].release()
            m['line2'].release()
            m['PWM_line'].release()
        chip.close()
