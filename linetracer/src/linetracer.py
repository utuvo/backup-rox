#!/usr/bin/env python
import rospy
from sensor_msgs.msg import Joy
from std_msgs.msg import Float32MultiArray

class LineTraceNode:
    def __init__(self):
        rospy.init_node("linetrace_node")
        rospy.loginfo("Starting LineTraceNode as linetrace_node.")

        rospy.Subscriber("line_sensors", Float32MultiArray, self.color_callback)
        self.joy_pub = rospy.Publisher("joy", Joy, queue_size=10)

        # 初期値
        self.right_color = 0.0
        self.left_color = 0.0

        rospy.Timer(rospy.Duration(0.05), self.tracer)  # 20Hz で制御

    def color_callback(self, col_msg):
        # センサーの値を受け取る
        self.right_color = col_msg.data[0]
        self.left_color = col_msg.data[1]

    def tracer(self, event):
        """
        簡単なライントレース:
        - 黒線上（明度が低い）を基準に左右を比較
        - 差に応じて左右旋回指令を生成
        """
        joy_msg = Joy()
        joy_msg.axes = [0.0]*8   # PSコントローラ互換の仮定
        joy_msg.buttons = [0]*12

        threshold = 2000  # 明度のしきい値（要調整）
        diff = self.left_color - self.right_color

        if self.left_color < threshold and self.right_color < threshold:
            # 両方黒 → 前進
            joy_msg.axes[7] = 1.0
        elif diff > 100:  
            # 左が暗い → 左に寄る
            joy_msg.buttons[4] = 1  # L1
        elif diff < -100: 
            # 右が暗い → 右に寄る
            joy_msg.buttons[5] = 1  # R1
        else:
            # 何もない → 停止
            joy_msg.axes[7] = 0.0

        self.joy_pub.publish(joy_msg)


if __name__ == "__main__":
    try:
        LineTraceNode()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
