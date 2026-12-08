#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# package-check.sh 2.0.114

# --- Version history ----------------------------------------------------
# v2.0.114: Initial release: Noto Sans Mono, the default font of the header, and its licence are in the installed package

# Runs in every test container of build.sh, as an ordinary person, after the package is installed (G-18.7).
set -euo pipefail
FONTS=/opt/chrono-thumbnails/chrono_thumbnails/ui/fonts
for file in NotoSansMono-Regular.ttf NotoSansMono-Bold.ttf OFL-NotoSansMono.txt; do
    [[ -s "$FONTS/$file" ]] || { echo "package-check: $FONTS/$file is missing."; exit 1; }
done
echo "package-check: Noto Sans Mono, regular and bold, and its licence are in the program folder."
