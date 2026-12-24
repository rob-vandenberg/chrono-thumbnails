# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

# --- Version ------------------------------------------------------------
# libraries.cmake 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release

include(FetchContent)
cmake_policy(SET CMP0135 NEW)  # the files of an archive get the time of the download

# The Chrono C++ library: the Preferences window with General and the keyboard shortcuts, the dialog boxes, the About
# window, the updates, the themes and the UI scaling. It comes from its own repository at the version below, so one clone
# of Chrono Thumbnails is enough to build it. Where the library's own folder stands beside the project folder, that folder
# is used instead, without a download.
FetchContent_Declare(chrono_cpp_library
    URL https://github.com/rob-vandenberg/chrono-cpp-library/archive/refs/tags/7.1.98.tar.gz
    URL_HASH SHA256=c58ddba05111c3de1fd385958223676945bdbd67aa13d50f370280d09496c1c0)
if(NOT DEFINED FETCHCONTENT_SOURCE_DIR_CHRONO_CPP_LIBRARY AND EXISTS "${CMAKE_SOURCE_DIR}/../chrono-cpp-library/CMakeLists.txt")
    set(FETCHCONTENT_SOURCE_DIR_CHRONO_CPP_LIBRARY "${CMAKE_SOURCE_DIR}/../chrono-cpp-library")
endif()
FetchContent_MakeAvailable(chrono_cpp_library)

# zlib packs and unpacks the block behind a sheet. Every Linux system has it; Windows has none, but there Qt carries its own.
if(WIN32)
    find_package(Qt6 REQUIRED COMPONENTS ZlibPrivate)
    add_library(thumbnails_zlib ALIAS Qt6::ZlibPrivate)
else()
    find_package(ZLIB REQUIRED)
    add_library(thumbnails_zlib ALIAS ZLIB::ZLIB)
endif()
