# Requirements of Chrono Thumbnails

What the program must do. It is the C++ version of Chrono Thumbnails, the conversion of the Python version 3.1.161, which
it replaces from version 4.0.162 on: the same video with the same profile gives the same sheet. The windows that every
Chrono program shares come from the Chrono C++ library. The details of a point are in the decision it names.

## 1. Purpose

1. It makes a thumbnail sheet of every video in a folder: one picture with a header and many frames of the whole film.
2. It works out the grid per video from its length and shape, so nobody sorts videos or loads settings per group (D-001).
3. It runs on Linux and Windows, 64-bit. It is a window program without a command line, except `--dark` and `--light`,
   which choose the theme of one run.
4. One bad file, file name or value fails only itself, with the reason; the run goes on.
5. Every value is a setting; the program forces no limit of its own (D-007).

## 2. The main window (D-014, D-018, D-029)

1. Videos are added with Add Folders (with or without subfolders), Add Files, Add URL, Import List, or by dropping files,
   folders and web links on the window. A video already in the list is not added again.
2. The list shows a mark, the length, the path, the size and a cross per video. The columns always fill the width; their
   widths are kept. Rows can be moved (Top, Up, Down, Bottom) and sorted by name or date.
3. Start makes the sheet of every row. A row shows "Ready for processing", then a progress bar, then its size, "Skipped",
   "Failed" with the reason, or "Cancelled". The list follows the work.
4. Stop holds the run at once and asks whether to abort; "Continue processing" goes on exactly where it stood.
5. Several videos are made at the same time; the number is a setting.
6. The profile is chosen above the list, with a cogwheel that opens its Layout page. Remove, Clear Completed, Clear All,
   Export List and a Settings button stand beside or below the list.
7. Only one copy runs per user, the Python version included: a second start brings the running one to the front (D-019).

## 3. Reading videos and taking frames (D-005, D-011, D-027)

1. ffprobe and ffmpeg do the work, each call a process with a time limit and without a shell. The program looks beside its
   own file first, then on the PATH.
2. Every frame stands upright, whatever rotation the file stores in either way; a turn that is no quarter turn is drawn
   whole. The pixel shape is applied.
3. A video can be a web address of http, https, ftp, ftps, sftp, rtmp, rtmps, rtsp, rtsps, mms, mmsh or srt.
4. A video that takes longer than the time chosen for one sheet is stopped with a message.

## 4. The sheet

1. Three layouts (D-002): Automatic, worked out per video (D-003); Fixed, a number of columns and rows with five ways to
   set the tile height (D-022); Mosaic, thirty presets and four sets of the person's own (D-023).
2. The moments (D-024): cuts at the start and the end, the first and last frame at the very ends, one frame every so many
   seconds, an intro and an outro with a density of their own, frames moved by chance, another frame in place of one of a
   single colour. The tiles are filled by row, by column or shuffled.
3. When the frames of a fixed time step do not fit: leave them out, a larger grid, several sheets, or several sheets plus
   one with all frames (D-026).
4. The header is a text the person types, with sixteen variables for the details of the video (D-020). It is never
   translated.
5. The time on each tile (D-004), outlines, white border, drop shadow, grey tiles, cut corners, outside border, background
   colour and picture, and watermark (D-025).
6. A sheet is as large as its content, never padded (D-006).
7. Behind the picture a sheet carries the block that tells a viewer the video, the place and the moment of every
   thumbnail, readable for the same viewers as before (D-028).

## 5. Saving (D-013, D-026, D-027)

1. A sheet goes next to its video or in a chosen folder, with the folder structure, a folder per job or a folder per run
   when asked, as JPG, PNG, BMP or TIFF. It is written to a temporary file first.
2. The name is the video's, the folder's or both, with an own suffix. An existing sheet is made again or skipped; a taken
   name is written over or gets a number.
3. On request: every frame as a file of its own, all sheets of a run in one picture, the video's date and time on the
   sheet, and the removal of sheets whose video is gone.

## 6. Profiles and settings (D-007, D-012, D-029)

1. A profile is one JSON file; the program's settings are `settings.json`. Both stand in the folder of the Python version,
   `~/.config/chrono-thumbnails/` or `%APPDATA%\chrono-thumbnails\`, and stay readable: a missing field gets its default
   and an unknown one is kept. Files of every older version are read by the same rules as before.
2. One window holds everything: General, the five pages of a profile (Layout, Moments, Tiles, Header, Background), Files,
   Extra files, Program and Keyboard shortcuts.
3. Profiles are made, copied, renamed, deleted, imported and exported there. OK and Apply keep every change; Cancel keeps
   none.
4. What does not apply is grey and says why.
5. The drawing pane beside the profile pages draws the sheet as numbered tiles for a sample video, at once with every
   change, and Preview makes the real sheet of a video.

## 7. Shared with every Chrono program: the Chrono C++ library

1. The Preferences window with General, the keyboard shortcuts, the dialog boxes, the About window, the updates, the
   themes and the UI scaling from 50 to 200 %.
2. Thirteen languages, changed at once: US and UK English, Danish, German, Spanish, French, Italian, Dutch, Norwegian
   Bokmål, Portuguese, Finnish, Swedish and Japanese.
3. Factory reset deletes the settings folder and starts the program again.
4. No dropdown or menu takes the keyboard of the desktop: Qt gets `-nograb`.

## 8. Packages and updates (D-021, D-032)

1. A `.deb`, an `.rpm` and a Windows setup, with the names and the identity of the Python version: they install over it
   and keep every setting and profile.
2. The update function of the Python version finds and installs the C++ version, and the C++ version finds its own
   updates the same way.
3. The Linux packages ask for ffmpeg; the Windows setup brings it along when the computer has none.
