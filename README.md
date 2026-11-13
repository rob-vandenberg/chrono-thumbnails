# Chrono Thumbnails

An open-source program for Linux and Windows that makes thumbnail sheets of video files: one image per video with its details and a grid of
frames. It works through whole folders and works out the grid per video from its length and shape.

Status: in development; version 0.0.55 makes sheets with the Automatic grid on Linux and Windows.

Start: `chrono-thumbnails.sh` (Linux) or `chrono-thumbnails.bat` (Windows) after `pip install -e .` in a virtual environment
`.venv`. `install.sh` makes the Linux menu entry, `install.ps1` the Windows Start menu shortcut.

Needs Python 3.14, PySide6, ffmpeg and ffprobe.

Licence: AGPL-3.0-only.
