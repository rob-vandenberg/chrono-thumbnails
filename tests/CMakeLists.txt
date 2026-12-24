# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

# --- Version ------------------------------------------------------------
# tests/CMakeLists.txt 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release

# A screen of full HD without a window in sight; on Windows Qt cannot read a path with a drive there, so its own of 800 x 800
set(THUMBNAILS_TEST_SCREEN "offscreen")
if(NOT WIN32)
    string(APPEND THUMBNAILS_TEST_SCREEN ":configfile=${CMAKE_CURRENT_SOURCE_DIR}/data/screen.json")
endif()

function(thumbnails_test name)
    qt_add_executable(${name} ${name}.cpp)
    set_target_properties(${name} PROPERTIES WIN32_EXECUTABLE OFF)
    target_link_libraries(${name} PRIVATE ${ARGN} Qt6::Test)
    thumbnails_strict_warnings(${name})
    add_test(NAME ${name} COMMAND ${name})
    set_tests_properties(${name} PROPERTIES TIMEOUT 20 ENVIRONMENT "QT_QPA_PLATFORM=${THUMBNAILS_TEST_SCREEN}")
endfunction()

# What the Python version 3.1.161 calculated, written by the version itself
thumbnails_test(test_python_values thumbnails_engine)
qt_add_resources(test_python_values "python_values" PREFIX "/data" BASE data FILES data/python_values.json)

thumbnails_test(test_config thumbnails_config)
thumbnails_test(test_engine thumbnails_drawing Qt6::Network)
thumbnails_test(test_sheets thumbnails_drawing)
thumbnails_test(test_windows thumbnails_ui)
