# Development log

Append-only: one entry per completed task.

## 2026-11-10: Project set up and step 1, the engine
Landed: the project skeleton with four layers, the type check and layer check, the push guard; the engine with video properties,
frame positions, upright frames, the file list and parallel jobs, with tests on videos made by ffmpeg during the run.
Later the same day: licence AGPL-3.0-only; the owner approved the owner rules.

## 2026-11-10: Steps 2 and 3, version 0.0.2
Landed: every profile field in one list, profile files that survive old, new and damaged contents, the program's settings; the
Automatic grid; the drawing of the sheet with header and time text; the main window with queue, profile, Start, Cancel and progress;
the profile editor with New, Copy, Rename, Delete and a preview; the program launcher and a menu entry.
Open: the owner's test; steps 4 and 5.

## 2026-11-10: Drag and drop, version 0.0.3
Landed: files and folders dropped on the main window are added to the queue (D-014); files without a video name are skipped and
named; a drop during a run is not taken; the list shows a border while a drop would be taken.
Open: the owner's test.

## 2026-11-10: The windows of the reference program, version 0.0.4
Landed: every label, group and window follows the reference program, and a new profile gets the owner's values in it (D-015); the
Options window with buttons for the smaller windows; the main window with Done, Items, arrows and Quick Settings; Cut first and Cut
last with their own on, % and sec; the contour with its own on and Contour 1 to 3; the options that were missing, as later versions.
The owner's Default profile was replaced by one with the new values.
Open: the owner's test.

## 2026-11-10: The name Chrono Thumbnails, version 0.0.5
Landed: the project was copied from the folder chrono-thumbnail-maker to chrono-thumbnails and renamed everywhere: the program
name, the identifier, the package, the files, the scripts and the documents (D-016); its own virtual environment, private folder,
settings folder and menu entry. The old folder stays as it was.
Open: the owner's test.

## 2026-11-10: Profiles and Settings, version 0.0.6
Landed: the Environment settings and Videos at the same time belong to the program, in settings.json and a Settings window that
saves each change at once (OR-2 changed by the owner, D-017); the main window has Profiles and Settings on the left, no Quick
Settings, and the Add row below the list; the owner's values moved from the Default profile into settings.json.
Open: the owner's test.

## 2026-11-10: Profiles, Environment and Settings, version 0.0.7
Landed: version 0.0.6 merged the Environment window into Settings, which the owner had not asked for; undone. The left bar has
Profiles, Environment and Settings; Settings holds only the ten former Quick Settings, global; the Environment window and Videos at
the same time are back as in 0.0.5; OR-2 is back to the owner's wording. The option windows are compact: related fields share a
line, boxes are as wide as their content, later fields are greyed with the reason in their hover text (D-017).
Open: the owner's test.

## 2026-11-10: Three separate windows, version 0.0.8
Landed: Profiles, Environment and Settings each open a window of their own that edits only its own settings (D-017); the
Environment settings left the profiles for their own part of settings.json; the owner's values moved along unchanged; OR-2 now
names the profile, the Environment and the Settings (changed by the owner).
Open: the owner's test.

## 2026-11-10: The Done box below the list, version 0.0.9
Landed: the Done box with the progress sits below the Items list, above the Add row (D-017).
Open: the owner's test.

## 2026-11-10: The progress as wide as the list, version 0.0.10
Landed: the Done box sits in the list's column, so the progress bar has exactly the list's width.
Open: the owner's test.

## 2026-11-10: The progress bar as wide as the list, version 0.0.11
Landed: the bordered Done box is gone; "Done", the progress bar and the message line sit in the list's column of the Items
section, so the bar's own edges equal the list's (in 0.0.10 the box's margin made the bar about 11 px narrower on each side).
Open: the owner's test.

## 2026-11-10: The item list shows its progress per row, version 0.0.12
Landed: the item list follows the reference program's information (D-018): mark, Length, full path, Size that turns into a
progress bar of the frames, ✕ per row, Clear Completed; Start skips finished rows. The Name, Folder and Status columns are gone.
Open: the owner's test and further changes.

## 2026-11-10: Resizable columns that fill the list, version 0.0.13
Landed: the item list's header row is back (empty, Length, File, Size, empty); every column can be dragged, File takes the rest
so the columns fill the width exactly, no horizontal scroll bar, alternating row shading; the widths are saved in settings.json
(D-018).
Open: the owner's test.

## 2026-11-10: Length and Size centered, version 0.0.14
Landed: the Length and Size cells and their headers are centered (D-018).
Open: the owner's test.

## 2026-11-10: Every row equally high, version 0.0.15
Landed: every row of the item list has the height of a row with a progress bar, so rows no longer jump in height during a run
(D-018).
Open: the owner's test.

## 2026-11-10: Items: N inside the border, version 0.0.16
Landed: "Items: N" is text inside the list's border, above the list, like Done; the box has no title (D-018).
Open: the owner's test.

## 2026-11-10: No empty strip above Items N, version 0.0.17
Landed: "Items: N" has 6 px above it, as much as between it and the list (was 15 px); the list keeps its distance to the
sides (D-018).
Open: the owner's test.

## 2026-11-10: Clear All, Clear Completed always shown, version 0.0.18
Landed: Clear is called Clear All; Clear Completed is always shown and greyed out when it cannot be used, so the button bar no
longer widens when the first video is finished (D-018).
Open: the owner's test.

## 2026-11-10: One copy at a time, version 0.0.19
Landed: a second start of Chrono Thumbnails brings the running copy to the front and ends, as in the other Chrono programs
(D-019).
Open: the owner tests whether dragging files into the list works again.

## 2026-11-10: The header is a text with variables, version 0.0.20
Landed: the header is one text the person types, with variables such as %filename% and a legend beside it whose click puts a
variable at the cursor; the tick boxes, Stamp Details, File size and Comment are gone. The default header font is Roboto Mono,
which comes with the program; the default text is the owner's header (D-020). Dragging from network shares works again since
chrono-share's fix; Chrono Thumbnails needed no change for it.
Open: the owner's test.

## 2026-11-10: The header's two sections, version 0.0.21
Landed: the owner's design: Technical details became "Header text" (the text box over the whole width, the variables as links
on two lines below it) and, below it, a section without a title for font, color and position (D-020). The links do not wrap
by themselves: a wrapping text made the Options window squeeze every group below its size; a test guards that.
Open: the owner's test.

## 2026-11-10: Start runs the whole list again, version 0.0.22
Landed: Start makes every row of the list, finished rows too, and is usable whenever the list has rows and no run is going, so
a list can run again after a change to the profile; "Clear Completed" takes out the rows that should not. "Done" above the
progress bar is now "Progress" (D-018).
Open: the owner's test.

## 2026-11-10: Only real errors under the list, version 0.0.23
Landed: a dropped file that is no video is left out silently, and an add that finds no videos says nothing; the message under
the list now shows only real errors (D-014).
Open: the owner's test.

## 2026-11-10: The grid row by row, version 0.0.24
Landed: the Automatic grid is chosen row by row: the thumbnails fill the height, the columns that fit are rounded up when 25% of a
tile is left over (new field "Extra column from"), and the first grid that holds the frames wins (D-003). It reproduces the
owner's table at 2560 x 1290 (5x4, 6x5, 7x6, 9x7, 10x8, 11x9, 12x10, 14x11, 15x12). Tried and dropped: the largest thumbnail
(gave 5x5 and 7x5), the most area covered (gave tiny thumbnails), one frame more (conflicts with 5x4 for 20 minutes).
Open: the lower limit per shape (portrait 10 minutes: 7x2 wanted, 8x2 given), the minutes in the rule; the owner's test.

## 2026-11-10: The list follows the work, version 0.0.25
Landed: during a run, each video that starts scrolls the list just far enough that its row is in view (D-018).
Open: the owner's test with a large batch, also of the grid rule of 0.0.24.

## 2026-11-10: The smallest grid per shape, version 0.0.26
Landed: "Fewest frames per sheet" is replaced by "Largest tile width (px)", default 510: a short video gets rows until its tiles
are at most that wide, so the smallest grid suits its shape (5x4 for 16:9, 5x3 for 4:3, 7x2 for 10:16, 8x2 for 9:16) (D-003).
Open: the owner's test.

## 2026-11-10: No selection during a run, version 0.0.27
Landed: Start clears the selection of the item list, and no row can be selected until the run ends (D-018).
Seen: the known "Signal source has been deleted" (P18) showed once in a test run, in a background thread; no test failed.
Open: the owner's test.

## 2026-11-10: No current-row frame during a run, version 0.0.28
Landed: the owner saw a frame around a row during a run: Qt's current-row frame, not a selection. Start now clears the current
row too, and the list takes no keyboard focus until the run ends (D-018).
Open: the owner's test.

## 2026-11-10: The profile window fits 1920 x 1080, version 0.0.29
Landed: the Options groups sit in 2 rows of 2 columns by topic, each at its own size; the window opens at its natural size (about
1460 x 830) once, because its size is now saved under a new name (D-015). Found on the way: the groups reach their shown sizes only
after Qt's pending layout updates, and scroll bars shown at the first size stayed; both are handled when the window first shows.
Open: the owner's test.

## 2026-11-10: Layout and Effects windows, version 0.0.30
Landed: Layout and Gaps moved to a Layout window, Tile Effects and Other Effects to an Effects window, both opened by buttons; the
Options window keeps one column and opens at about 900 x 830. "Advanced Timeline Control", "Special Matrix: Change" and
"Non-16:9 Adjustments" are now the buttons "Timeline Control", "Special Matrix" and "Aspect Ratio" (D-015). The saved window
size now carries the layout it belongs to, so the 0.0.29 size (about 1460 wide) is not used for the new layout.
Open: the owner's test.

