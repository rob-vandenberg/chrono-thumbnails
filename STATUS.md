# Status

## Now
Version 1.1.83 has every planned option (steps 1 to 5); 0.0.55 was tested by the owner on Linux and Windows. Since 1.0.73 the
main window has the buttons the owner wants: Top, Up, Down and Bottom above the list, Start and Stop at the top of the column
beside it with Remove, Clear Completed, Clear All, Import List and Export List below them, no Cancel and no Exit, and a Stop
that holds the run while it asks whether to abort, the word "Sort:" before the two sort buttons, and a window cross that asks
the same question as Stop (D-018 item 15). Since 1.0.77 the whole sort line is off while the file list is empty, and a move
button that is off draws its sign in the window's greyed text colour, so a button that cannot be used also looks that way.
Since 1.1.78 every sheet carries, behind its picture, the video it was made from and the moment and the place of every
thumbnail on it, in the shape the reference program uses, so a viewer can start the video at the moment of the thumbnail that
was clicked (D-028). Since 1.1.79 the block carries the names a viewer of such sheets needs, so that it opens ours and plays
from them; the owner still has to try that on Windows. The picture itself is unchanged and opens in every viewer as before.
Since 1.1.80 the header text box of the profile window is three lines high instead of six (D-020), and since 1.1.81 Preview…
stands in the right-hand button column while the status line sits beside OK and Cancel with room for two lines (D-015), so that
window is 583 pixels high instead of 736, nothing moves when a message comes or goes, and since 1.1.82 a window
dragged taller gives its extra height to the header text box (D-020), while since 1.1.83 it cannot be dragged smaller
than where its groups still fit; its layout number is 5, so a size kept
by an older version is left alone and the window opens at its own size once. Since
1.0.75 every window the program opens is its own and follows Light or Dark, every option window has OK and Cancel, only the
main window's title carries the program's name, every window opens where it was left, and Background has a window of its own
(D-015, D-017). Since 0.0.64 the file names and the output follow the reference program exactly (stage A of the list in
HANDOVER.md section 8): `_(COPY_0001)` for a taken name, `Run_000001` for the folder of a run, `clip.mp4_multi.0001.jpg` with
the stamp `[001 / 003]` for the parts of Multi-Files, `clip.mp4.0000.jpg` for a frame file, `_Holiday.all.jpg` for the
combined picture, and Skip that looks only at the names (D-026, D-027). Since 0.0.65 the timeline follows it too (stage B):
the step comes from the Capture boxes, the intro and the outro change the step while the frames fall in them, Randomize draws
again every run, and a frame of one colour is tried once (D-024). Since 0.0.66 the matrix and the effects follow it as well
(stage C): Force 16:9 puts bars around the frame, Fit Screen with a timestep fills the width only, the white border lies
around the frame and the Outside border is a line of one pixel (D-022, D-025). Since 0.0.67 the fields the reference program
has and we lacked are there too (group 1 of the later list): Preserve folders structure, Delete orphan Screenlists, Video
Extensions, the longest time for one sheet, Load Defaults and Tile Height, while One Level Up (Folder) is gone; the profile
window now shows only the chosen Matrix Type's section (D-015, D-017). It makes one sheet per video with the Automatic grid:
row by row from the fewest to the most rows for the video's shape ("Fewest rows (square)" 3 and "Most rows (square)" 9 times
the square root of the shape, rounded down), one frame per "Longest time between frames" (60 s) of length (D-003). Every frame
stands upright, also for mirrored videos and turns that are no quarter turn (D-005). The main window takes folders, files and
drops; files that are no video are left out, and only real errors are named under the list (D-014, D-018). The Settings window
has "Colours": Follow the system, Light or Dark (D-017). On Windows the settings live in `%APPDATA%\chrono-thumbnails`, the
program uses the Fusion style, and ffmpeg opens no console windows. Installers: `.deb` and `.rpm` for Linux and a setup `.exe`
for Windows (D-021). The title bar shows the version. Start it with `chrono-thumbnails.sh`, `chrono-thumbnails.bat` or from
the menu.

## Next
The owner tests 0.0.65 to 1.1.83 on Linux and Windows. `README.md` is written, with a light and a dark picture of the main
window, the profile, the timeline and the Environment, and an example sheet, all in `art/readme/` (OR-16). Its two pictures of the profile window were made
before 1.1.80 and still show the taller window, so they must be made again before the README is pushed. Next: the first
GitHub repository (OR-9). Everything of the comparison with the reference program is built, except
what the owner left out himself: animation, separate VTX files (our sheets do carry the block, D-028), Choose shots manually, Hardcode Times, Set1 to Set5, the engines, XML,
TXT, CSV and WebVTT output, MD5 in the header, and One Level Up and Down. The owner tests steps 4 and 5 (0.0.56 to 0.0.65)
on Linux and Windows: the Simple and Special matrix (the 30 presets against
the reference program), the timeline and time positions, the effects and background, the output folders and names, frame
files, the combined picture, web addresses and profile import and export. Then drag and drop from Explorer and the single-copy
check on Windows, and the first push to GitHub once the owner calls this the first working version (OR-9).

## Open questions
1. P31: on a screen smaller than the profile window under X11 the window may open up to one title bar too tall (unchecked).
2. P8: the "Choose font" dialog counts sizes in points, the sheet draws the same number in pixels (a quarter smaller).
