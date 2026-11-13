# Status

## Now
Version 0.0.55 runs on Linux and Windows and was tested by the owner on both. It makes one sheet per video with the Automatic grid:
row by row from the fewest to the most rows for the video's shape ("Fewest rows (square)" 3 and "Most rows (square)" 9 times the
square root of the shape, rounded down), one frame per "Longest time between frames" (60 s) of length (D-003). Every frame stands
upright, also for mirrored videos and turns that are no quarter turn (D-005). The main window takes folders, files and drops;
files that are no video are left out, and only real errors are named under the list (D-014, D-018). The Settings window has
"Colours": Follow the system, Light or Dark (D-017). On Windows the settings live in `%APPDATA%\chrono-thumbnails`, the program
uses the Fusion style, and ffmpeg opens no console windows. Installers: `.deb` and `.rpm` for Linux and a setup `.exe` for
Windows (D-021). The title bar shows the version. Start it with `chrono-thumbnails.sh`, `chrono-thumbnails.bat` or from the menu.

## Next
On Windows: drag and drop from Explorer and the single-copy check. Then the first push to GitHub, once the owner calls this the
first working version (OR-9). Then step 4: the Simple and Special matrix.

## Open questions
1. P18: "Signal source has been deleted" from a background thread when a window closes while lengths are still being read.
2. P31: on a screen smaller than the profile window under X11 the window may open up to one title bar too tall (unchecked).
3. P8: the "Choose font" dialog counts sizes in points, the sheet draws the same number in pixels (a quarter smaller).
