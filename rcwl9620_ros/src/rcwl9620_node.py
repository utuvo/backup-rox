#!/usr/bin/env python3
import rospy
from std_msgs.msg import Float32
import gpiod
import time

usleep = lambda x:time.sleep(x/1000000.0)

GPIO_ECHO = 'GPIO18'
GPIO_TRIG = 'GPIO19' 

TEMPERATURE = 24

chip = gpiod.Chip('gpiochip4',gpiod.Chip.OPEN_BY_NAME)
echo = chip.find_line(GPIO_ECHO)
trig = chip.find_line(GPIO_TRIG)  

def pulseIn(pin,level=1,timeout=1.0):
    start_time = time.time()
    while pin.get_value() != level:
        if(time.time()-start_time)>timeout:
            return -1
    pulse_start = time.time()
    
    while pin.get_value() == level:
        if(time.time()-pulse_start) > timeout:
            return -1
    pulse_end=time.time()
    return (pulse_end - pulse_start)
        

def main():
    rospy.init_node('rcwl9620_node', anonymous=True)
    pub = rospy.Publisher('/rcwl9620/distance', Float32, queue_size=10)
  
    echo.request(consumer='rcwl_node',type=gpiod.LINE_REQ_DIR_IN)
    trig.request(consumer='rcwl_node',type=gpiod.LINE_REQ_DIR_OUT)
    rate = rospy.Rate(100)  # 100 Hz
    while not rospy.is_shutdown():
        try:
            trig.set_value(0)
            trig.set_value(1)
            usleep(10) #TTL
            trig.set_value(0)
            data = pulseIn(echo)
            if(data != -1):
                distance = data * (331.45 + 0.61 * TEMPERATURE) / 2
            else :
                raise TimeoutError("UltraSonicProcess Timeouted")
            msg = Float32()
            msg.data = distance   # m 単位に変換
            pub.publish(msg)
            rospy.loginfo("Distance: %.3f m" % msg.data)
        except Exception as e:
            rospy.logwarn("GPIO read error: %s", e)
        rate.sleep()

if __name__ == '__main__':
    try:
        main()
    except rospy.ROSInterruptException:
        pass
    finally:
        echo.release()
        trig.release()
