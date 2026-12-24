# AGENTS.md: guide for AI agents and contributors

Chrono Thumbnails makes thumbnail sheets of whole folders of videos, on Linux and Windows. `REQUIREMENTS.md` says what it does, the
decisions in `DECISIONS.md` why, `ARCHITECTURE.md` which file does what.

## 1. The basic rule
1. Every value is a field of the profile or the program's settings; the program forces no limit of its own (D-007).
2. Every frame stands upright, as a player shows the video (D-005).
3. A video that cannot be read fails alone; the run goes on.

## 2. Naming

| Context | Form |
|---|---|
| Project name, user-facing text | **Chrono Thumbnails** |
| Project identifier, repository name, release file names | `chrono-thumbnails` |
| Namespace in the code | `thumbnails` |

The program whose options served as the model is called "the reference program" everywhere; its name never appears in the repository.

## 3. Technology
C++20, Qt 6.8 or newer, CMake and Ninja, the Chrono C++ library and zlib. ffmpeg and ffprobe are called as programs. Every
dependency must fit the AGPL-3.0.

## 4. Golden rules
1. Video files are hostile input: a number from a file is checked before use, and a file name reaches ffmpeg as `file:` plus its full
   path, never through a shell.
2. Every change comes with tests, every crash fix with the input that caused it.
3. A test makes its own videos, uses a settings folder of its own, and takes no longer than 20 seconds.
4. No code decides by a text a person sees.

## 5. Code conventions
Every file shows its version and version history right after its includes. The version of the project is in `CMakeLists.txt`, and
nowhere else. Small files with one task each; names spelled out.
