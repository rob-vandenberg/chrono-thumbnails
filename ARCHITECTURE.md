# Architecture

## 1. Overview

Per video: read its properties (ffprobe), work out the frame positions, take the frames (ffmpeg), draw the sheet. Several videos are
worked on at the same time (D-011).

## 2. Layers

A module imports only from its own layer or a lower one; only `ui` imports PySide6. `tests/test_layers.py` enforces it.

| Layer | Holds |
|---|---|
| `ui` | The windows: the file list, the queue, the profile editor, the preview (step 2 onwards) |
| `engine` | Everything that starts a process or touches files: ffprobe, ffmpeg, the file list, the parallel jobs |
| `config` | The profile file (step 2) |
| `core` | Pure logic without processes or files: the properties of a video, the frame positions, later the grid |

## 3. Modules

| Module | Responsibility |
|---|---|
| `core/videoinfo.py` | The properties of one video from ffprobe's JSON: length, size, pixel shape, rotation, codecs, bitrate, frame rate |
| `core/positions.py` | Where the frames are taken (D-003, step 6) |
| `engine/tools.py` | One call of ffprobe or ffmpeg with a time limit; every failure becomes a ToolError |
| `engine/probe.py` | Reads one video's properties |
| `engine/grab.py` | Takes one frame, upright, at the asked size, as raw RGB |
| `engine/videoframes.py` | All frames of one video: probe, positions, frames |
| `engine/filelist.py` | The video files of chosen files and folders |
| `engine/jobs.py` | Several videos at the same time, each failure alone, cancel |
