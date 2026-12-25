# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

# --- Version ------------------------------------------------------------
# libraries.cmake 4.0.163

# --- Version history ----------------------------------------------------
# v4.0.163: Library 7.1.100; THUMBNAILS_PUBLISHED_LIBRARY takes the published one
# v4.0.162: Initial release

include(FetchContent)
cmake_policy(SET CMP0135 NEW)  # the files of an archive get the time of the download

# The Chrono C++ library: the Preferences window with General and the keyboard shortcuts, the dialog boxes, the About
# window, the updates, the themes and the UI scaling. It comes from its own repository at the version below, so one clone
# of Chrono Thumbnails is enough to build it. Where the library's own folder stands beside the project folder, that folder
# is used instead, without a download. A build for people never does that: the folder may hold unfinished work.
option(THUMBNAILS_PUBLISHED_LIBRARY "Take the published Chrono C++ library, also when its folder stands beside this one" OFF)
set(library_address https://github.com/rob-vandenberg/chrono-cpp-library/archive/refs/tags/7.1.100.tar.gz)
set(THUMBNAILS_LIBRARY_ARCHIVE "" CACHE FILEPATH "That file, already fetched, where CMake itself may not use the network")
if(THUMBNAILS_LIBRARY_ARCHIVE)
    set(library_address "${THUMBNAILS_LIBRARY_ARCHIVE}")
endif()
FetchContent_Declare(chrono_cpp_library
    URL "${library_address}"
    URL_HASH SHA256=89951ab731d4abf8a7ad6b1e4523d907bb406df3e94f4a4ec8ed15c2cbe0e41b)
if(THUMBNAILS_PUBLISHED_LIBRARY)
    if(FETCHCONTENT_SOURCE_DIR_CHRONO_CPP_LIBRARY)
        message(FATAL_ERROR "This build takes the published Chrono C++ library, not the one in ${FETCHCONTENT_SOURCE_DIR_CHRONO_CPP_LIBRARY}.")
    endif()
elseif(NOT DEFINED FETCHCONTENT_SOURCE_DIR_CHRONO_CPP_LIBRARY AND EXISTS "${CMAKE_SOURCE_DIR}/../chrono-cpp-library/CMakeLists.txt")
    set(FETCHCONTENT_SOURCE_DIR_CHRONO_CPP_LIBRARY "${CMAKE_SOURCE_DIR}/../chrono-cpp-library")
endif()
FetchContent_MakeAvailable(chrono_cpp_library)
message(STATUS "Chrono C++ library: ${chrono_cpp_library_SOURCE_DIR}")

# zlib packs and unpacks the block behind a sheet. Every Linux system has it; Windows has none, but there Qt carries its own.
if(WIN32)
    find_package(Qt6 REQUIRED COMPONENTS ZlibPrivate)
    add_library(thumbnails_zlib ALIAS Qt6::ZlibPrivate)
else()
    find_package(ZLIB REQUIRED)
    add_library(thumbnails_zlib ALIAS ZLIB::ZLIB)
endif()
