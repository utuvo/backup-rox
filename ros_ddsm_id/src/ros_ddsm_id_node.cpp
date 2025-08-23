#include <ros/ros.h>
#include <serial/serial.h>

serial::Serial ddsm_serial;

// モーターID設定用パケット作成（10バイト）
void sendSetIDCommand(uint8_t new_id) {
    uint8_t packet[10] = {0xAA, 0x55, 0x53, new_id, 0, 0, 0, 0, 0, 0};

    for (int i = 0; i < 5; ++i) {
        ddsm_serial.write(packet, 10);
        ROS_INFO("Sent ID set command #%d to set ID to %d", i + 1, new_id);
        ros::Duration(0.05).sleep();
    }
}

int main(int argc, char** argv) {
    ros::init(argc, argv, "ddsm_id_setter");
    ros::NodeHandle nh("~");

    std::string port;
    int baudrate, new_id;
    nh.param<std::string>("port", port, "/dev/ttyACM0");
    nh.param<int>("baudrate", baudrate, 115200);
    nh.param<int>("new_id", new_id, 1);  // 1〜255の範囲

    if (new_id < 1 || new_id > 255) {
        ROS_ERROR("Invalid ID: %d (must be 1-255)", new_id);
        return -1;
    }

    try {
    ddsm_serial.setPort(port);
    ddsm_serial.setBaudrate(baudrate);

    serial::Timeout timeout = serial::Timeout::simpleTimeout(1000);
    ddsm_serial.setTimeout(timeout);

    ddsm_serial.open();
} catch (serial::IOException& e) {
    ROS_ERROR("Unable to open serial port %s", port.c_str());
    return -1;
}

    if (!ddsm_serial.isOpen()) {
        ROS_ERROR("Serial port not open");
        return -1;
    }

    ROS_INFO("Serial port %s opened. Setting motor ID to %d", port.c_str(), new_id);
    sendSetIDCommand(static_cast<uint8_t>(new_id));
    ROS_INFO("Done. Please power cycle the motor to apply new ID.");

    ddsm_serial.close();
    return 0;
}