# Architecture

## 1. Overview

Per video: read its properties (ffprobe), work out the frame positions, take the frames (ffmpeg), draw the sheet. Several videos are
worked on at the same time (D-011).

## 2. Layers

A module imports only from its own layer or a lower one; only `ui` imports PySide6. `tests/test_layers.py` enforces it.

| Layer | Holds |
|---|---|
| `ui` | The windows, the drawing of the sheet and the work per video (both draw with Qt) |
| `engine` | Everything that starts a process or touches files: ffprobe, ffmpeg, the file list, the parallel jobs |
| `config` | The fields of a profile, the profile files, the program's settings |
| `core` | Pure logic without processes or files: the properties of a video, the frame positions, the grids |

## 3. Modules

| Module | Responsibility |
|---|---|
| `core/videoinfo.py` | The properties of one video from ffprobe's JSON: length, size, pixel shape, rotation, codecs, bitrate, frame rate |
| `core/dotnetformat.py` | Writes and reads the kind of stream the block behind a sheet holds (D-028) |
| `core/sheetblock.py` | Makes and reads that block: the video, the moments and places of the thumbnails, the profile and the settings (D-028) |
| `core/headertext.py` | The header text: its variables and the details of a video that fill them (D-020) |
| `core/positions.py` | Where the frames are taken (D-003, step 6) |
| `core/timeline.py` | The Advanced Timeline Control and the Timeline Flow: the positions with the very start and end, the specific timestep, Randomize, the intro and outro, the order of the places, the tries for a frame of one colour (D-024) |
| `core/videonames.py` | The extensions the program knows and the ones that are ticked (D-017) |
| `core/sheetname.py` | Where and under which name a sheet is saved: the output folder, the folders per run and per job, the naming scheme, the numbers and the parts of Multi-Files, the names the system allows (D-026); the place of a web address, the names of the frame files and the combined picture (D-027) |
| `core/webaddress.py` | A video by web address: what counts as one, its name and folder for the sheet and the header (D-027) |
| `core/combine.py` | Combine all files into one picture: the packs, and the places of the sheets in one row or close to a square (D-027) |
| `core/programversion.py` | The program's version from `pyproject.toml`, for the main window's title |
| `engine/tools.py` | One call of ffprobe or ffmpeg with a time limit; every failure becomes a ToolError; a file as `file:` and its path, a web address as given |
| `engine/probe.py` | Reads one video's properties |
| `engine/grab.py` | Takes one frame, upright, at the asked size, as raw RGB; tells a frame of one colour (D-024) |
| `engine/sheetrules.py` | The sheet's rules from the profile: cuts, timeline, Simple and Special matrix, fitted size (D-034) |
| `engine/filelist.py` | The video files of chosen files and folders, by the extensions of the Video Extensions window |
| `engine/blockvalues.py` | Our profile and settings said in the names the block uses (D-028) |
| `engine/orphans.py` | Delete orphan Screenlists: the pictures in Your folder whose video is gone (D-026 item 10) |
| `engine/sheetfiles.py` | The naming rules from the settings, the folders made, a free name taken, Skip, the video's date and time on the sheet (D-026) |
| `engine/jobs.py` | Several videos at the same time, each failure alone, cancel |
| `engine/releases.py` | GitHub's list of releases and the download of one installer, checked and capped (D-032) |
| `engine/updates.py` | How this copy was installed, the newest version for it, the download's fingerprint, the install and the restart (D-032) |
| `engine/factoryreset.py` | Deletes the settings folder and nothing else (D-032) |
| `core/language.py` | The language in use: `_()`, `N_()`, `ngettext`, the thirteen languages; a missing file gives US English (D-033) |
| `core/autogrid.py` | The Automatic grid (D-003) and the size of the sheet (D-006) |
| `core/simplegrid.py` | The Simple matrix: X by Y tiles, the height options and the Non-16:9 Adjustments (D-022) |
| `core/specialgrid.py` | The Special matrix: the presets, the picture text of the own sets, the places of the tiles of every grid (D-023) |
| `config/fields.py` | Every field of a profile and of the program: key, page, group, kind, default, the words around it; the Settings window is built from it (D-029) |
| `config/choices.py` | The merged choices: what the engine reads from each, and how the fields of older profiles and settings become them, by the old rules (D-029) |
| `config/applies.py` | Which settings do nothing with the others as they stand, and why; the Settings window greys them (D-029) |
| `config/profile.py` | Profile files: read, write, list, rename, delete, import and export; old, new and damaged files (D-007, D-012, D-027) |
| `config/shortcuts.py` | Every action that can be given a key, its window, its keys by default, and the reserved keys (D-039) |
| `config/settings.py` | The program's own settings, the shared pages of the Settings window among them, all under "program" (D-017, D-029) |
| `ui/sheet.py` | Draws the sheet: header (D-020), thumbnails, time text (D-004), with the effects of `ui/sheeteffects.py`; one frame as a frame file (D-027); says where every thumbnail landed, for the block the sheet carries (D-028) |
| `ui/sheeteffects.py` | The tile effects, the outside border, the own background and the watermark: read and checked per video, and drawn (D-025) |
| `ui/colours.py` | Light or dark windows from the Colours setting (D-017) |
| `ui/themes.py` | The Dark and Light tables: every colour of the windows (D-036) |
| `ui/themedraw.py` | Buttons, fields, frames, scroll bars, tick boxes and the like drawn in the theme's colours (D-036) |
| `ui/themeicons.py` | The program's own icons in the theme's colours, also for the file windows (D-036) |
| `ui/sheetjob.py` | The work for one video: grid, frames, drawing, saving; the sheets of Multi-Files (D-013, D-026); the frame files (D-027) |
| `ui/combine.py` | Combine all files into one picture: the sheets of a run read back and drawn in one picture per pack (D-027) |
| `ui/runner.py` | Runs work in the background and reports to the window through Qt signals |
| `ui/mainwindow.py` | The queue with Add URL and dropped web links, the profile for the run, Start and Stop, the Settings button, the combined picture after a run (D-018, D-027, D-029) |
| `ui/settingswindow.py` | The one Settings window: the sidebar, the profile row with its actions, the pages, the bottom row, the preview (D-029, D-027) |
| `ui/shortcutpage.py` | The Settings section Keyboard shortcuts: the list, the dialog box that asks for a key, and its two questions (D-039) |
| `ui/sketchpane.py` | The drawing pane: the sheet of a profile as numbered rectangles for a sample video, its handle and its closed strip (D-029) |
| `ui/optionwindows.py` | The widget of every field kind, the groups of the pages, the greying of what does not apply, the Video Extensions window (D-015, D-029) |
| `ui/ownwindows.py` | The colour, font, file, folder and text windows of the program itself, and every message and question; `choose`, a question with buttons at the left and the right edge, and `in_system_order`, buttons in the system's order (D-017, D-034, D-037) |
| `ui/fixedplaces.py` | Sizes and places measured from the reference program, 10 / 7.5 of a size at 100 % (`placed_size`), a translation of Chrono IP Scanner's `fixed_places` (D-037) |
| `ui/windowplace.py` | Where a window opens: a window keeps its size and place under a fixed key and opens centred on the main window the first time; a dialog box has a fixed size and opens centred on the main window (D-034) |
| `ui/singlecopy.py` | One copy at a time: a second start brings the running copy to the front (D-019) |
| `ui/bundledfonts.py` | The fonts that come with the program, in `ui/fonts/`: Roboto Mono, the header's default (D-020) |
| `ui/languageswitch.py` | A change of language shows at once: every text from `_()` is set again, Qt's own words too (D-033) |
| `ui/updatewindows.py` | The automatic check, Check now, and the update's dialog box through its steps: Update available, the download, Update downloaded, Installing update, Update complete (D-032, D-037) |
| `ui/c_message_box.py` | CMessageBox, the message box in place of QMessageBox, which scales with the program; copied unchanged from the shared code of the application requirements (D-038) |
| `ui/aboutbox.py` | The About window, opened with F1: CAboutBox given the program's name, version, year, GitHub link, icon and packaged licence, tied to its scaling, colours, language, update check and kept place (D-040) |
| `ui/c_about_box.py` | CAboutBox, the About window of every Chrono program, copied unchanged from the shared code; never changed here (D-040) |
| `ui/leaving.py` | The end of the program for an update or a factory reset: nothing can keep it running; then the restart (D-032) |
| `ui/app.py` | Starts the program (`chrono-thumbnails`); a second start ends at once (D-019); registers the fonts that come with it; the computer's language as the default, `--dark` and `--light` (D-037) |

## 4. Packaging

`packaging/` builds the installers (D-021, `packaging/PACKAGING.md`): `chrono_thumbnails_main.py` is the start of the
packaged program; the Linux program folder is built in an Ubuntu 22.04 container (`build_linux.sh`, `build_in_container.sh`,
the builder image of `Containerfile.builder` and `builder_setup.sh`) and packed into a `.deb` and an `.rpm` by nFPM
(`package_linux.sh`, `nfpm.yaml`, the menu entry and the app information); the Windows setup is built by
`build_windows.ps1` with Inno Setup (`chrono-thumbnails.iss`). The icon is `art/chrono-thumbnails.svg`; the Windows `.ico` is made from it at every build (`make_windows_icon.py`).
