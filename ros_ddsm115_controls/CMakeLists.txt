cmake_minimum_required(VERSION 3.0.2)
project(ros_ddsm115_controls)

find_package(catkin REQUIRED COMPONENTS
  roscpp
  std_msgs
  serial
)

catkin_package()

include_directories(
  ${catkin_INCLUDE_DIRS}
)

add_executable(ddsm115_driver_node src/ddsm115_driver_node.cpp)

target_link_libraries(ddsm115_driver_node
  ${catkin_LIBRARIES}
)

install(TARGETS ddsm115_driver_node
  RUNTIME DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)