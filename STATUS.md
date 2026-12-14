# Status

## Now
Version 3.1.161: the About window is CAboutBox, the one every Chrono program shares (D-040); F1 still opens it. Every scroll bar has lost its arrows and border and has rounded ends.
Version 3.1.160: scroll bars as the application requirements say: the handle 2 px from the sides and none from the ends, the groove in the new colours.
Version 3.1.157: the tab of the drawing pane's strip is clearly seen in Dark and Light, and fills the window's margin.
Version 3.1.156: the strip beside the drawing pane in Settings stays while the pane is open; its triangle points right to open the pane and left to close it, and it answers a click only, never a drag.
Version 3.1.155: every gap in Settings is as the application requirements say, and the window's least height, 559 pixels inside at 100 %, is worked out from those gaps, so the General page ends exactly level with the sidebar.
Version 3.1.154: every message box is a CMessageBox, which grows and shrinks with the UI scaling, where Qt's own message box stayed 500 pixels wide at every scale (D-038). The Python version of CMessageBox is in the shared code of the application requirements.
Version 3.1.153: each tick mark of the UI scaling slider stands under the middle of the handle at that value.
Version 3.1.152: the UI scaling slider shows its handle whole and its tick marks one sharp pixel wide.
Version 3.1.151: started with --dark or --light, the Settings window shows that theme, Cancel keeps it, and the stored theme only changes when you choose one in Settings.
Version 3.1.150 is step 5 (D-037): F1 opens the About window with the name and version, the copyright, the GitHub link, the licence beside its own scroll bar, Check for Update and Close. With it the five steps of the requirements of 2026-12-12 are done, and the release follows.
Version 3.1.149 is step 4 (D-037): Factory reset warns with the text of the requirements, Reset at the left and Cancel at the right; a file that cannot be deleted is skipped and the program still starts again.
Version 3.1.148 is step 3 (D-037): the update goes through the steps of the requirements. Update available offers Skip This Update, Update and Close; the download shows only Stop; Update downloaded offers Install and Close; on Linux Installing update shows only Cancel; Update complete offers Restart and Later. A run goes on while the update downloads and installs. The texts name no program, and a copy started from the source folder starts again through its own start file.
Version 3.1.147 is step 2 (D-037): "Check Now", "Delete All Settings" and "UI scaling"; Check for updates offers Quarterly and is 30 % wider than its longest entry; Language has no hover, lists the language in use first and then the others alphabetically, and its default is the computer's language when the program has it (on Windows found by the setup); --dark and --light choose the theme of one run; Page Up and Page Down move the UI scaling by 5 %. The tests run on a 1920 x 1080 screen.
Version 3.1.146 is step 1 of the requirements of 2026-12-12 (D-037): the Settings window is titled "Chrono Thumbnails - Settings", has minimize and maximize, shows OK, Apply and Cancel in the system's order with none of them the default (Enter never presses OK), asks "Unsaved changes" with Discard, Save and Cancel when you cancel with changes, asks "Restore defaults" with Restore Defaults and Cancel, and puts round buttons one under another 6 pixels apart. Next: steps 2 to 5 (3.1.147 to 3.1.150), then the release.
Version 3.0.145 makes Settings reopen exactly as wide as it was closed: the drawing pane keeps the 240 pixels it was first given, instead of opening at 320 and making the window 92 pixels wider. Every window test now also passes in Dutch. Next: the owner tests 3.0.145.
Version 3.0.144 puts Skip this update alone at the left of the Update available window; Update and Later stay at the right. Next: the owner tests 3.0.144.
Version 3.0.143 makes the percentage box of Move each frame by chance 40 pixels wide, made for 2 digits; with it the Moments page fits in Dutch too. Next: the owner tests 3.0.143.
Version 3.0.142 puts each label's radio buttons right behind that label, no longer lined up behind the longest label of the group; where a label with its answers does not fit the page at the Settings window's smallest width, its radio buttons stand below it, a little further in. This is judged when Settings opens and when the language or UI scaling changes, never while you resize. In Dutch, Settings > Files now fits. Next: the owner tests 3.0.142.
Version 3.0.141 follows the application requirements in four places: in Dark, lists, fields and tick boxes are #1A1C1F; on Linux an installed update offers Restart and Close instead of starting again by itself, and after Close a later check shows Restart again instead of downloading the update once more; the Update available window has 24 pixels above its buttons; the main window has 12 pixels between its edge and its content. Next: the owner tests 3.0.141.
Version 3.0.140 gives the windows the program's own Dark and Light colours, from Breeze Dark and Breeze Light, the same on Linux and Windows, with its own icons in the file windows and messages (D-036).
Version 3.0.139 makes the Videos at the same time field 50 pixels narrower, as in the owner's mock-up.
Version 3.0.138 uses Noto Sans at 10 points in every window, on Linux and Windows. In Dutch the Files and Moments pages need more room than the 720 by 550 window gives them; the owner checks it.
Version 3.0.137 lays out Settings > Files with one rule: radio buttons one under the other, the first on its label's line, and every checkbox on its own line. The other pages follow when the owner says so. Next: the owner tests 3.0.130 to 3.0.137.
Version 3.0.136 sizes the Settings window by its inside: it first opens at 720 x 550 pixels and is never smaller, whatever title bar the desktop draws, and the space above its buttons is exactly 24 pixels. Next: the owner tests 3.0.130 to 3.0.136.
Version 3.0.135 makes the Settings window follow one rule: the drawing pane on screen makes it wider by the pane's width, and the pane gone makes it narrower again, also when you go to General, Files, Extra files or Program, where the pane is not shown. The window opens at the right width on every page. Next: the owner tests 3.0.130 to 3.0.135.
Version 3.0.134 keeps every dropdown list and menu inside the window it opens from (the ⋮ menu opens to the left of its button), widens the Settings window by the drawing pane's width when the pane opens and narrows it by that width when it closes, says Never instead of Off in Check for updates, makes that list 100 pixels wide, and shows 20 rows in the language list. Next: the owner tests 3.0.130 to 3.0.134.
Version 3.0.133 finishes changelist 3.0.130: the window tests also run with the program in Dutch, and a project test refuses code that decides by a text a person sees. The Dutch run found one fault, fixed: Cancel after a smaller UI scaling kept the Settings window wider in a language with longer words. Next: the owner tests 3.0.130 to 3.0.133.
Version 3.0.132 makes the code sturdier without changing what a person sees: state is kept as data and never read back from a shown text, every stored choice is a named constant, a fault of the program raises instead of quietly taking a default, the numbers are named and the sizes follow the UI scaling, copied code is merged, and the profile's translation into the sheet's rules moved out of the windows. Two faults found on the way are fixed: the Settings window opened on a damaged profile now says so, and a new profile under a deleted one's name no longer shows its problems.
Version 3.0.131 fixes what the audit found that a person sees: every message in the chosen language as a whole sentence naming the field as the Settings window does, plain reasons instead of error names, profile names by the Windows rules on Windows, no setting silently shown or used as another, unreadable folders and unwritable settings said, a typographic quote in a Windows path no longer stops the restart, and lists, the Color button and the sidebar as wide as their words in the language in use. No limit of 1024 videos at the same time; "Alle" counts as All in Dutch; a video that cannot be read shows ffprobe's reason on hover.
Version 3.0.130 makes every window where you work (the file windows, Choose font, Add URL and the Preview) open where you left it, at the size you left it; the first time it opens centred on the main window. Every dialog box (Video Extensions, Colour, New and Rename profile, Update available, every message and question) has a fixed size, no maximize button, and opens centred on the main window.
Version 2.0.125 shows only the name of a file type after "Files of type" (for example "Videos"), lets the file window be made narrow on Windows too, and opens every page of the Settings window from its sidebar row in every language, not only in English.
Version 2.0.124 shows the file window's "Look in" and "Files of type" in the chosen language too.
Version 2.0.123 gives Qt -nograb, so an open dropdown never takes the keyboard of the desktop, and its messages name today's labels.
Version 2.0.122 makes Chrono Thumbnails start again on Windows after Factory reset; before, it closed and did not come back.
Version 2.0.121 is step 4 of Settings > General: Language, first on General, in thirteen languages (US and UK English, Danish,
German, Spanish, French, Italian, Dutch, Norwegian Bokmål, Portuguese of Portugal, Finnish, Swedish and Japanese). A language picked
shows at once in every window, Cancel puts the one before back, and Qt's own words follow; the translations are PoEdit files, made
from a US English template, and Japanese has a font on every computer. Version 2.0.120 is step 3 of Settings > General: Check for updates (Daily, Weekly, Monthly or Off, and Check now) with an update
that downloads, installs and starts the new version by itself, and Factory reset, which deletes every setting and starts the program
again. Version 2.0.119 fixes what the owner found in 2.0.118: at scales like 135 and 170 % every line falls on a whole pixel again, and the
Settings window never grows taller than its screen, so its buttons stay on it. Version 2.0.118 is step 2 of Settings > General: UI Scaling, a slider from 50 to 200 % under Theme. The whole program scales,
not only its text, the moment the slider is let go; the main window keeps its size, every other window scales with it, and
Cancel puts the scale back. Version 2.0.117 lets the Up arrow go from Layout to General in the Settings sidebar, and greys Apply while nothing is pending. Version 2.0.116 is step 1 of Settings > General: General stands first in the Settings window and holds Theme (Light, Dark,
Follow the system), which was Colours on the Program page. Linux draws with Fusion and the program's own colours too, and its
buttons carry the program's own OK, Cancel and Close icons; the Settings button opens General, the cogwheel Layout. Version 2.0.115 puts a cogwheel just right of the Profile list of the main window; a click opens the Settings window,
as the Settings button does. Version 2.0.114 checks in every test of the packages that Noto Sans Mono and its licence are installed, and shows the
Settings window as it is now in the pictures of README.md. Version 2.0.113 makes the page place at least 515 pixels wide, so Mosaic fits without a scroll bar. Version 2.0.112 shortens "When they do not fit the grid:" on the Moments page to "When they do not fit:", so the page fits
in 500 pixels with its longest choice. Version 2.0.111 makes every dropdown list of the Settings window as wide as the choice it shows, not its longest entry;
opened, it still shows every entry in full, so the Moments page no longer scrolls sideways. Version 2.0.110 puts the header's variables at the top, only as high as their lines, so the Header text block is about
half as high as in 2.0.108 and 2.0.109. Version 2.0.109 lets a drawing pane dragged shut open again while the mouse is held, puts the Mosaic's names above their
boxes, makes every [Color] button 60 pixels wide and the page place at least 500 wide. Version 2.0.108 lets the page place of the Settings window be dragged down to 520 pixels, and every page fits in it: the
header's variables wrap with the width. Version 2.0.107 lets it go down to 560 pixels instead of 700. Version 2.0.106 makes Noto Sans Mono, which comes with the program, the default font of the header. Version 2.0.105 keeps the place of a page at least 700 pixels wide: opening the drawing pane widens the window by what is
missing, extra width goes to the open pane (else to the page), and the window first opens at that least width, 580 high.
Version 2.0.104 lets every file window be made narrower than its "Files of type" text, which listed all 32 video
extensions and made the window as wide as that text. Version 2.0.103 shows the preview's progress, or why it failed, beside [Preview] in the drawing pane, makes OK the only
default button so Enter always means OK, and lets the Layout page scroll sideways only when the chosen type does not fit.
Version 2.0.102 shows a scroll bar only where the content does not fit: the place of the layout type's group is as high as
the chosen type, Tiles stands in one column, and the header text box gives way when the page has too little room, scrolling
itself while the groups below it keep their size; the Mosaic's layout boxes are 16:9 (D-029). Version 2.0.101 sizes the Settings window as the owner drew it: it opens at 1080 x 580 and goes down to 780 x 580 pixels,
frame included, its pages scroll when they do not fit, the sidebar is 160 pixels wide and ends level with the pages above the
buttons, and the header text box is 120 pixels high and grows with its lines (D-029). Version 2.0.100 replaces the setup windows with one Settings window (D-029). Its sidebar holds Profiles, with Layout, Moments,
Tiles, Header and Background under it, then Files, Extra files and Program; a click shows the page. The profile pages share a
profile row with the dropdown, new, rename and delete, an (i) for the drawing pane and a ⋮ with Save as, Import and Export.
The drawing pane shows the sheet of the profile as numbered rectangles for a sample video, at once with every change, and
its Preview button makes the real sheet of a video. OK, Apply, Cancel and Restore Defaults sit at the bottom. The tile height,
the frames that do not fit and the sheets that exist are one choice each, Multi-Files belongs to the profile, and whatever
does not apply is greyed with the reason on hover. The main window has one Settings button under Clear All (Ctrl+S) instead
of its left column. Older profiles and settings are converted by the old rules, so every sheet stays as it was.

