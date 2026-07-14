cmake_minimum_required(VERSION 3.22.1 FATAL_ERROR)
project(highway-layer-panel)

if(POLICY CMP0100)
  cmake_policy(SET CMP0100 NEW)
endif()

set(CMAKE_AUTOMOC ON)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 6.4 COMPONENTS Core Gui Quick QuickControls2 REQUIRED)
find_package(gz-gui REQUIRED)
find_package(gz-transport REQUIRED)
find_package(gz-msgs REQUIRED)

qt_add_resources(PANEL_RESOURCES HighwayLayerPanel.qrc)

add_library(HighwayLayerPanel SHARED
  HighwayLayerPanel.cc
  HighwayLayerPanel.hh
  ${PANEL_RESOURCES}
)

target_link_libraries(HighwayLayerPanel
  gz-gui::gz-gui
  gz-transport::gz-transport
  gz-msgs::gz-msgs
  Qt6::Core
  Qt6::Gui
)
