#!/usr/bin/env python3
import rospy
from sensor_msgs.msg import Joy
from std_msgs.msg import Float32, Float32MultiArray
import serial
import threading
import json

class JoystickSerialController:
    def __init__(self):
        rospy.init_node('joystick_serial_controller')
        rospy.loginfo("ジョイスティック → シリアル JSON 送信ノードを起動しました。")

        # --- パラメータの取得 ---
        self.port = rospy.get_param('~port', '/dev/ttyACM0')
        self.baudrate = rospy.get_param('~baudrate', 115200)
        self.id_list = rospy.get_param('~motor_ids', [1, 2, 3, 4])  # モーターID（最大4つ）

        # --- ジョイスティック入力の初期値 ---
        self.linear_L1 = 0.0
        self.linear_R1 = 0.0
        self.linear_R2 = 0.0
        self.linear_x = 0.0
        self.linear_y = 0.0
        self.linear_batsu = 0
        self.linear_maru = 0
        self.linear_delta = 0
        self.linear_tetora = 0
        self.isdelta_pushed = False
        self.isline = False
        self.istetora_pushed = False
        self.isbatsu_pushed = False
        self.ismaru_pushed = False
        self.maru_push = 0
        self.batsu_push = 0
        self.tetora_push=0
        self.delta_push = 0

        # --- シリアルポートの設定 ---
        try:
            self.ser = serial.Serial(self.port, baudrate=self.baudrate, timeout=1)
            self.ser.setRTS(False)
            self.ser.setDTR(False)
            rospy.loginfo(f"[INFO] シリアルポート {self.port} に接続しました。")
        except serial.SerialException as e:
            rospy.logerr(f"[ERROR] シリアルポート接続失敗: {e}")
            self.ser = None
            return

        # --- ジョイスティックの購読とタイマー ---
        rospy.Subscriber('joy', Joy, self.joy_callback)
        rospy.Timer(rospy.Duration(0.01), self.timer_callback)  # 100Hz
        
        # colorのやつ
        rospy.Subscriber("line_sensors", Float32MultiArray, self.color_callback)
        self.right_color = 0.0
        self.left_color = 0.0

        # DCのやつ
        self.dc_cmd1 = rospy.Publisher("motor1_speed", Float32, queue_size=10)
        self.dc_cmd2 = rospy.Publisher("motor2_speed", Float32, queue_size=10)
        
        
        # --- シリアル受信スレッド（任意） ---
        threading.Thread(target=self.read_serial, daemon=True).start()

        rospy.on_shutdown(self.shutdown_callback)

    def joy_callback(self, joy_msg):
            self.linear_R2 = abs(joy_msg.axes[5]-1)
            self.linear_x = joy_msg.axes[6]
            self.linear_y = joy_msg.axes[7]
            self.linear_L1 = joy_msg.buttons[4]
            self.linear_R1 = joy_msg.buttons[5]

            self.linear_batsu = joy_msg.buttons[0]
            self.linear_maru = joy_msg.buttons[1]
            self.linear_delta = joy_msg.buttons[2]
            self.linear_tetora = joy_msg.buttons[3]

    def timer_callback(self, event):
        if self.ser is None or not self.ser.is_open:
            return

        self.cmd = [0,0,0,0]
        
        #下前へ
        if self.linear_batsu==1:
            data = -1.0
            self.dc_cmd1.publish(-data)
            self.dc_cmd2.publish(data)
        else :
            data =0.0
            self.dc_cmd1.publish(-data)
            self.dc_cmd2.publish(data)
        if self.linear_maru == 1:
            data = 1.0
            self.dc_cmd1.publish(-data)
            self.dc_cmd2.publish(data)
        else :
            data =0.0
            self.dc_cmd1.publish(-data)
            self.dc_cmd2.publish(data)
        # if self.linear_batsu == 1 and not self.isbatsu_pushed:
        #     rospy.loginfo("test")
        #     self.batsu_push = (self.batsu_push + 1) % 3
        #     self.isbatsu_pushed = True
        # elif self.linear_batsu == 0:
        #     self.isbatsu_pushed = False
        
        # match self.batsu_push:
        #     case 0:#N
        #         data = 0.0
        #         self.dc_cmd1.publish(data)
        #         self.dc_cmd2.publish(data)
        #     case 1:#下前へ#上挙げる
        #         data = -1.0
        #         self.dc_cmd1.publish(data)
        #         self.dc_cmd2.publish(data)
        #     case 2:#下後ろへ#上下げる
        #         data = 1.0
        #         self.dc_cmd1.publish(data)
        #         self.dc_cmd2.publish(data)
                
        # if self.linear_maru == 1 and not self.ismaru_pushed:
        #     self.maru_push = (self.maru_push + 1) % 3
        #     self.ismaru_pushed = True
        # elif self.linear_maru == 0:
        #     self.ismaru_pushed = False
        
        # match self.maru_push:
        #     case 0:#N
        #         data = 0.0
        #         self.dc_cmd2.publish(data)
        #     case 1:
        #         data = 1.0
        #         self.dc_cmd2.publish(data)
        #     case 2:
        #         data = -1.0
        #         self.dc_cmd2.publish(data)  
            
        if self.linear_delta == 1 and not self.isdelta_pushed:
            self.isdelta_pushed = True
            self.isline = not self.isline
            rospy.loginfo(f"[INFO] ライントレースモード {'ON' if self.isline else 'OFF'}")
        if self.linear_delta == 0:
            self.isdelta_pushed = False

        # tracer() と motor_commander() の呼び出し
        if self.isline:
            self.tracer()
        else:
            self.motor_commander()

            
        # --- モーターごとに個別にJSONコマンドを生成して送信 ---
        for i, motor_id in enumerate(self.id_list):
                
            json_msg = {
                "T": 10010,
                "id": motor_id,
                "cmd": int(self.cmd[i-1]),
                "act": 3
            }
          
            json_str = json.dumps(json_msg)
            try:
                self.ser.write(json_str.encode('utf-8') + b'\n')
                rospy.loginfo(f"[送信] {json_str}")
            except Exception as e:
                rospy.logerr(f"[ERROR] 送信失敗: {e}")

    def motor_commander(self):
        # --- 移動指令を生成 ---

        #前進
        if self.linear_y == 1 and self.linear_x == 0 and self.linear_L1 == 0 and self.linear_R1 == 0:
            self.cmd[0] = -float(self.linear_R2)*100
            self.cmd[1] = float(self.linear_R2)*100
            self.cmd[2] = -float(self.linear_R2)*100
            self.cmd[3] = float(self.linear_R2)*100

        #後退
        elif self.linear_y == -1 and self.linear_x == 0 and self.linear_L1 == 0 and self.linear_R1 == 0:
            self.cmd[0] = float(self.linear_R2)*100
            self.cmd[1] = -float(self.linear_R2)*100
            self.cmd[2] = float(self.linear_R2)*100
            self.cmd[3] = -float(self.linear_R2)*100
        #右
        elif self.linear_y == 0 and self.linear_x == 1 and self.linear_L1 == 0 and self.linear_R1 == 0:
            self.cmd[0] = -float(self.linear_R2)*100
            self.cmd[1] = float(self.linear_R2)*100
            self.cmd[2] = float(self.linear_R2)*100
            self.cmd[3] = -float(self.linear_R2)*100

        #左
        elif self.linear_y == 0 and self.linear_x == -1 and self.linear_L1 == 0 and self.linear_R1 == 0:
            self.cmd[0] = float(self.linear_R2)*100
            self.cmd[1] = -float(self.linear_R2)*100
            self.cmd[2] = -float(self.linear_R2)*100
            self.cmd[3] = float(self.linear_R2)*100
        #右旋回
        elif self.linear_y == 0 and self.linear_x == 0 and self.linear_L1 == 0 and self.linear_R1 == 1:
            self.cmd[0] = float(self.linear_R2)*100
            self.cmd[1] = float(self.linear_R2)*100
            self.cmd[2] = float(self.linear_R2)*100
            self.cmd[3] = float(self.linear_R2)*100
        #左旋回
        elif self.linear_y == 0 and self.linear_x == 0 and self.linear_L1 == 1 and self.linear_R1 == 0:
            self.cmd[0] = -float(self.linear_R2)*100
            self.cmd[1] = -float(self.linear_R2)*100
            self.cmd[2] = -float(self.linear_R2)*100
            self.cmd[3] = -float(self.linear_R2)*100
        #N
        else:
            self.cmd[0] = 0
            self.cmd[1] = 0
            self.cmd[2] = 0
            self.cmd[3] = 0
    
    def tracer(self):
        threshold = 35
        diff = self.left_color - self.right_color

        if not hasattr(self, 'turn_forward_counter'):
            self.turn_forward_counter = 0

        # turn_forward_counter > 0 の場合は直進優先
        if self.turn_forward_counter > 0:
            self.cmd = [-50, 50, -50, 50]
            self.turn_forward_counter -= 1
            return

        # ライントレース判定
        if self.left_color < threshold and self.right_color < threshold:
            self.cmd = [-50, 50, -50, 50]  # 前進
        elif diff > 10:
            self.cmd = [-50, -50, -50, -50]  # 左旋回
            self.turn_forward_counter = 5
        elif diff < -10:
            self.cmd = [50, 50, 50, 50]  # 右旋回
            self.turn_forward_counter = 5
        else:
            self.cmd = [0, 0, 0, 0]  # 停止

    def color_callback(self, col_msg):
        # センサーの値を受け取る
        self.right_color = col_msg.data[0]
        self.left_color = col_msg.data[1]
    
    def read_serial(self):
        if self.ser is None:
            return
        try:
            while not rospy.is_shutdown():
                data = self.ser.readline().decode('utf-8', errors='ignore')
                if data:
                    rospy.loginfo(f"[受信] {data.strip()}")
        except Exception as e:
            rospy.logerr(f"[ERROR] 受信失敗: {e}")

    def shutdown_callback(self):
        rospy.loginfo("停止中... 全モーターを停止します")
        if self.ser and self.ser.is_open:
            try:
                for motor_id in self.id_list:
                    stop_msg = {
                        "T": 10010,
                        "id": motor_id,
                        "cmd": 0,
                        "act": 3
                    }
                    self.ser.write(json.dumps(stop_msg).encode('utf-8') + b'\n')
            except Exception as e:
                rospy.logerr(f"[ERROR] 停止コマンド送信失敗: {e}")
            self.ser.close()
            rospy.loginfo("シリアルポートを閉じました。")

if __name__ == '__main__':
    try:
        JoystickSerialController()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass