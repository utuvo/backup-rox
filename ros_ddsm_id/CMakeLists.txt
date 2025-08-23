cmake_minimum_required(VERSION 3.0.2)
project(ros_ddsm_id)

## 必要なパッケージの読み込み
find_package(catkin REQUIRED COMPONENTS
  roscpp
  serial
)

## パッケージの依存情報
catkin_package()

## インクルードディレクトリ
include_directories(
  ${catkin_INCLUDE_DIRS}
)

## 実行ファイルのビルド
add_executable(ddsm_id_node src/ros_ddsm_id_node.cpp)

## リンクライブラリの指定
target_link_libraries(ddsm_id_node
  ${catkin_LIBRARIES}
)

## インストール設定
install(TARGETS ddsm_id_node
  RUNTIME DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)