What came before stays: every planned option (steps 1 to 6) follows the reference program, from its own help texts and code
(D-022 to D-027); every sheet carries the video and the moments and places of its thumbnails behind its picture (D-028); the
main window has Top, Up, Down and Bottom above the list, Start and Stop beside it, a Stop that holds the run while it asks,
and a window cross that asks the same question (D-018). Every window is the program's own, follows Light or Dark, and opens
where it was left (D-017). Every frame stands upright (D-005). On Windows the settings live in `%APPDATA%\chrono-thumbnails`,
the program uses the Fusion style, and ffmpeg opens no console windows. Installers: `.deb` and `.rpm` for Linux and a setup
`.exe` for Windows (D-021). The delivery uses the owner's scripts `commit.sh`, `push.sh`, `build.sh` and `release.sh`.

## Next
The owner tests Language, step 4 of Settings > General, in 2.0.121, and the restart on Windows in 2.0.122; then the four steps are released together. Still to be tested by the owner: 0.0.65 to 1.2.87,
drag and drop from Explorer and the single-copy check on Windows, and whether a viewer of the reference program plays from our
sheets (D-028). Left out by the owner himself: animation, separate VTX files, Choose shots manually, Hardcode Times, Set1 to
Set5, the engines, XML, TXT, CSV and WebVTT output, MD5 in the header, and One Level Up and Down.

## Open questions
1. On Wayland the frame around a window may not be known when the Settings window first sizes itself; it then takes the
   style's title bar height instead, so the window may come out a few pixels off 1080 x 580 (unchecked).
2. A profile with both Incremental filenames and Prevent collisions on now says 0 for preventCollisions in the block behind its
   sheets (D-028); the names of the sheets are the same.
3. At the least size, an inside of 720 x 550 (3.0.136), the Layout page of Fixed and of Mosaic is taller than the room and scrolls; Automatic fits.
4. P8: the "Choose font" dialog counts sizes in points, the sheet draws the same number in pixels (a quarter smaller).
