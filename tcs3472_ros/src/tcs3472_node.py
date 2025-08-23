#!/usr/bin/env python3
import rospy
import board
import busio
import adafruit_tca9548a
import adafruit_tcs34725
from std_msgs.msg import Float32MultiArray

def read_sensor():
    rospy.init_node("read_sensor_node", anonymous=True)
    pub = rospy.Publisher("line_sensors", Float32MultiArray, queue_size=10)
    rate = rospy.Rate(100)  # 20Hzで出力

    # I2Cバス初期化
    i2c = busio.I2C(board.SCL, board.SDA)
    tca = adafruit_tca9548a.TCA9548A(i2c)

    # センサ初期化（例: チャンネル0と1を使用）
    sensors = [
        adafruit_tcs34725.TCS34725(tca[0]),
        adafruit_tcs34725.TCS34725(tca[1])
    ]

    # ゲイン・積分時間を設定（調整可）
    for s in sensors:
        s.integration_time = 100
        s.gain = 4

    while not rospy.is_shutdown():
        values = []
        for s in sensors:
            # TCS3472の "lux" を利用（明度に相当）
            lux = s.lux if s.lux is not None else 0.0
            values.append(lux)

        rospy.loginfo("0:%f,1:%f",values[0],values[1])
        
        msg = Float32MultiArray(data=values)
        pub.publish(msg)

        rate.sleep()

if __name__ == "__main__":
    try:
        read_sensor()
    except rospy.ROSInterruptException:
        pass
