cmake_minimum_required(VERSION 3.0.2)
project(drivertest)

## Find catkin macros and libraries
find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
)

## Declare a catkin package
catkin_package()

## Install Python src
catkin_install_python(PROGRAMS
  src/driver_test.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)