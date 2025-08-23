#include <ros/ros.h>
#include <std_msgs/Int16.h>
#include <serial/serial.h>
#include <sstream>

serial::Serial ddsm_serial;
std::string port;
int baudrate;

// CRC-8/MAXIM計算
uint8_t calc_crc8_maxim(const uint8_t* data, size_t len) {
    uint8_t crc = 0;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (uint8_t j = 0; j < 8; ++j) {
            if (crc & 0x01)
                crc = (crc >> 1) ^ 0x8C;
            else
                crc >>= 1;
        }
    }
    return crc;
}

// 速度指令を指定IDで送信
void sendVelocityCommand(uint8_t motor_id, int16_t speed) {
    if (speed > 330) speed = 330;
    if (speed < -330) speed = -330;

    uint8_t packet[10] = {0};
    packet[0] = motor_id;
    packet[1] = 0x64; // 回転指令コマンド
    packet[2] = (speed >> 8) & 0xFF;
    packet[3] = speed & 0xFF;
    packet[4] = 0x00;
    packet[5] = 0x00;
    packet[6] = 0x0A; // 加速度時間
    packet[7] = 0xFF; // ブレーキなし
    packet[8] = 0x00;
    packet[9] = calc_crc8_maxim(packet, 9);

    if (ddsm_serial.isOpen()) {
        ddsm_serial.write(packet, 10);
        ROS_INFO("Sent speed command: %d rpm to motor ID: %d", speed, motor_id);
    } else {
        ROS_WARN("Serial port is not open");
    }
}
void cmdCallback(const std_msgs::Int16::ConstPtr& msg) {
    uint8_t id = 1;
    // 4台すべてに同じ速度指令を送る
    //for (uint8_t id = 1; id <= 4; ++id) //{
       sendVelocityCommand(id, msg->data);
    //}
}

void checkSerialData(const ros::TimerEvent&) {
    if (ddsm_serial.isOpen()) {
        if (ddsm_serial.available()) {
            std::string data = ddsm_serial.read(ddsm_serial.available());
            std::stringstream ss;
            for (auto c : data) {
                ss << std::hex << std::uppercase << (int)(uint8_t)c << " ";
            }
            ROS_INFO_STREAM("Received data (hex): " << ss.str());
        }
    }
}

int main(int argc, char** argv) {
    ros::init(argc, argv, "ddsm115_driver");
    ros::NodeHandle nh("~");

    nh.param<std::string>("port", port, "/dev/ttyAMA0");
    nh.param<int>("baudrate", baudrate, 115200);

    try {
        ddsm_serial.setPort(port);
        ddsm_serial.setBaudrate(baudrate);
        serial::Timeout to = serial::Timeout::simpleTimeout(1000);
        ddsm_serial.setTimeout(to);
        ddsm_serial.open();
    } catch (serial::IOException& e) {
        ROS_ERROR("Unable to open port %s", port.c_str());
        return -1;
    }

    if (!ddsm_serial.isOpen()) {
        ROS_ERROR("Serial port not open");
        return -1;
    }

    ROS_INFO("Serial port %s opened at %d baud", port.c_str(), baudrate);

    // 速度ループモードを4台すべてに送信
   // for (uint8_t id = 1; id <= 4; ++id) {
        uint8_t id = 1;
        uint8_t mode_cmd[10] = {id, 0xA0, 0,0,0,0,0,0,0, 0x02};
        mode_cmd[9] = calc_crc8_maxim(mode_cmd, 9);
        ddsm_serial.write(mode_cmd, 10);
        ROS_INFO("Sent mode set command (velocity loop) to motor ID %d", id);
        ros::Duration(0.05).sleep();
    //}

    ros::Subscriber sub = nh.subscribe<std_msgs::Int16>("/ddsm115/cmd", 10, cmdCallback);

    // ここでタイマーを作成（nhのスコープ内）
    ros::Timer timer = nh.createTimer(ros::Duration(0.1), checkSerialData);

    ros::spin();

    ddsm_serial.close();
    return 0;
}