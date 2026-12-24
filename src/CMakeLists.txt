# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

# --- Version ------------------------------------------------------------
# src/CMakeLists.txt 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release

# The layers, each on top of the one before: core and config without a window or a process, then engine, then ui.
# Only ui and app link Qt Widgets, so a window in a lower layer does not build.
file(GLOB core_files CONFIGURE_DEPENDS core/*.cpp core/*.h)
qt_add_library(thumbnails_core STATIC ${core_files})
target_include_directories(thumbnails_core PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}")
target_link_libraries(thumbnails_core PUBLIC Qt6::Core Qt6::Gui PRIVATE thumbnails_zlib)
target_compile_definitions(thumbnails_core PUBLIC THUMBNAILS_VERSION="${PROJECT_VERSION}")
thumbnails_strict_warnings(thumbnails_core)

file(GLOB config_files CONFIGURE_DEPENDS config/*.cpp config/*.h)
qt_add_library(thumbnails_config STATIC ${config_files})
target_link_libraries(thumbnails_config PUBLIC thumbnails_core)
thumbnails_strict_warnings(thumbnails_config)

file(GLOB engine_files CONFIGURE_DEPENDS engine/*.cpp engine/*.h)
qt_add_library(thumbnails_engine STATIC ${engine_files})
target_link_libraries(thumbnails_engine PUBLIC thumbnails_config)
thumbnails_strict_warnings(thumbnails_engine)

file(GLOB drawing_files CONFIGURE_DEPENDS drawing/*.cpp drawing/*.h)
qt_add_library(thumbnails_drawing STATIC ${drawing_files})
target_link_libraries(thumbnails_drawing PUBLIC thumbnails_engine)
thumbnails_strict_warnings(thumbnails_drawing)

file(GLOB ui_files CONFIGURE_DEPENDS ui/*.cpp ui/*.h)
qt_add_library(thumbnails_ui STATIC ${ui_files})
target_link_libraries(thumbnails_ui PUBLIC thumbnails_drawing chrono_cpp Qt6::Widgets Qt6::Svg Qt6::Network)
thumbnails_strict_warnings(thumbnails_ui)
qt_add_resources(thumbnails_ui "thumbnails_look" PREFIX "/" BASE chrono_thumbnails/ui/resources
    FILES chrono_thumbnails/ui/resources/icons/cogwheel.svg)
qt_add_resources(thumbnails_ui "thumbnails_themes" PREFIX "/ui-themes" BASE ui/themes
    FILES ui/themes/ui-theme-dark.json ui/themes/ui-theme-light.json)
qt_add_resources(thumbnails_ui "thumbnails_art" PREFIX "/" BASE "${PROJECT_SOURCE_DIR}"
    FILES "${PROJECT_SOURCE_DIR}/art/chrono-thumbnails.svg")
# The fonts a sheet can use on every computer. The Japanese ones are large and stand beside the program (D-033)
file(GLOB sheet_fonts CONFIGURE_DEPENDS "${PROJECT_SOURCE_DIR}/fonts/*.ttf")
qt_add_resources(thumbnails_ui "thumbnails_fonts" PREFIX "/fonts" BASE "${PROJECT_SOURCE_DIR}/fonts" FILES ${sheet_fonts})
thumbnails_add_translations(thumbnails_ui)

qt_add_executable(chrono-thumbnails app/main.cpp)
target_link_libraries(chrono-thumbnails PRIVATE thumbnails_ui)
thumbnails_strict_warnings(chrono-thumbnails)
# At the path the project's own check knows this font file by (Q231)
set(japanese_fonts "${PROJECT_SOURCE_DIR}/src/chrono_thumbnails/ui/fonts/NotoSansJP-Regular.otf" "${PROJECT_SOURCE_DIR}/src/chrono_thumbnails/ui/fonts/NotoSansJP-Bold.otf")
add_custom_command(TARGET chrono-thumbnails POST_BUILD
    COMMAND "${CMAKE_COMMAND}" -E make_directory "$<TARGET_FILE_DIR:chrono-thumbnails>/fonts"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different ${japanese_fonts} "$<TARGET_FILE_DIR:chrono-thumbnails>/fonts"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${PROJECT_SOURCE_DIR}/LICENSE" "$<TARGET_FILE_DIR:chrono-thumbnails>/LICENSE"
    VERBATIM)

set_target_properties(chrono-thumbnails PROPERTIES WIN32_EXECUTABLE ON)  # on Windows without a console beside it
if(WIN32)
    include("${PROJECT_SOURCE_DIR}/cmake/windows_program.cmake")
    thumbnails_make_windows_program(chrono-thumbnails)
endif()

install(TARGETS chrono-thumbnails RUNTIME DESTINATION .)
install(FILES "${PROJECT_SOURCE_DIR}/LICENSE" DESTINATION .)
install(FILES ${japanese_fonts} DESTINATION fonts)