## 2026-11-11: The button bar at the right edge, version 0.0.31
Landed: in a wider profile window the spare width went to the right of the button bar; it now goes to the groups, and the button
bar keeps its own width at the right edge, as the owner asked for 0.0.29 (D-015).
Open: the owner's test.

## 2026-11-11: The button bar always in view, version 0.0.32
Landed: the profile window's button bar sat inside the scrolling part, so a narrow window scrolled it out of view; it now sits
beside it at the right edge, and only the groups scroll (D-015).
Open: the owner's test.

## 2026-11-12: Start script and menu entry, versions 0.0.33 and 0.0.34
Landed: `chrono-thumbnails.sh` starts the program from anywhere; `install.sh` makes the menu entry with the program's icon. The
documents' private words were taken out of the whole history, so the push guard passes.

## 2026-11-12: Chrono Thumbnails on Windows, versions 0.0.35 to 0.0.37
Landed: the program runs on the Windows machine. Sheets are saved there too (the file is closed before it is renamed); a sheet cut
short when the file closes, as on a full disk, gives an error. `install.ps1` makes the Start menu shortcut and
`chrono-thumbnails.bat` starts the program. ffprobe and ffmpeg open no console window. The tests run on Windows: the Windows
fonts without a screen, the 20 s limit per test, paths as the program sees them.

## 2026-11-12: The grid limits in rows, versions 0.0.38 and 0.0.41
Landed: the smallest and largest grid come from "Fewest rows (square)" (3) and "Most rows (square)" (9) times the square root of
the video's shape, rounded down, instead of tile sizes in pixels, so they suit every shape: 5x4 to 15x12 for 16:9, 6x2 for 3:4,
8x2 to 22x6 for 9:16 (D-003). The owner keeps that the time between frames can run a little over the set value in the last
minute before each larger grid.

## 2026-11-12: Title, item list and progress bars, versions 0.0.39 to 0.0.46
Landed: the title bar shows "Chrono Thumbnails" with the version, once. Clear All is the bottom button, also for Tab (D-018). Both
progress bars fill their place on Windows, with their text centred and drawn plainly in the text colour from 0 to 100 %.

## 2026-11-12 and 13: Hostile input, versions 0.0.47 to 0.0.49
Landed: an MPEG-TS video with few keyframes gives every frame (an earlier jump, at most 80 s back). Add Files leaves files that are
no video out; a dropped address that is no local file is named under the list, shortened when long (D-014). A turn that is no
quarter turn shows the whole frame in the box around it (D-005). On Windows the settings live in `%APPDATA%\chrono-thumbnails`;
the folder of before is moved there once (D-012).

## 2026-11-13: Installers, versions 0.0.50 and 0.0.51
Landed: no warning at start (the Tab order is set once the buttons are in the window). Installers: `.deb` and `.rpm` for Linux
and a setup `.exe` for Windows, each with its own Python and Qt, and ffmpeg when the computer has none (D-021).

## 2026-11-13: Light and dark, versions 0.0.52 to 0.0.55
Landed: "Colours" as the first line of the Settings window: Follow the system, Light or Dark (D-017). On Windows the program uses
Fusion and sets the colours itself, because the Windows style draws only light; the progress bars are drawn by the style in use.
Tested by the owner on Linux and Windows.
Open: drag and drop from Explorer and the single-copy check on Windows, P18, P31.

