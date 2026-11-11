#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# chrono-thumbnails.sh 0.0.33
# --- Version history ----------------------------------------------------
# v0.0.33: Initial: starts Chrono Thumbnails from the project's virtual environment
#
# Starts Chrono Thumbnails from anywhere: ./chrono-thumbnails.sh
# Uses .venv/bin on Linux and .venv/Scripts on Windows (Git Bash).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

if [ -x ".venv/bin/chrono-thumbnails" ]; then
    exec ".venv/bin/chrono-thumbnails" "$@"
elif [ -x ".venv/Scripts/chrono-thumbnails.exe" ]; then
    exec ".venv/Scripts/chrono-thumbnails.exe" "$@"
fi

echo "Chrono Thumbnails is not installed in $ROOT/.venv" >&2
exit 1
