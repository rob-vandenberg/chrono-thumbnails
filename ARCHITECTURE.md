# Architecture of Chrono Thumbnails

C++20 and Qt 6 Widgets. Five layers in `src/`, each a library of its own that uses only the ones before it. Only `ui` and `app`
use Qt Widgets, so a window in a lower layer does not build.

## 1. `core`: the calculations
`auto_grid`, `simple_grid`, `special_grid`: the grid of a sheet (D-003, D-022, D-023). `positions`, `timeline`, `seeded_order`: the
moments the frames are taken at (D-024). `sheet_shape`: the sizes and corners. `header_text`: the header with the video's own values
(D-020). `sheet_name`: where a sheet goes and its name (D-013, D-026). `sheet_block`, `object_stream`, `object_stream_records`,
`gzip`: the hidden block behind a picture (D-028). `video_info`, `video_names`, `web_address`: what is known of a video. `texts`: the
translation of the program's texts and their {values}. `combine`, `paths`: small work for the layers above.

## 2. `config`: what is kept
`field_table` holds every field once: its key, page, group, kind, default and words (D-007). `fields`, `field_values`, `choices` and
`applies` read it. `profile` and `settings` read and write the JSON files in the settings folder (`settings_folder`); a value that
does not fit is told and left out, and an unknown one is kept. `shortcuts`: the keys and their actions.

## 3. `engine`: files and ffmpeg
`tools` runs ffmpeg and ffprobe; `run_signal` stops them. `grab` reads a video and takes its frames. `jobs` works on several videos at
the same time. `file_list` finds the videos in folders, `orphans` the sheets whose video is gone. `sheet_rules`, `sheet_files` and
`block_values` turn a profile into what `core` needs. `factory_reset` deletes the settings folder.

## 4. `drawing`: the pictures
`sheet_plan` decides everything about a video's sheets, `sheet` draws one, `effects` the borders, shadows and watermarks,
`save_picture` writes the file with its block, `combined_picture` makes the one picture of a run. `sheet_job` does the whole of one
video.

## 5. `ui`: the windows
1. `main_window` with `video_list`, `list_icons` and `sheet_run`, one press of Start from beginning to end (D-018).
2. `preferences_window`, on the library's window: `profile_page`, `profile_row`, `profile_store`, `field_page` and `field_editor`
   for a profile, built from the table of the fields; `drawing_pane` and `sheet_sketch` for the drawing; `preview_window`;
   `program_part` for what is the same for every profile; `extensions_window` (D-029).
3. `program_settings`: the settings while the program runs. `window_settings`: the places of the windows, in `windows.ini`.
4. `background_run`: work in another thread, with every answer in the window's own.
5. `application_setup`, `language_switch`, `single_copy`, `own_windows`, `small_widgets`: the start, the language, one copy at a time,
   the windows that ask for a file or a text, and small parts.

`app/main.cpp` starts the program in the order written there.

## 6. What comes from elsewhere
The Chrono C++ library (`cmake/libraries.cmake` names its version): the Preferences window with General and the shortcuts, the dialog
boxes, the About window, the update, the themes and the scaling. zlib packs the block. `cmake/translations.cmake` compiles
`translations/*.po` into the program.

## 7. The packages
`packaging/builder/` makes the program folder in an old system, `packaging/nfpm.yaml` the `.deb` and `.rpm` of it,
`packaging/chrono-thumbnails.iss` the Windows setup, which first takes away the Python version's files. `packaging/extend/` holds the
checks of an installed package.

## 8. The tests
`tests/` makes its own videos with ffmpeg and uses a settings folder of its own. `tests/data/python_values.json` holds what the Python
version 3.1.161 calculated, written by that version.
