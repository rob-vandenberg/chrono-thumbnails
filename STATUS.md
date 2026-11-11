# Status

## Now
Version 0.0.32 is the testable version: the button bar of the profile window is never scrolled out of view (D-015). Since 0.0.31: in a wider profile window the groups take the spare width and the button bar stays at
the right edge (D-015). Since 0.0.30: the profile window holds one column of groups and opens at about 900 x 830; Layout and
Effects open by buttons, and three buttons have shorter names (D-015). Since 0.0.28: no row is selected during a run, and no row has the current-row frame (D-018). Since 0.0.26: the smallest grid comes from "Largest tile width" (510) instead of 20 frames, so it
suits every shape: 5x4 for 16:9, 8x2 for 9:16 (D-003). Since 0.0.25: during a run the list follows the work (D-018). Since 0.0.24, for the owner to test
the grid: row by row, the thumbnails fill the height and the
columns are rounded up from 25% of a tile left over (D-003, new field "Extra column from"). Open: the lower limit per shape and
the minutes in the rule. Since 0.0.23: The message under the list shows only real errors: a dropped file that is no video is
left out silently, and an add without videos says nothing (D-014). Since 0.0.22: Start makes every row of the list again, finished rows too, and can be used whenever the
list has rows; the bar's label is "Progress" (D-018). Since 0.0.21: The header is a text the person types in the section "Header text", with the variables
as links below it; a click on a variable puts it at the cursor. Font, color and position sit in a section of their own below it. The default header font is Roboto Mono, which
comes with the program (D-020). Dragging from network shares works again since chrono-share's fix. Since 0.0.19: Only one copy runs at a time: a second start brings the running copy to the front
(D-019). "Clear All"; "Clear Completed" is always shown, greyed out when unusable. "Items: N" sits inside the list's border, without an empty strip above it. Every row is as high as a row with a progress bar. Length and Size are centered. The item list has its headers again; every column can be resized, the columns
always fill the width without a horizontal scroll bar, and the widths are saved. Since 0.0.12: The item list shows per row a mark, the Length, the full path, the Size that
turns into the progress during a run, and ✕ to remove the row; "Clear Completed" removes the finished rows, and Start skips
them (D-018). The progress bar has no box of its own: it sits under the list in the Items section,
with "Progress" as plain text above it, and is exactly as wide as the list. Profiles, Environment and Settings on the left, three separate windows, each editing
only its own settings; the option windows are compact (D-017). The program is now called Chrono Thumbnails (D-016) and lives in
the folder `chrono-thumbnails`: steps 1 to 3 are done. The windows, labels and values follow the reference program (D-015).
The main window takes folders and files, also dropped on it, makes a sheet per video
with the Automatic grid, several at the same time, and saves it next to the video. The profile editor holds every field of every
planned option; the fields of steps 4 and 5 are stored but take effect later (their hover text says so). Start it with
`.venv/bin/chrono-thumbnails` or from the menu.

## Next
The owner tests 0.0.32 (the profile window) and the grid rule with portrait (9:16) videos; the grid rule was tested with 98 videos of 16:9 and 4:3, all correct. Then Chrono Thumbnails on Windows, where it has never run. Then step 4: the Simple and Special matrix.

## Open questions
1. P5: a mirrored rotation, or one that is not a quarter turn, is turned to the nearest quarter turn.
2. P8: the "Choose font" dialog counts sizes in points, the sheet draws the same number in pixels.
