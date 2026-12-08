# PACKAGING.md: making the installers

How the installers of Chrono Thumbnails are built (D-021). The way follows Chrono Mail's, which learned its lessons the
hard way; keep them.

## 1. What is made, and where

| File | Made on | By |
|---|---|---|
| `dist/chrono-thumbnails-<version>-amd64.deb` | the Linux machine | `./build.sh` (private), which runs `packaging/package_linux.sh --build` |
| `dist/chrono-thumbnails-<version>-x86_64.rpm` | the Linux machine | the same |
| `dist\chrono-thumbnails-<version>-x64-setup.exe` | the Windows machine | `build.bat` (private), which runs `packaging\build_windows.ps1` |

`<version>` is the one in `pyproject.toml`; all are built from the same committed version. Each carries its own Python
3.14, Qt (PySide6 6.12) and the program: **Nuitka** builds the program folder (`--mode=standalone`), **nFPM** packs it into
the `.deb` and `.rpm`, **Inno Setup 6** makes the setup.

## 2. Keep these

1. **Nuitka is pinned to 4.2.2.** Nuitka 4.3 corrupts compiled inner functions with PySide6 6.12 and Python 3.14 (startup
   crash, https://github.com/Nuitka/Nuitka/issues/4081). Move on only after that issue is fixed, testing the start several times.
2. **Linux: build on an old system.** The program folder is built in an Ubuntu 22.04 container (podman): built on a new
   Linux it would not run on an older one; PySide6 6.12 needs glibc 2.34, so 22.04 is about the oldest possible.
3. **Download once.** `builder_setup.sh` puts Ubuntu's packages and Python 3.14 (python-build-standalone, SHA-256 checked)
   into the builder image, made only when its recipe changes; the Python packages are kept as wheels in the podman volume
   `chrono-thumbnails-build-cache`.
4. **The package data** (`--include-package-data=chrono_thumbnails`) carries the bundled Roboto Mono font, and the
   distribution metadata (`--include-distribution-metadata=chrono-thumbnails`) the version the title bar shows: the packaged
   program has no `pyproject.toml`.
5. **The app information** (`chrono-thumbnails.metainfo.xml`) names the package (`<pkgname>`), or Discover does not list the
   program as installed. Check it with `appstreamcli validate --no-net packaging/chrono-thumbnails.metainfo.xml`.

## 3. ffmpeg and ffprobe

1. **Linux:** the `.deb` depends on `ffmpeg`, the `.rpm` on the files `/usr/bin/ffmpeg` and `/usr/bin/ffprobe` (Fedora's
   `ffmpeg-free` or RPM Fusion's `ffmpeg` both give them). Installed with `sudo apt install ./chrono-thumbnails-<version>-amd64.deb`,
   `sudo dnf install ./chrono-thumbnails-<version>-x86_64.rpm` or Discover, ffmpeg comes along when missing; plain `dpkg -i` does not.
2. **Windows:** `build_windows.ps1` takes `ffmpeg.exe` and `ffprobe.exe` of the build machine (found on its PATH, through the
   link winget puts there) with their `LICENSE` and `README.txt`. The setup installs them next to the program only when the
   computer has no ffmpeg and ffprobe on its PATH. The program looks next to its executable first (`engine/tools.py`).
   ffmpeg is GPL software; its license and source address go with it.

## 4. Building

1. **Linux:** `./build.sh` (it commits and pushes first when that was not done). It builds both packages and installs and starts each in a bare Ubuntu 22.04
   and Fedora 43 container; a start still running after 8 seconds passes. Needs podman and nfpm.
2. **Windows:** `./push.sh` sends the code to the Windows machine and `./build.sh` runs its `build.bat` there; `build.bat` can
   also be double-clicked in its project folder. Needs Python 3.14 (`py`), Inno Setup 6 and ffmpeg (winget's Gyan.FFmpeg).
3. **Uploading** to a GitHub release waits for the first working version (OR-9).
