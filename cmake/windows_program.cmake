# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg

# What makes the program one of Windows: its own icon and its version in the file.
# --- Version ------------------------------------------------------------
# cmake/windows_program.cmake 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release

function(thumbnails_make_windows_program target)
    # The icon is made from art/chrono-thumbnails.svg at every build: no .ico is kept
    add_executable(windows_icon ${CMAKE_SOURCE_DIR}/cmake/windows_icon.cpp)
    target_link_libraries(windows_icon PRIVATE Qt6::Gui Qt6::Svg)
    set(icon ${CMAKE_BINARY_DIR}/chrono-thumbnails.ico)
    add_custom_command(OUTPUT ${icon}
        COMMAND ${CMAKE_COMMAND} -E env --modify PATH=path_list_prepend:$<SHELL_PATH:$<TARGET_FILE_DIR:Qt6::Core>>
                $<TARGET_FILE:windows_icon> ${CMAKE_SOURCE_DIR}/art/chrono-thumbnails.svg ${icon}
        DEPENDS windows_icon ${CMAKE_SOURCE_DIR}/art/chrono-thumbnails.svg
        COMMENT "Making the icon of the program" VERBATIM)
    configure_file(${CMAKE_SOURCE_DIR}/packaging/chrono-thumbnails.rc.in ${CMAKE_BINARY_DIR}/chrono-thumbnails.rc @ONLY)
    set_source_files_properties(${CMAKE_BINARY_DIR}/chrono-thumbnails.rc PROPERTIES OBJECT_DEPENDS ${icon})
    target_sources(${target} PRIVATE ${CMAKE_BINARY_DIR}/chrono-thumbnails.rc ${icon})
endfunction()
