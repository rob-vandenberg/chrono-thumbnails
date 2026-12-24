# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

# --- Version ------------------------------------------------------------
# warnings.cmake 4.0.162

# --- Version history ----------------------------------------------------
# v4.0.162: Initial release

# Warnings are errors in every target of our own, so a clean build is checked by the build itself.
function(thumbnails_strict_warnings target)
    if(MSVC)
        target_compile_options(${target} PRIVATE /W4 /WX)
    else()
        target_compile_options(${target} PRIVATE -Wall -Wextra -Wpedantic -Werror
            # g++ sees a text of Qt inside a std::variant as never set, where another kind of value is held: shown, but no fault
            $<$<CXX_COMPILER_ID:GNU>:-Wno-error=maybe-uninitialized>)
    endif()
endfunction()
