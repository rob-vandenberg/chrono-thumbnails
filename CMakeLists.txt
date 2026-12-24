# SPDX-License-Identifier: AGPL-3.0-only
# Chrono Thumbnails, a program that makes thumbnail sheets of video files.
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

cmake_minimum_required(VERSION 3.24)
project(chrono-thumbnails VERSION 4.0.162 LANGUAGES C CXX)

# --- Version ------------------------------------------------------------
# CMakeLists.txt 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release in C++, converted from the Python version 3.1.161

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release)
endif()
# The program and the tests stand side by side in the build folder, next to the files the program reads while it runs.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}")
if(MSVC)
    # The source files are UTF-8; <windows.h> takes the names min and max otherwise
    add_compile_options(/utf-8 /bigobj)
    add_compile_definitions(NOMINMAX WIN32_LEAN_AND_MEAN)
endif()

find_package(Qt6 6.8 REQUIRED COMPONENTS Core Gui LinguistTools Network Svg Widgets)
set(CMAKE_AUTOMOC ON)

include(cmake/libraries.cmake)
include(cmake/warnings.cmake)
include(cmake/translations.cmake)
add_subdirectory(src)

include(CTest)
if(BUILD_TESTING)
    find_package(Qt6 6.8 REQUIRED COMPONENTS Test)
    add_subdirectory(tests)
endif()