## 2026-11-13: The Simple matrix, version 0.0.56
Landed: the Simple matrix works (D-022): X by Y tiles of a set width; the height from the video (Auto Height), forced to 16:9,
as the original, or the whole grid fitted to the largest sheet size, in that order of precedence; Swap Tile Width and Height
for vertical videos; fitting a video that is not 16:9 to the screen's shape re-lays the X by Y tiles into the columns and rows
closest to that shape (a choice made during the owner's autonomous run, D-022 item 4). A sheet too large to make is refused
before any frame is taken.
Open: the owner's look at Simple sheets.

## 2026-11-13: The Special matrix, version 0.0.57
Landed: the Special matrix works (D-023): the reference program's 30 presets of large and small tiles, each one row of a table,
drawn by one layout routine; own sets in the Construction Set and three slots, typed as a small picture in text; "Use" picks
the preset, the Construction Set or a slot. The sheet fits the largest sheet size like Fit Screen; each frame is taken at its
own tile's size. An unreadable or overlapping set fails only that video.
Open: the owner's look at Special sheets; the reference program's clickable grid and its Save and Load buttons are not built.

## 2026-11-13: Timeline flow and time positions, version 0.0.58
Landed (D-024): the Timeline Flow (row by row, column by column, shuffled the same way on every rerun) for all three matrix
types; a frame at the very start and one at the very end; a frame every so many seconds, with Extend Matrix; positions moved
at random by a share of the gap; intro and outro with more, fewer or timed frames; a one-colour frame replaced by one a little
later. The owner's profiles already held the reference program's values (Column by Column, first and last frame on), so from
this version sheets fill column by column and show a frame at 0:00 and one at the end.
Open: the owner's look at sheets with these options.

## 2026-11-13: Tile effects and the background, version 0.0.59
Landed (D-025): thousands separated by spaces in the header's sizes; tile outline (with a width), drop shadow, white border,
greyscale, outside border and rounded corners; an own background picture, a watermark with a transparent colour, zooming small
pictures, and the background colour around a 16:9 tile. The owner's profiles already held Outline and thousands-spacing on, so
default sheets now show a 1 px black outline per tile and a spaced file size. A bad picture fails only that video.
Open: the owner's look at the effects.

## 2026-11-13: Where and under which name a sheet is saved, version 0.0.60
Landed (D-026): your own output folder, One Level Up, a named folder one level up, a folder per video and per Start; naming by
folder name or folder and file name, Prevent collisions, numbered names and an own suffix, all checked against the Windows
rules too; the sheet gets its video's date and time; Multi-Files splits a specific time step over numbered sheets, with the
main sheet if asked. Skip still works with every option. A background or watermark picture over 256 MB decoded is read too.
Open: the owner's settings.json stores "original Date/Time" off, so it must be ticked once.

## 2026-11-13: Frame files, the combined picture, web addresses and profile files, version 0.0.61
Landed (D-027, D-010 and D-014 item 6 changed): each frame of a sheet saved as a picture of its own, with effects, watermark,
original size and time in the name as options; after a run the sheets combined into one picture, in one row or close to a
square, in packs; videos by web address through Add URL or a dropped link, their sheets in Your folder or the folder chosen
last; Import and Export of profiles in the profile editor. The tests serve videos over http on 127.0.0.1 only.
Open: the owner's look at the frame files and the combined picture.

## 2026-11-13: Skip, early folder check and saving parts at once, version 0.0.62
Landed (D-026 items 7 and 8 changed): every sheet and frame file holds the video it was made from in its picture text, and Skip
counts a sheet only when it holds this video, at its first name or a later number of it, so /a/clip.mp4 and /b/clip.mp4 in one
Output folder each keep their own sheet; a sheet from before 0.0.62 counts by its first name only. The folder is made and checked
for writing before the first frame. Multi-Files saves each sheet as soon as it is drawn and lets go of the frames no later sheet
needs; the names and the order of saving are as before.
Open: a run cancelled or failed during Multi-Files now leaves the parts saved before it.

## 2026-11-13: Web names, Cancel, frame-file names, Combine and Export, version 0.0.63
Landed (D-026 items 8 and 9, D-027 items 1, 8, 9 and 10 changed): a web address with a query string gets " - " and 8 hex digits
of the SHA-1 of the whole address in its sheet's name, so get.php?id=1 and get.php?id=2 no longer share a sheet; a web address
fails after 30 s without data (-rw_timeout) and may take 600 s per call; Cancel stops a running ffprobe or ffmpeg at once; frame
files are named by the planned time, so Skip with a replaced one-colour frame no longer redoes the video; a skipped Multi-Files
video gives Combine all its parts; Export asks before it replaces the .json file really written; a video cancelled or failed
after its first sheet keeps none of its sheets and frame files, also when the date and time cannot be set.
Open: none.
A sheet whose date cannot be set is kept; the problem is named under the list (the owner's autonomous run overrode removing it).

## 2026-11-13: Notes and a stuck program, version 0.0.64
Landed: a video's notes (such as dates that could not be set) take one line under the list, all of them in the mark's hover
text; a stopped ffmpeg or ffprobe that does not end within 5 s is given up on, so Cancel never hangs. Steps 4 and 5 are done.
Open: the owner's test of 0.0.56 to 0.0.64.

## 2026-11-13: Stage A of "work like the reference program": names and output, version 0.0.65
Landed: the file names and the output of the program now follow the reference program, read from its own code (the extracted help
texts and the decompiled naming functions are kept in the project's private folder, outside this repository). A taken name is
overwritten when the sheet there holds the same video or no video, and otherwise gets `_(COPY_0001)`; Incremental filenames numbers
only a name that exists and does nothing while Skip is on; Skip looks only at the names; the folder of a run is `Run_000001`,
counting up; the folder of a job is named after the sheet, dodging a file of that name; the naming schemes give `Holiday_0001` and
`Holiday_clip.mp4`; Multi-Files asks for Extend Matrix, names its parts `clip.mp4_multi.0001.jpg` and stamps each with
`[001 / 003]`; frame files are named after the sheet that was really saved, from `.0000`; the combined picture is stacked in one
column and named `_Holiday.all.jpg`, packs `_Holiday.all_pack.0001.jpg`; a sheet of a web address goes to the `Internet` folder of
the settings folder (D-026, D-027). The hover texts of the fields follow.
Open: stages B (the timeline) and C (the matrix and the effects) of the same list, in HANDOVER.md section 8.

## 2026-11-13: Stage B of "work like the reference program": the timeline, version 0.0.66
Landed: the frames are stepped through the video as the reference program does, read from its own code. The step is the part
between the cuts divided by the tiles less one, by the tiles, or by one more than the tiles, depending on the two Capture boxes,
so with neither box on no frame sits at either end and the first frame sits at the end of Cut first instead of at 0:00. Capture
the last frame does nothing with a specific timestep. The intro and the outro each have a step of their own, used while the frames
fall in them; "times rarely" always counts and the middle then makes up for it, "times oftener" and "each" count only with a
specific timestep (and for the Special Matrix only with Extend Matrix). Randomize stretches each step by chance and draws again
every run. A frame of one colour is tried once, at the middle of the step. Without Extend Matrix the Simple Matrix loses rows when
the steps do not fill them. A specific timestep gives its positions once per video, so the grid, the main sheet and the parts of
Multi-Files agree (D-024).
Open: stage C (the matrix and the effects) of the list in HANDOVER.md section 8.

## 2026-11-13: Stage C of "work like the reference program": the matrix and the effects, version 0.0.67
Landed: Force 16:9 never stretches a frame any more; the frame keeps the video's own shape in the 16:9 tile and black bars fill
the rest, or the background colour with Use it for 16:9. Fit Screen with Use Specific timestep fills the width only and leaves the
height of the sheet free. The white border lies around the frame instead of over it: the frame is two times the border smaller
than its tile. The Outside border is a line of one pixel at the very edge of the sheet instead of the whole margin in its colour.
A frame file with Apply effects on shot is the whole tile again, so it looks exactly as on the sheet (D-022, D-025, D-027).
Open: the later list of HANDOVER.md section 8 (new fields, the main window, the header variables), to go over with the owner.

## 2026-11-13: Group 1 of the later list: the fields the reference program has, version 0.0.68
Landed: One Level Up, One Level Up Folder and Folder name are gone, since the owner's copy of the reference program has none of
them; One Level Down was dropped for the same reason. Preserve folders structure makes the video's own folders again inside Your
folder, from the mount point it sits on, which stands for the drive letter of Windows. Delete orphan Screenlists deletes, at
Start, every picture in Your folder whose video is gone, and keeps the ones whose folder cannot be reached. Video Extensions is a
window of tick boxes, one per extension the program knows, used by Add Folders, Add Files and a drop. Longest time for one sheet
stops a video that takes too long and lets the run go on. Load Defaults puts the Environment window back to its defaults after a
question. The profile window got the Matrix Type as a dropdown with only the chosen type's section under it, a Sheet group with
the fields every type uses, Tile Height for the Simple Matrix, and the Timeline Flow in the Advanced Timeline Control window; the
Layout, Special Matrix and Aspect Ratio windows are gone (D-015, D-017, D-022, D-026).
Note: a profile with Auto Height off and As Original, Fit Screen and Force 16:9 off as well now takes the Tile Height as typed
(156 by default) instead of the video's shape. That is the reference program's rule; profiles with Auto Height on, which is the
default, are unchanged.
Open: groups 2 and 3 of the later list in HANDOVER.md section 8.

## 2026-11-13: The orphan clean-up in the background, version 0.0.69
Landed: Delete orphan Screenlists goes through the output folder in a run of its own before the videos start, so a slow or hung
share never freezes the window; the place of Progress says what it is doing, Cancel stops it, and the videos start as soon as it
is done (D-026 item 10). Cancel stops the walk and the deleting at once; the rows are made ready when the videos start, not at
Start, so a cancel during the clean-up leaves the marks and sizes of an earlier run where they were (D-018 item 11).

## 2026-11-13: Groups 2 and 3 of the later list, version 0.0.70
Landed: Cut Corners cuts a corner off straight, like the folded corner of a page, a fifth of the tile's height, in one of the six
patterns of the reference program; the rounded corners and the Corner radius are gone. The picture format offers JPG, BMP, PNG
and TIFF. The header text has four variables more: the audio languages, the full path, today's date and the date the video was
last written; MD5 was left out by the owner, because working it out means reading the whole video file. Two small sort buttons
stand at the right edge above the list, Name and Date, each walking through up, down and off, with the arrows off while a sort is
on. Import List and Export List write and read a plain list of videos. The keys of the reference program work: Ins, Shift+Ins,
Del, Ctrl+Del, Ctrl+Enter, Esc, F2, F3 and Ctrl+S (D-017, D-018, D-020, D-025).
Note: a profile with Cut Corners on now cuts one corner straight (Top Left by default) instead of rounding all four, and a BMP
or TIFF sheet holds no video, so with Prevent collisions such a sheet is never written over (see the entry of 0.0.71).
Open: nothing of the comparison with the reference program; the owner tests 0.0.65 to 0.0.70.

## 2026-11-13: BMP and TIFF go by the file name alone, version 0.0.71
Landed: a BMP or TIFF file cannot hold the video its sheet was made from, so with Prevent collisions on the file name is the only
thing the program compares: a picture that is already there is never written over, and the sheet takes the next number. The same
videos run again therefore add a numbered file each time, up to `_(COPY_9999)`. With Prevent collisions off the file is written
over, as before. JPG and PNG are unchanged: they hold the video inside the file and recognise their own sheet. The run memory of
0.0.70 is gone (D-026 item 5).
Note: the owner chose this rule himself: either the collision is prevented and a number is added, or the option is off and the
file is written over.
Open: nothing of the comparison with the reference program; the owner tests 0.0.65 to 0.0.71.

## 2026-11-13: The sort in use shows in the selection colour, version 0.0.72
Landed: the two sort buttons above the file list are on or off instead of held down, so a sort in use is drawn filled in the
window's own selection colour and the other button keeps a plain grey button face. The buttons are drawn by a style sheet built
from the window's colours, so they follow a change of light or dark windows at once, and they carry the greyed-out look
themselves, because a style sheet takes that drawing out of the window's hands. Two helpers in ui/colours.py do the colour work:
faded takes the life out of a colour without ever giving the same colour back, and readable_on gives black or white by what the
eye really sees, so a text is never grey on grey (D-018 item 12).
Note: the owner saw that the buttons did not turn blue; the cause was setDown, which only means "being pressed right now".
Open: a row moved by hand with the arrows is lost as soon as a sort is turned on and off again, because the order the files were
added in is the only order kept; the owner decides whether a hand-made order must be kept.

## 2026-11-14: Top, Up, Down and Bottom; Start and Stop beside the list, version 1.0.73
Landed: four move buttons on the "Items" line left of Name and Date, with air between the two sets. Top and Bottom put every
chosen row at an end of the list, Up and Down move them one place; the chosen rows keep their own order and stay chosen. Their
sign is drawn by the program (a triangle, against a bar for the ends) in the window's own text colour, so no font decides whether
the sign is there, and it is drawn again when the windows go from light to dark. The two arrow buttons are gone from the column
beside the list. That column now holds Start and Stop, then Remove, Clear Completed and Clear All, then Import List and Export
List, in three groups with air between them; the bottom line of the window holds no Start and no Cancel any more, and there is no
Exit button. Export List is the one button that stays usable while a run is going: writing the list out only reads the rows.
Stop asks "Are you sure you want to abort the running process?" with [Yes, abort] and [Continue processing], and holds the run
while it asks. The hold is in the run signal itself (engine/jobs.py): a held run starts no new video, and every worker waits at
its next step, which it reaches as soon as the ffmpeg call it is in returns, so the frames, the orphan scan and Combine all come
to a stand. A cancel always lets a held run go, so Yes, abort never leaves a worker waiting. Esc presses Stop (D-018 items 14 and
15).
Found by the reviewers and fixed before the push: the Longest time for one sheet went on running while the run stood held, so a
person who read the question for three minutes lost the video that was being made; the clock of one sheet now stands still with
the run and goes on with the time it had left. And the videos can end while the question stands, after which Combine takes the
run over: a run that takes over while the question stands now starts held as well, and the answer holds for it too. Further
rounds brought: the sign of a move button is drawn at the screen's own number of dots, so it stays sharp where everything is
shown larger; a move keeps the moved rows in view with the first of them as the current row, instead of throwing a long list
back to its top; and a move that changes nothing leaves the list alone.
Note: the reference program's Pause is not taken over; the run is held only while the question stands.
Open: the owner tests 0.0.65 to 1.0.73.

## 2026-11-14: "Sort:" before the sort buttons and one question for Stop and the cross, version 1.0.74
Landed: the word "Sort:" on the "Items" line, directly left of the Name button, which goes grey with the two sort buttons while a
run is going. And the window's own cross, which is now the only way out of the program, asks exactly what Stop asks instead of
its old "Stop making sheets and close?" with Yes pre-chosen: the run is held while the question stands, Continue processing
keeps the window open and the run going where it stood, and Yes, abort ends the run and closes. One method builds and asks that
question for both, so they can never drift apart (D-018 item 15).
Also: Continue processing no longer keeps the window open when the run ended by itself while the question stood, and a run that
was already thrown away is not asked about a second time.
Note: a test helper now answers the question from inside its own window whatever the check finds, so a fault in the closing makes
a test fail instead of leaving it waiting, and a watch for the question belongs to the test that started it, so it can never
answer the question of a later test.
Open: the owner tests 0.0.65 to 1.0.74; the README with pictures and the first GitHub repository come next.

## 2026-11-14: Every window the program's own, OK and Cancel everywhere, version 1.0.75
Landed, all from the owner's walk through the windows. The Timeline Flow starts at Row by Row, as its label always promised: its
stored default said Column by Column, which is why a sheet read downwards instead of from left to right (D-024). Every window
the program opens — the colour window, the font window and every window that asks for a file or a folder — is now drawn by the
program itself, so it follows Light or Dark with everything else; one module holds that (`ui/ownwindows.py`), so a window added
later cannot slip back to the desktop's own. A colour window no longer hangs from the colour button that opened it, and a colour
button names itself in its style sheet: a style sheet reaches everything below a widget, which is why the whole colour window
used to be painted in the colour that button showed.
Every option window — Effects, Advanced Timeline Control, Miscellaneous, Background, Environment, Settings — has OK and Cancel
now: OK keeps the changes, Cancel puts every value back as it stood when that window opened, and the window's cross does what
Cancel does. The line "Close the form to keep changes" is gone and the groups start at the top. Load Defaults stands beside OK
and Cancel at its own size instead of stretching across the window. The Profiles window's Save and Close became OK and Cancel:
Cancel writes nothing of the visit, the changes made in the smaller windows included, because those only change the profile in
hand and never the file. Background left the middle column of that window and became a window of its own with its own button.
Only the main window carries the program's name and version in its title, every window remembers where it stood and how large it
was, drop-downs open under their box unless the screen's own edge forbids it, and the windows that ask for a name or a web
address open half again as wide. Closing the program now waits for the readers of the video lengths, which could print a
RuntimeError in a terminal when the window went away first (P13).
Nine rounds of reviewers found, and this version fixes: the typed name of a new profile being thrown away (the window was asked
what it held before it had run), a smaller window's Cancel reaching into another profile after the person switched, OK in the
Profiles window saving a smaller window's unanswered changes, a window that was never opened keeping a place of its own, the
settings file being written over for a window's place alone, and a profile that loaded with fallback values being written over
by an OK that changed nothing.
Open: the Advanced Timeline Control window is laid out again only after the owner has seen the mockup; its 1400 pixels and its
value boxes that show whether they apply or not are still there.

## 2026-11-14: The home screen and the Advanced Timeline Control as the owner drew them, version 1.0.76
Landed: the owner drew both windows himself and measured them; the program now follows those drawings. On the home screen the
profile stands above the file list and is twice as wide as it needs, "Items: N" moved to the Progress line at the right edge of
the list, Import List and Export List left the column beside the list for the bottom row with air after Add URL, that column
holds five buttons, "Videos at the same time" ends at the list's right edge, and the bar is as wide as the list with the
percentage in it. "Include subfolders" left the main window and is now a tick box inside the Add Folders window, kept when a
folder is really picked.
The Advanced Timeline Control stands in two columns, one sentence per line, with only the box of the chosen answer on the line
and shortened wording; its buttons stand in the free space under the right column, and it is 846 pixels wide where it was 1400.
Every value kept in a profile file stayed exactly as it was: only the words on screen changed.
Found by the reviewers and fixed: a Cancel there left the wrong box on screen, a field without words had no name in the message
that says a value could not be used, the Add Folders window changed the Include subfolders setting even when it was left without
a folder, the hover texts still named the old labels, and the message line of the Settings windows moved when the buttons did.
Open: the owner tests 0.0.65 to 1.0.76.

## 2026-11-14: The sort line off with an empty list, version 1.0.77
Landed: the owner saw that the four move buttons and the Name and Date buttons still looked usable with an empty file list.
Now the word "Sort:" and the Name and Date buttons are off whenever the list is empty, as they already were during a run, and
every move button that is off draws its sign in the window's greyed button text colour instead of the normal one, so a button
that cannot be used also looks that way. The signs are drawn again whenever the buttons change, so they keep following a change
between light and dark windows.
Found by the reviewers and fixed: the test of the greyed sign looked at one of the four buttons only, and it worked out the
colour it expected with the same call as the program, so reading the greyed colour of the wrong part of the window would have
gone unnoticed; the test now sets a colour of its own and checks all four buttons.
Open: the owner tests 0.0.65 to 1.0.77.

## 2026-11-14: The sheet carries its video and its moments behind the picture, version 1.1.78
Landed: the owner saw that the reference program's viewer starts a video at the moment of the thumbnail you double-click, and
that a plain .jpg is enough for it. Taking its own sheets apart showed why: behind the finished picture stands a packed block
with the video's path and every thumbnail's rectangle and moment, and the picture ends where it always ended, so every picture
viewer shows it and stops there. Chrono Thumbnails now writes that same block, in the same shape: a .NET BinaryFormatter
stream, gzip-packed, between the markers (D-028). Our own reader reads it back and reads the reference program's sheets as
well.
Found by the reviewers and fixed, in seven rounds: the block overwrote the end of a TIFF sheet, so no TIFF opened any more; the
stream wrote every object inside the member that points at it, which a real .NET reader cannot follow, so it lost the video and
the thumbnails (Mono's own reader proves it now reads them); lines of text were written again and again instead of once; the
room of a list did not double; one field was written in the wrong size and one in the wrong bean, where it fell away silently;
the list of chosen times and the grid of cells had the wrong shape; the corners of the time stamp, the three answers of the
density and the longest time for one sheet were written with the wrong numbers; the timeline direction was the wrong way round
(the reference program's own sheets settled it: 1 is row by row); four fields in percent were written as whole numbers and lost
their value; a damaged or hostile block could make the reader take gigabytes of room, hang on a length that never ends, or fail
with an error instead of simply giving nothing; and a value too large for its place could stop a sheet. The tests grew with
every round: the block of a real sheet is now read back and checked against the sheet's own grid, its settings, its planned
moments and the pixels of the drawn picture.
Open: the owner tests 0.0.65 to 1.1.78.

## 2026-11-14: A viewer of such sheets opens ours and plays from them, version 1.1.79
Landed: the owner tried 1.1.78 on Windows and the viewer of the reference program shut down on our sheets. Ten probe files,
each changing one thing, showed why: that viewer shuts down on any picture it finds no block it can read in (its own sheet
without its block kills it too), our pictures are fine, our bytes are fine — .NET itself rebuilt the reference program's own
classes from our block without an error — and the one thing it cannot do is find classes under names it does not know. Since
1.1.79 the block carries the names such a viewer looks its classes up by. The owner changed OR-7 for it: those names stand as
values in the block's own module and in its tests, and nowhere else at all.
Open: the owner tests 0.0.65 to 1.1.79.

## 2026-11-14: The README, with a light and a dark picture of every window
Landed: `README.md` for the first GitHub page: what the program is, what it does, how a sheet is made, how it is installed on
Linux and on Windows, how it is run from the source, and the licence with its credits. Every picture was made by the program
itself from Blender's open movies, in a light and a dark version, and GitHub shows the one that fits the reader's theme. The
pictures live in `art/readme/`, which is pushed; the owner's own artwork in `art/` stays private (OR-16, new).
Found by the reviewers and fixed: the text promised things the program does not do (a shuffle that gives another sheet every
run, rounded corners, reading other programs' sheets, a sheet in parts for any long film, films from video sites), it was
vague about where the sheets go and what is needed to run it, it called the licence AGPL-3.0 instead of AGPL-3.0-only, it
credited one film and not the other, and the first picture of the example sheet was a black frame. The push would also have
taken the owner's private artwork with it.
Open: the owner tests 0.0.65 to 1.1.79 and reads the README.

## 2026-11-15: OK and Cancel on the bottom of their row, version 1.1.84
Landed: in the profile window the bottom row is as high as the two lines the status line keeps, and the buttons were centred in
it, which left five pixels of nothing under them on top of the window's margin. The message now stands on the top of the row
and OK and Cancel on the bottom, so below them only the margin is left: 16 pixels became 11 (D-015). The window keeps its
height and nothing else moved.
Open: the owner tests it.

## 2026-11-15: The profile window has a smallest size, version 1.1.83
Landed: the profile window cannot be made smaller than the size at which every group still fits, so dragging it down no longer
brings scroll bars (D-015). The floor is its natural size, capped by the free screen area: on a screen with less room than that
the window is still allowed to be smaller, because OK and Cancel must stay in sight, and there it scrolls as before. The floor
is worked out when the window is first shown, also when it opens at a size kept from an earlier visit, so a kept size that is
too small opens at the floor instead. Measured: on a 1920 x 1040 screen the smallest size is 904 x 583 and no bar ever shows;
on a 1366 x 500 screen it is 904 x 496 and the groups scroll.
Open: the owner tests it.

## 2026-11-15: A taller window gives its height to the header text box, version 1.1.82
Landed: the room left over when the profile window is dragged taller goes to the Header text box, which grows with it; until now
it became empty space under the groups, in every version (D-020). The grid row of the header text group takes the spare height,
its cell gives that height to the group, and inside the group the box takes it rather than the Variables lines under it. At its
natural size nothing changed: the window is 904 x 583 and the box three lines.
Two tests carried numbers from before 1.1.81 and were put right: the window's layout number is 5, and the small-screen test
uses a 1366 x 500 screen because the window now fits in 600 without scrolling.
Open: the owner tests it.

## 2026-11-15: Preview with the window buttons, the status line beside OK, version 1.1.81
Landed: the owner's design for the bottom of the profile window. Preview… left the bottom row and now stands in the right-hand
button column under Background, a gap below the buttons that open a window, because it does something itself. The status line
moved into the bottom row, left of OK and Cancel, where it always keeps room for two lines: a message appearing or going now
changes nothing on screen, and the empty line that used to stand under the groups is gone. A message that does not fit in two
lines is on hover in full. The window is 583 pixels high at its natural size, where 1.1.80 was 597 and the version before that
736 (D-015), and its layout number went from 4 to 5, so a size kept by 1.1.80 is left alone.
This is the second half of the owner's two screenshots: 1.1.80 made the header text box three lines high, and this version puts
the bottom of the window as he drew it. He asked for it without tests and without reviewers, as a change of places and heights
only; the type check ran clean on Linux and on win32, the test suite was not run.
Open: the owner tests it.

## 2026-11-15: The header text box is three lines high, version 1.1.80
Landed: in the profile window the "Header text" box asks for three lines instead of six, as the owner drew it, so everything
under it and the window itself move up: 736 pixels high at its natural size before, 597 now (D-020). The window's layout
number went from 3 to 4, so a size kept by an older version is left alone and the window opens at its own size once.
Found by the reviewers and fixed, in four rounds: the first attempt changed nothing a person would see, because a plain text
box asks for a fixed 192 pixels whatever it must hold, so lowering its smallest size saved not one pixel; then the box still
came out half again as high as it promised, because the height was measured in a font with no size of its own while the box
draws at nine points; then it was still four lines, because a text box also says it can never be smaller than about seventy
pixels, which the layout took instead; and then the three lines still scrolled at some font sizes, because a font's line
height is not the height the box lays a line out at. The height is now laid out the box's own way, and the last pixel is
measured, not guessed: over two fonts, nine sizes, four text margins, three borders and five line counts the box keeps a
scroll bar until it is one pixel taller than its text, and the new test holds the box to both ends of that.
The tests were weak in the same way, three times over: they repeated the numbers in the code instead of looking at the box.
They now put three lines in it and then four at five font sizes, and watch when the scroll bar appears.
Open: the README's two pictures of the profile window were made before this change and show the old, taller window.
Open: the owner tests 0.0.65 to 1.1.80.

## 1.2.86 (2026-12-08): the icon in art/, the LICENSE, the README for GitHub
The application icon is `art/chrono-thumbnails.svg`, in git; the stored Windows `.ico` is gone from git, and the Windows build
and `install.ps1` make it from the SVG each time (`packaging/make_windows_icon.py`); `install.sh` and the `.deb` and `.rpm`
use the SVG from `art/`. The `LICENSE` is the AGPL-3.0 text in a new layout. The README is written again in the style of the
owner's other programs, with every picture made again from this version in light and dark (`art/readme/`, now in git, OR-16)
and an example sheet of Tears of Steel. The first push to GitHub (OR-9, the owner's go-ahead of 2026-12-08).

## 1.2.87 (2026-12-08): the new delivery workflow

The delivery scripts of the language folder replace `gitpush.sh`, `build-release.sh` and `git push development main` (the
owner's conversion of every project). The package files are named with hyphens (`packaging/package_linux.sh`,
`packaging/chrono-thumbnails.iss`, `packaging/build_windows.ps1`, `packaging/PACKAGING.md`, `README.md`), and the Windows
setup also installs `LICENSE` next to the program (the owner). The program itself is unchanged.

## 2.0.100 (2026-12-08): one Settings window with a drawing pane of the sheet

The setup windows were designed again from scratch (D-029), after an inventory of every setting and a long talk with the
owner. One window "Settings" replaces Profiles, Environment, Settings and the smaller option windows: a sidebar of nine fixed
items (Profiles with Layout, Moments, Tiles, Header and Background under it; Files, Extra files, Program), a profile row in
the style of Chrono IP Scanner with new, rename, delete and a ⋮ menu with Save as, Import and Export, and OK, Apply, Cancel
and Restore Defaults at the bottom. A drawing pane at the right of the profile pages shows the sheet as numbered rectangles for
a sample video, at once with every change; its Preview button makes the real sheet of a video. The tile height, the frames
that do not fit and the sheets that exist became one choice each, Multi-Files moved into the profile, and whatever does not
apply is greyed with the reason on hover. The main window lost its left column for one Settings button under Clear All,
opened by Ctrl+S. Older profiles and settings are converted by the old rules; for 2048 combinations of the merged settings,
four video shapes and lengths, the sheet plan was compared with 1.2.87 and found the same. Messages now name a field by its
full name, as the labels are shorter. The reviewers found that OK, Cancel and Esc left a running preview going and that a
rename refused the profile's own name or a change of its case alone; both are fixed, with a test each.
Open: the window's least size is about 1120 x 795 pixels, so it fits a 1366 x 768 screen only in width.
Open: a profile with both Incremental filenames and Prevent collisions on now says 0 for preventCollisions in the block
behind its sheets; the names of the sheets are the same.

## 2.0.101 (2026-12-08): the size of the Settings window

The owner's mockup: the Settings window opens at 1080 x 580 pixels the first time and goes down to 780 x 580, the title bar
and the frame included, at 100 % scaling (before: the size of its tallest page, about 1120 x 795 at the least). Every page
stands in a place that scrolls, sideways too, so the sidebar, the profile row and the buttons stay where they are; the
drawing pane keeps its least width. The sidebar is 160 pixels wide and ends level with the pages, above the row of buttons,
which stands under the pages only. The header text box is 120 pixels high instead of growing with the window, and grows with
its lines without a scroll bar, moving what stands below it down. The README pictures of the Settings window were made again
at the first size. One round of reviewers found nothing real.
Open: on Wayland the frame may not be known yet when the window sizes itself (see `STATUS.md`).

## 2.0.102 (2026-12-08): scroll bars only where needed

The owner: a page gets a scroll bar only when its content really does not fit. The place of the layout type's group was as
high as the tallest type, Mosaic, so Automatic and Fixed scrolled through empty room; it is now as high as the chosen type.
Tiles stands in one column, Time on each tile below Look. The header text box gives way: it starts 120 pixels high, grows with
its lines while there is room and then scrolls itself, and when the window gets lower it shrinks, down to two lines, while
the groups below it keep their size. The Mosaic's layout boxes are 16:9 of their width. Each new test failed on 2.0.101. One
round of two reviewers found nothing real.
Open: at 780 x 580 the Layout page of Fixed (496 pixels needed, 441 there) and of Mosaic is taller than the room and scrolls;
Automatic fits.

## 2.0.103 (2026-12-08): the preview's progress in the pane, Enter means OK

The owner: the preview's progress stands in the drawing pane, right of [Preview] ("Frame 6 of 20…"), and so does why a
preview could not be made; the line beside the buttons no longer carries them. Every button of the Settings window but OK
lost Qt's auto-default, so Enter means OK whichever button has the focus (Restore Defaults looked like the default once it
had the focus). A sideways scroll bar only when needed: the place of the layout type's group is as wide as the chosen type,
not as Mosaic; on the other pages the widest visible line sets the width, so nothing changed there. Each new test failed on
2.0.102.

## 2.0.104 (2026-12-08): a file window can be made narrower than its list of file types

The owner: the "Files of type" list of the file windows asked for the width of "Videos (" with all 32 extensions, so the
window could not be made narrower than that text (on Linux it asked for 1479 pixels). The list now asks for room for about
20 characters and shows all its text when opened; every file window of the program is made in one place, so all of them
follow. The test failed on 2.0.103. No reviewers: only a size changed (G-9.3).

## 2.0.105 (2026-12-08): the page place at least 700 pixels wide

The owner: the place of a page is never narrower than 700 pixels (it could be squeezed to almost nothing), so the window's
least width is what that place, the sidebar and the open pane need: 902 pixels with the pane closed, 1150 with it open,
without the frame (before: 780). Opening the pane widens the window by what is missing; a wider window gives its extra width
to the open pane, or to the page when the pane is closed; a narrower one takes from the pane first. The window first opens
at its least width with the pane open, 580 high (before: 1080 x 580). A reviewer found that on a screen narrower than that,
such as a small laptop at 125 % scaling, OK and Cancel fell off the screen; the owner decided (Q209) that the window is then
as wide as the screen and the page place gives up what is missing and scrolls. Each new test failed on 2.0.104.

## 2.0.106 (2026-12-08): Noto Sans Mono as the header's default font

The owner: the default font of the header is Noto Sans Mono, regular and bold, which comes with the program with its licence
(SIL Open Font License 1.1); the header text box is typed in it. Profiles that hold Roboto Mono keep it, so Roboto Mono stays
in the program. The tests failed on 2.0.105. No reviewers: only a font changed. The package check of the changelist could
not be added: `packaging/extend/package-check.sh` does not exist in this project.
Open: the program appears 1.25 times larger on the owner's Windows machine at 100 %; the sizes wait for the cause (Q215).

## 2.0.107 (2026-12-08): the page place at least 560 pixels wide

The owner: the page place can be dragged down to 560 pixels instead of 700 (the window: 762 with the pane closed, 1010 with
it open, plus the frame). The owner had approved 560 before 2.0.106; the builder held it back for a theory that the program
appeared 1.25 times larger on the Windows machine, which the owner's next screenshot (1 to 1) showed to be wrong; the theory
is withdrawn. The test failed on 2.0.106. No reviewers: only a size changed.

## 2.0.108 (2026-12-08): the page place at least 520 wide, every page fits

The owner: the page place goes down to 520 pixels, and no page may need more (the owner saw the right edges of the Header
page cut off at 560). The header's variables, fixed lines of six since 0.0.70, wrap with the width; the label sets its own
height for its width, because Qt's height-for-width made the page scroll before the header text box gave way (the reason
for the fixed lines in 0.0.70). The header's Position and the watermark's Corner got a line of their own: the font line with
the longer name of Noto Sans Mono was 549 pixels. Every page now needs 478 pixels at most (Files). The tests failed on
2.0.107.

## 2.0.109 (2026-12-08): the pane opens again while dragged, page place 500

The owner: a drawing pane dragged past its least width folded and hid at once, which took the handle away from under the
mouse; now it folds to nothing and stays, opens again when the mouse goes back, and closes only when the handle is let go
there. The Mosaic's names stand above their boxes, the three slots side by side (the Mosaic needs 454 pixels); every
[Color] button is 60 pixels wide; the page place goes down to 500 (the widest page, Files, needs 478). The tests failed on
2.0.108.

## 2.0.110 (2026-12-08): the header variables at the top, as high as their lines

The owner: the wrapping variables of 2.0.108 stood centred in an area as high as their lines at their narrowest width (238
pixels for 51 of text), which made the Header text block about 442 pixels high; they now stand at the top and ask only for
the height of their lines at their width (the block: 221). A fault of 2.0.108, found by the owner. The test failed on
2.0.109. No reviewers: only a height and an alignment changed.

## 2.0.111 (2026-12-08): every list as wide as its choice

The owner: the Moments page scrolled sideways on his desktop. The cause: the list "When they do not fit the grid" took the
width of its longest entry, "several sheets plus one with all frames" (247 pixels offscreen, more with a larger font). Every
list of the Settings window is now as wide as the choice it shows and follows a new choice; opened, it is wide enough for
every entry. Both reviewers of round 1 found that a choice the program shows (another profile, Restore Defaults) did not
resize the list, as its signal is blocked then; fixed and tested. The test failed on 2.0.110.

## 2.0.112 (2026-12-08): "When they do not fit:"

The owner (Q218): with "several sheets plus one with all frames" chosen, the line of "When they do not fit the grid:" made
the Frames group 543 pixels wide on his desktop. The words are now "When they do not fit:", on the page, in the messages and
in README.md, which saves about 60 pixels. The test of the label failed on 2.0.111; its width part passes on the smaller
test font already.

## 2.0.113 (2026-12-08): the page place at least 515

The owner measured that Mosaic needs 515 pixels on his desktop; the page place is now at least 515, no longer 500.

## 2.0.114 (2026-12-08): a package check and new README pictures

`packaging/extend/package-check.sh` checks in every test container of `build.sh` that Noto Sans Mono, regular and bold, and
its licence are in the installed package (the item of 2.0.106 that could not be done). The six pictures in `art/readme/`
are made again from this version by `scratchpad/readme_pictures.py`, with an empty settings folder. D-029 and ROADMAP say
515 where they still said 500; a test is named after the least page place instead of 500. The owner closed Q219: a profile
that had both Incremental filenames and Prevent collisions on keeps 0 for preventCollisions in the block.

## 2.0.115 (2026-12-09): a cogwheel beside the profile

The owner asked for a cogwheel just right of the Profile list that opens the Settings window, exactly as the Settings button.
The cogwheel is a new one-colour picture, `src/chrono_thumbnails/ui/resources/icons/cogwheel.svg`, which the program paints in
the window's text colour, greyed while a run goes (D-018 item 18). The package check also checks that the picture is installed.

## 2.0.116 (2026-12-09): step 1 of Settings > General, the theme

General is the first section of the Settings window and holds Theme, the field that was Colours on Program, as three round
buttons (D-030). Fusion draws on Linux too, with the program's own colours, outlines of tick boxes and round buttons from
Chrono IP Scanner, and on Linux the program's own OK, Cancel and Close icons from Chrono IP Scanner's light and dark sets. The
Settings button and Ctrl+S open General, the cogwheel Layout. The progress bar's style is now made from the style under the
program's own layer, which has no name of its own. The package check also checks the six icons.

## 2.0.117 (2026-12-09): Up to General, and Apply only with changes

The owner found that Up on Layout stopped there: Profiles sends the choice back to Layout. Up on Layout now goes to General.
Apply is grey while nothing differs from what was last kept, compared value by value (D-030 items 7 and 8).

## 2.0.118 (2026-12-09): step 2 of Settings > General, UI Scaling

Chrono IP Scanner's program_scale, scaled_style and scaled_sizes translated to Python, with Chrono FTP's port of exact_font, and
the outlines and button icons of 2.0.116 moved into the one scaled style (D-031). The UI Scaling slider on General applies when
it is let go; Cancel puts it back. Every fixed size of the Settings window, the drawing pane, the field editors and the main
window follows the scale; the pane's width and the list's columns are kept at 100 %. Measured at all 31 scales in both themes.
The reviewers found that Cancel kept the Settings window's place at the size of the scale it took back; it now takes its size
first. The Settings test that failed now and then (P1) failed every time after the scaling tests: Qt widened the window past
its screen after it had been fitted. The window now fits its screen again whenever it grows past it.
The second round found that the slider showed 200 % for a damaged stored 500 while the program ran at 100 %, and that the mouse
wheel over the slider rescaled the program while the page was scrolled; both fixed.

## 2.0.119 (2026-12-09): UI Scaling, lines on whole pixels and the Settings window on its screen

The owner's test of 2.0.118 showed faint and double lines at 135 and 170 %, and the Settings window's buttons below the screen above
160 %. Every part is now drawn at its real size, with Fusion's own sizes scaled through the dots per inch of the font metrics, so a
line of one pixel stays one pixel; measured on the edges of every kind of control against 100 %. The least height gives way to the
screen, and a window grown past the bottom moves up (Q227). The other Chrono programs with this scaled style draw the same way and
show the same lines.
The reviewers found the frame's right line of a group box a pixel outside the box at 170 % (it is now kept inside), a tick box in a
group box's title drawn with the scaled dots per inch (the group box is drawn as before), and a window moved to a lower screen that
kept the least height of the taller one (it now fits the new screen).

## 2.0.120 (2026-12-09): Check for updates and Factory reset on Settings > General

Step 3 of the General section (D-032). Chrono FTP 1.0.71's update engine is taken over as `engine/releases.py` and `engine/updates.py`;
`ui/updatewindows.py` offers an update with Update, Skip this update and Later (Q228), and Update downloads, installs and restarts by
itself. Factory reset deletes the settings folder and starts again (Q223). The owner reported that Denon Remote now and then did not end
on Restart; every Chrono program waits for the old copy the same way, so the fault is a copy that does not end. `ui/leaving.py` ends the
program without asking any window and ends the process at once; a test runs an old copy with a busy worker and a window that refuses
to close in a process of its own and sees it end and the new copy start. jeepney is in the Linux package and checked there.
The first reviewer round found an offer from Check now that could not be clicked under the Settings window (it now stands on it), a
window left without buttons by an unexpected error in the download or the install (any error now shows Close), a window that could
be closed while the system's installer asked for the password, which lost the restart (it now stays until the install is done), and
a Check now during the automatic check that said nothing (it now says Checking and checks once that one is done).

## 2.0.121 (2026-12-09): Language on Settings > General in thirteen languages

Step 4 of the General section (D-033). Chrono FTP 1.0.71's language engine (`core/language.py`) and its switch while the program
runs (`ui/languageswitch.py`) are taken over (Q220). Every text the program shows, the 127 profile fields included, goes through `_()`;
glued sentences became whole ones with named fields, and counts take their plural form. Language stands first on General with the
owner's thirteen languages (Q230), each in its own words; a pick shows at once, Cancel puts it back. The header text of a sheet stays
as typed (Q229). The template `chrono-thumbnails.pot` (664 texts) is made by `packaging/update_translations.sh`; twelve translator
agents made the `.po` files. Qt's own words come from Qt's translations, and for pt_PT and nb from Chrono IP Scanner's; Noto Sans JP
is used where Japanese has no font. The packages carry all of it and the package check looks for it.
The translations were checked by two checkers per round for eleven rounds, until every language came back clean; along the way the
template lost xgettext's false python-format mark, so "% empty" could be translated naturally. Four code reviewer rounds found the
translations missing from the package data (so from every build), the sort buttons, the file list's headers after a second change,
the cogwheel's hover text and the greyed answers' hover text not following the language; each is fixed with a test.

## 2.0.122 (2026-12-09): Chrono Thumbnails starts again on Windows after Factory reset
The owner found that on Windows the program closed after Factory reset and never came back. The waiter that starts it again, a
hidden PowerShell, was started with DETACHED_PROCESS; on the Windows machine such a PowerShell ends at once without running its
command. Started with CREATE_NO_WINDOW and its own process group it runs, and starts the program after the old copy has ended
(tried on the desktop). The test now checks the flags. The update path (the setup starts the program) worked on the Windows machine.

## 2.0.123 (2026-12-09): -nograb for Qt, and the messages name today's labels
Qt gets -nograb at every start (L-10), so on X11 an open dropdown or menu no longer takes the keyboard of the whole desktop; the
program's own sys.argv stays without it, and a test checks both. Fourteen US English messages still named labels of before the one
Settings window (Combine in pack, Your folder, Output folder, Environment, X Tiles and Y Tiles, specific timestep, Randomize, Extend
the matrix, Timeline Flow); they now name today's labels and pages, worded as the translators already had them. Every translation kept
its text under the new English; en_GB took the new English.

## 2.0.124 (2026-12-09): The file window's "Look in" and "Files of type" in the chosen language
The owner found the Dutch file window still showing "Look in:" and "Files of type:" in English. Qt 6 asks for "&Look in:" and
"Files of &type:", with their shortcut letter; Qt's own files of nine of the languages (da, es, fr, it, nl, nb, pt_PT, fi, ja) have
only the old words without it. The program's own translations/qt/qtfix_<code>.ts give the two words, Qt's own wording with a shortcut
letter, and are loaded after Qt's own file so Qt asks them first. A test opens the file window in every language.


## 2.0.125 (2026-12-09): "Files of type" shows only the name; every Settings page opens in every language
The owner: on Windows the Add videos window listed every video pattern after "Files of type" and could not be made narrower than
that line; the fix of 2.0.104 worked on Linux only. Cause, measured on the Windows twin's desktop: given its file types when it is
made, Qt's file window measures the list at once (1173 px) and keeps that after the size policy changes, so the window could not go
below 1403 px. The file types now come after the policy, and QFileDialog's HideNameFilterDetails shows only "Videos", "All files"
and the like; the window goes down to 380 px there. The owner also found the Settings sidebar showing "Indeling" lit with General
in view: the window took the translated words of a row for its page, so in every language but English only General opened, and
Restore Defaults and the Moments drawing missed their page too. Each row now keeps its page as data. Tests: the names without
patterns, and every sidebar row in Dutch; both fail on 2.0.124.


## 3.0.130 (2026-12-09): Every window remembers its place; every dialog box is fixed
Step 1 of changelist 3.0.130 (autonomous mode). The owner's screenshot of 2.0.125: the file window did not remember its place. Every
window where the person works (the eight file windows, Choose font, Add URL and the Preview) now keeps its size and place in
settings.json under a fixed key of its own and opens there again; the first time, or when its place is on no screen, centred on the
main window. The Settings window keeps its place under the fixed key settings_window instead of its title; the place under the old
key is read once. Every dialog box (Video Extensions, Colour, New and Rename profile, Update available, every message and question)
has a fixed size, no maximize button, and opens centred on the main window. Qt's message boxes shrink to their text inside their own
showEvent, so the helper centres again at each size taken while showing. Choose font has one way to open; it now hides the scaled
copies of a font too. New helper ui/windowplace.py; tests in tests/ui/test_ui_windowplace.py (22), failing on 2.0.125.


## 3.0.131 (2026-12-09): The audit findings a person sees
Step 2 of changelist 3.0.130 (sections B and C, autonomous mode). Each finding was confirmed against the code first; part 4 #6
(texts put together from a value stayed in the old language) was not real: the program's own _() texts are made again with their
values after a change of language, so it was dropped. Fixed: untranslated and pieced-together messages (now whole sentences naming
the field as on screen, translated in all twelve languages), Python error names as reasons, Windows profile names, silent fallbacks to
another choice, swallowed errors, the PowerShell quoting of a typographic quote (checked on the Windows twin), widths fitted to
English, unscaled pane sizes, the header text box height after a profile switch, the import's text replacement, the 1024 limit, the
translated All, ffprobe's reason on hover. Also fixed: the place filters of 3.0.130 could lose their fields when Python collected
them; they are now held while their window lives. Tests: tests/test_audit_seen.py (17) and tests/ui/test_ui_audit_seen.py (8), each
failing on 3.0.130.


## 3.0.132 (2026-12-09): The audit's fragile and structure findings
Step 3 of changelist 3.0.130 (section D, autonomous mode). Every finding of groups A, C, D, E, F and G was confirmed against the code;
the outcome of each, with the reason for every one dropped, is in section 4 of the private audit report. State as data (RowState,
the message lines, CancelledJob, the pane's shape, one record per visited profile); the choice values as constants in
config/fields.py; faults of the program raise; numbers named and sizes scaled; resources closed on failure; copied code merged;
engine/sheetrules.py takes the profile's translation into the sheet's rules out of ui; engine/videoframes.py, which nothing called,
is gone; every timer, processEvents and blockSignals that stays says why. Found on the way: the Settings window opened on a damaged
profile hid its problem, and a new profile under a deleted one's name showed the deleted one's problems. Tests:
tests/test_audit_fragile.py (9) and tests/ui/test_ui_audit_fragile.py (10); 17 fail on 3.0.131, the 2 guards (rules and hovers) pass
there, the code having been right.


## 3.0.133 (2026-12-09): The window tests in Dutch, and no decision by a shown text
Step 4 of changelist 3.0.130 (section E, autonomous mode). tests/conftest.py: --language runs every window test with the program in
that language; 53 tests that check the US English words carry english_words, 15 that found a widget by its words now find it by key,
role or place (the Stop question's buttons by role among them, which also removed 7 errors at teardown). The Dutch run found one
fault: the Settings window, scaled down and then cancelled, came back wider when the least width had held it at the smaller scale;
the scaling now works from the size it asked for. tests/test_no_shown_text_logic.py refuses a shown text in a comparison or lookup;
on 3.0.131 it finds the three places fixed in 3.0.132. Both runs: 368 window tests pass; 537 other tests pass.


## 3.0.134 (2026-12-09): Lists and menus inside their window, the pane that widens and narrows the window
Changelist 3.0.134 of the owner (D-035). Check for updates says Never where it said Off, in all 13 languages; the kept value stays
off. Opening the drawing pane widens the Settings window by the pane's width and closing it narrows it by that width again, the page
keeping its width; on a screen without room it grows by what fits and gives back only that. Check for updates is 100 wide, scaled,
wider only where its words need it. ui/popupplace.py keeps every dropdown list and menu inside its own window; the ⋮ menu opens to
the left of its button. The language list shows 20 rows. The source line references in the translation files were brought up to
date. Tests: tests/ui/test_ui_inside.py (8) and two new pane tests, each failing on 3.0.133; three tests of the old behaviour follow
the owner's new rules. Reviewer round 1 found that a pane dragged open from the strip, which takes its width from the page, still
narrowed the window when it closed; closing now gives width back only when opening took it (a guard test; that fault never existed
in 3.0.133).


## 3.0.135 (2026-12-09): One rule for the pane and the window width
Changelist 3.0.135 of the owner (D-035 item 3). 3.0.134 widened the Settings window only for the (i) button and the strip, so going to
General, Files, Extra files or Program, where the pane is not shown, left the window as wide as before. Now the pane itself tells the
window each time it appears or goes, whatever the reason, and the window widens or narrows by the pane's width; the special cases of
3.0.134 are gone. A drag on the strip widens the window as the pane opens. The kept size is the size without the pane, with the width
it gave the pane under settings_window_pane; an older kept size is read once as holding the open pane. Narrowing waits one turn, as
a switch of page hides the pane before the new page shows. Reviewers found three faults of this work, fixed: a maximized window kept a pane width its normal size never had, so it came back
narrower; a window restored on a smaller screen gave back more than it grew; a window kept maximized had the pane taken off its size.
Tests: seven new, each failing on 3.0.134; the 3.0.134 pane tests follow the one rule. Round 3 of the reviewers found nothing.


## 3.0.136 (2026-12-09): The Settings window sized by its inside, 24 pixels above the buttons
Changelist 3.0.136 of the owner (D-029). Measured on the owner's KDE desktop: the window came out 598 high, not 580, because the frame
was measured before KDE reported it and a frame without side borders was taken for unknown, so a 24 pixel title bar was guessed where
KDE draws 42. The least and first size are now the inside, 720 x 550 at 100 %, scaled; the title bar is the desktop's. The space
above the buttons was 33, not 24: the message beside them kept room for two lines; it now has one. frame_size counts a frame of
width 0 as known. Reviewer round 1: a long message wrapped to a second line that was cut off; it now ends in "…" on its one line.
Round 2 found nothing. Tests: six new or changed, each failing on 3.0.135.


## 3.0.137 (2026-12-09): Settings > Files, radio buttons one under the other
Changelist 3.0.137 of the owner, from a mock-up he approved (D-029). On Files, Name and Videos whose sheets exist show their answers
one under the other, as Save sheets and When the name is taken already did; the answers of one group start at the same place, also
after a change of language; A new folder for each run has its own line. The other pages are unchanged. No reviewers: the change only
alters how the page looks. Tests: three new, each failing on 3.0.136, and a guard that another page stays side by side.

## 3.0.138 (2026-12-09): Noto Sans 10 pt in every window
The owner: Noto Sans at 10 points is the font of the windows on Linux and Windows. The four Noto Sans files and their licence come with
the program (Windows has no Noto Sans); the window tests use the same font. Built at the owner's word with 15 window tests failing in
Dutch: the main window is wider than the 800-pixel test screen, and Files (670) and Moments (515) need more than their place in Dutch.

## 3.0.139 (2026-12-09): Videos at the same time 50 pixels narrower
The owner's mock-up: the number box at the bottom right of the main window is 50 pixels narrower than Qt's own width (97 to 47 at
100 %), at every scale. No changelist and no reviewers at the owner's word; the related window tests, types and layers pass.

## 3.0.140 (2026-12-09): The program's own Dark and Light themes
The owner: one table with every colour, Dark and Light, like Breeze and like 1.1.84, nothing from Qt, Fusion, KDE or Windows, the
same on both systems, also in the file windows. themes.py holds both tables; themedraw.py draws the parts whose colours Fusion
made itself; themeicons.py draws every icon. The slider handle keeps straight sides, so its edge stays on a whole pixel at every
scale. No changelist and no reviewers at the owner's word; the related window tests, types and layers pass.

## 3.0.141 (2026-12-10): four differences from the application requirements
The owner chose differences 7 to 10 of the comparison with APPLICATION-REQUIREMENTS.md: Dark base and indicator_fill #1A1C1F
(3.4); on Linux Restart (default) and Close after the install instead of a restart by itself (7.6), and after Close a check that
finds the installed version shows Restart without downloading again (Q251); 24 above the Update available window's buttons and
12 between the main window's edge and its content, scaled (2.5). Restart during a run started after Update asks first, as Update
does. Two new texts in the 12 languages, written by the builder. Eight new tests, each failing on 3.0.140.

## 3.0.142 (2026-12-10): radio buttons beside their label, or below it when they do not fit
The owner's screenshots and Q253, Q254: the lining-up of 3.0.137 is gone; each label's radio buttons start right behind it, and
stand below it, 24 further in, when the line would be wider than the page at its least width (PAGE_WIDTH, now in optionwindows).
Judged at the start and at every change of language or scale, never on a resize. In Dutch and German "When the name is taken"
goes below; Files in Dutch needs 442 pixels instead of 624. Five new tests, each failing on 3.0.141.

## 3.0.143 (2026-12-10): the percentage box of Move each frame is 40 pixels wide
The owner (Q255): made for 2 digits, half of the 80 of every number box, scaled, never wider; FIXED_NUMBER_WIDTHS in
optionwindows. "99" fits in the program's font. In Dutch Moments now fits its page; one Dutch Settings test of P2 is left.

## 3.0.144 (2026-12-10): Skip this update at the left of the update window
The owner's screenshot: [Skip this update] alone at the left edge, a stretch, then [Update] and [Later] at the right; it is made
first so Tab goes in the order shown. One new test, failing on 3.0.143.

## 3.0.145 (2026-12-11): Settings reopens as wide as it was closed; the window tests pass in Dutch
P2.A: the ellipsis test's short text did not fit the Dutch room (129 against 123 pixels), now "a mes". P2.B: the window-place
tests get a 1600 x 1000 screen, as test_ui_windows does; the 800-pixel offscreen screen was narrower than the Dutch main window.
That screen showed Q256: the first opening gives the pane its least 240, not kept, so it reopened at 320 and the window 92 wider;
keep_place now keeps the first width. Also 12 pixels: the least width was still stale (977) when restoreGeometry ran; the layout
is settled first. The new test fails on 3.0.144.

## 3.1.146 (2026-12-12): the Settings window as the requirements say (D-037, step 1)
The owner's comparison with the application requirements document, points 1 to 6 and the 2-pixel gaps: the title
"Chrono Thumbnails - Settings"; a window with minimize and maximize; OK, Apply and Cancel in the order Qt's QDialogButtonBox gives
for the system (ownwindows.in_system_order), none the default; the Unsaved changes and Restore defaults questions made by
ownwindows.choose, which places buttons at the left and the right edge; 6 pixels between answers one under the other. Tests: a
question no test answers fails the test (conftest), Chooses answers one. Found on the way: the throw-away button box was also given
deleteLater while Python owned it, which deleted it twice and crashed the test run now and then; it is freed by Python alone.

## 3.1.147 (2026-12-12): General, language, theme and scaling as the requirements say (D-037, step 2)
Points 7 to 19 of the comparison: title case of Check Now and Delete All Settings, "UI scaling"; Quarterly (90 days); the Check
for updates list 30 % wider than its longest entry; no hover on Language; the Language list in-use first, then alphabetical; the
computer's language as the default (language.matching; the Windows setup writes language.txt); --dark and --light; Page Up and
Down 5 %; ui/fixedplaces.py translated from Chrono IP Scanner; the tests on a 1920 x 1080 offscreen screen, two tests of a narrow
screen given one of 800 x 800 themselves. The new tests fail on 3.1.146.

## 3.1.148 (2026-12-12): the update sequence as the requirements say (D-037, step 3)
Points 20 to 30 of the comparison: the installer found by the end of its file name; contents 420 pixels wide; the texts of the
table in 11.7, none naming the program, with "the answer was not GitHub's" and the error number new; Update available with Skip
This Update, Update and Close; the download with only Stop and a Download stopped box; Update downloaded with Install and Close;
on Linux Installing update with only Cancel, which asks PackageKit to cancel, an Installation cancelled box, and Install offered
again after a refused password; Update complete with Restart and Later; no question about a run; a source copy starts again
through .venv/bin/chrono-thumbnails. The new tests fail on 3.1.147.

## 3.1.149 (2026-12-12): Factory reset as the requirements say (D-037, step 4)
Points 31 to 33 of the comparison: the warning's text word for word, Reset at the left and Cancel at the right (ownwindows.choose),
no line about a run; a file that cannot be deleted is skipped and the program starts again without a warning. The new tests fail
on 3.1.148; the test that the warning is a dialog box guards what already worked.

## 3.1.150 (2026-12-12): the About window (D-037, step 5)
Points 34 to 38 of the comparison: ui/aboutwindow.py built to section 16 and 11.6, opened with F1; the packaged licence without
the hard wraps inside its sentences, its own scroll bar beside the field; Check for Update with its answers in 320 pixels. Found
on the way: End did not reach the end of the licence, because a wrapped paragraph's lines are only counted once it is laid out;
Home and End move the cursor instead of the scroll bar.

## 3.1.151 (2026-12-12): Settings shows the theme of --dark and --light (D-037 item 14)
The owner: started with --dark, Settings shows Dark, so Cancel changes nothing. The theme of the run is kept apart in
colours.py (start_in_theme, theme_of_this_run); Settings shows it under Theme until a theme is chosen there; Cancel gives it
back; OK and Apply store the theme only when one was chosen, so the stored setting stays otherwise (9.3.8). The new tests fail
on 3.1.150.

## 3.1.152 (2026-12-12): the slider handle whole and its ticks sharp (D-036)
The owner saw the UI scaling handle without its bottom outline. Measured: the slider was 20 pixels high while Fusion put the
15-pixel handle at rows 6 to 20; the style now makes every slider as thick as its handle reaches. The ticks were drawn with
anti-aliasing on the line between two pixels, half in each; they go through the middle of their pixels now, and end on the
groove's last pixel, where the last tick was one pixel past it. The new test fails on 3.1.151.

## 3.1.153 (2026-12-12): the slider's ticks under the handle's middle (D-036)
Each tick is placed where the style puts the handle's middle at that value, as Fusion does; before, they ran over the whole groove,
2 pixels beside the handle at 100 and 7 at the ends. The new test fails on 3.1.152.

## 3.1.154 (2026-12-13): every message box a CMessageBox (D-038)
QMessageBox is forbidden by the application requirements, as it stays 500 pixels wide at every UI scaling. The Python version
of the C++ CMessageBox 1.0.3 is written in the shared code folder and copied into the program; the messages, the warnings,
the yes/no questions and the Stop question now use it, set up at the start with the program's scaling and icons. The new
scaling tests fail on 3.1.153.

## 3.1.155 (2026-12-13): the Settings gaps of the application requirements 4 (D-037)
Every gap in Settings is now as section 4 of the application requirements says, measured from what is drawn: 6 and 18 around a
heading, 12 inside a frame on all four sides, 6 between round buttons, 12 from the slider to its percentage. The least height is
worked out from the General page with these gaps, so its last frame ends on the sidebar's bottom line: 760 x 559 at 100 %. The new
tests fail on 3.1.154.

## 3.1.156 (2026-12-13): the drawing pane's strip, as Chrono IP Scanner's (D-029)
The strip right of the pages stays while the drawing pane is open, right of the pane; its triangle points right to open and left to
close, and it answers a click on its tab only, no longer a drag. The handle between page and pane keeps the window's width, and the
window's edge widens the open pane or the page, as before, now held by a test. The new strip tests fail on 3.1.155.

## 3.1.157 (2026-12-13): the drawing pane strip's tab in scrollbar_handle, 10 pixels wide (D-029)
The tab was a darkened button colour that almost vanished in Dark; it is now scrollbar_handle, and fills the margin less 1 pixel on
each side. The new test fails on 3.1.156.

## 3.1.158 (2026-12-13): keyboard shortcuts (D-039)
Settings has a section Keyboard shortcuts, last, as section 19 of the application requirements describes: every action of the main
window and of the Settings window with its keys, × and +, the question for a key of another action and the warning for a reserved
key. Ctrl+B opens and closes the drawing pane; PgUp and PgDn go to the previous and next section, except in a number box or a
dropdown; the UI scaling slider no longer moves with them. The keys are kept in the settings file and work at once after OK or
Apply. The new texts are in all 12 languages. The new tests fail on 3.1.157.

## 3.1.159 (2026-12-13): the licence field's border as a group frame (16.1)

The About box's licence field has the colour (`frame`) and the rounded corners of a group frame, as section 16.1 item 6 of the
application requirements now says; it was a square border in the colour of a field's outline. Only how it looks: no reviewers.

## 3.1.160 (2026-12-13): scroll bars as section 4 and 9.2 say

A scroll bar's handle stands 2 pixels (scaled) from the sides of its groove and touches the ends; before, it stood 2 pixels from
the ends too. The groove is `#1A1C1F` in Dark and `#FFFFFF` in Light, as table 9.2 of the application requirements. Scroll bars
draw no border. Only how it looks: no reviewers.

## 3.1.161 (2026-12-14): CAboutBox, and scroll bars without arrows

The About window is CAboutBox, copied unchanged from the shared code (1.0.1), with the program's name, version, year, link, icon
and licence; it scales, follows the theme and the language, checks for updates and keeps its size and place (D-040). The program's
own About window and its tests are gone. Every scroll bar has no arrows and no border, and its ends are rounded by 4 pixels (2.6).
New tests fail on 3.1.160. Screenshots beside the shared test program's: the licence field is the same to the pixel.

## 2026-12-24: The conversion to C++, version 4.0.162
Landed: the whole program in C++ with Qt 6 and the Chrono C++ library (D-041). The calculations are checked against the values the
Python version wrote, and sheets of the same videos by both versions were compared point by point. All 13 languages, the profiles
and the settings came along; the packages install over the Python version.

## 2026-12-25: Old file names on Linux, and the published library, version 4.0.163
A video whose name is no UTF-8 works again on Linux (D-042). Qt loses the bytes of such a name everywhere, so `src/core/disk_files`
does the work on the disk with the exact ones, and ffmpeg gets them unchanged. Builds for people take the published library 7.1.100
(`THUMBNAILS_PUBLISHED_LIBRARY`): the Windows setup of 4.0.162 had taken unfinished work from the folder beside the project. With that
library the drawing beside the profile pages has its width at once, and the windows for files keep their size and place.

## 2026-12-25: The exact name of a video in its sheet, version 4.0.164
Qt makes one plain space of every row of spaces in the text of a picture, so "Delete sheets whose video is gone" took `a  b.mp4` for gone
and deleted its sheet, as the Python version did. The sheet now holds the exact name of such a video too, and the sheets made before
are spared while the video is there (D-042 item 3).
