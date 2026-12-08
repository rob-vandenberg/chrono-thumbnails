#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# install.sh 1.2.86
# --- Version history ----------------------------------------------------
# v1.2.86: The icon is art/chrono-thumbnails.svg, the application icon (G-51)
# v0.0.51: The icon comes from src/chrono_thumbnails/ui/resources/icons/, part of the project (D-021)
# v0.0.34: Initial: makes the menu entry of Chrono Thumbnails with its SVG icon
#
# Makes the menu entry of Chrono Thumbnails for the current user: ./install.sh
# The entry starts chrono-thumbnails.sh in this folder and uses art/chrono-thumbnails.svg
# as its icon.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
ICON="$ROOT/art/chrono-thumbnails.svg"
START="$ROOT/chrono-thumbnails.sh"
MENU="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ENTRY="$MENU/chrono-thumbnails.desktop"

if [ ! -f "$ICON" ]; then
    echo "The icon $ICON is missing; no menu entry made" >&2
    exit 1
fi
if [ ! -x "$START" ]; then
    echo "The start script $START is missing; no menu entry made" >&2
    exit 1
fi

mkdir -p "$MENU"
cat > "$ENTRY" <<EOF
[Desktop Entry]
Type=Application
Name=Chrono Thumbnails
Comment=Thumbnail sheets of whole folders of videos
Exec="$START"
Icon=$ICON
Categories=AudioVideo;Video;
Terminal=false
StartupNotify=true
StartupWMClass=chrono-thumbnails
EOF

if command -v update-desktop-database > /dev/null; then
    update-desktop-database "$MENU" > /dev/null 2>&1 || true
fi
echo "Menu entry made: $ENTRY"
