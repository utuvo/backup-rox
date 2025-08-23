cmake_minimum_required(VERSION 3.10)
project(my_rober)

## 必要なパッケージの読み込み
find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
)

## パッケージの依存情報
catkin_package()

## インクルードディレクトリ
include_directories(
  ${catkin_INCLUDE_DIRS}
)

## 実行ファイルのビルド
catkin_install_python(PROGRAMS
  src/control_rober_joystick.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)
