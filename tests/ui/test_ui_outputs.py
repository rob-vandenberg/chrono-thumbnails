import json
import socket
import subprocess
import threading
import time
import zlib
from datetime import datetime
from pathlib import Path

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.config.profile import Profile, list_profiles, load_profile, save_profile
from chrono_thumbnails.config.settings import ProgramSettings, Settings
from chrono_thumbnails.core.dotnetformat import read_stream
from chrono_thumbnails.core.sheetblock import read_block
from chrono_thumbnails.core.webaddress import WebAddress
from chrono_thumbnails.engine.jobs import Cancelled, RunSignal
from chrono_thumbnails.ui import mainwindow, profileeditor, sheetjob
from chrono_thumbnails.ui.combine import combine_sheets
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.profileeditor import ProfileEditor
from chrono_thumbnails.ui.sheetjob import internet_folder_path, make_sheet, make_sheet_image
from tests.conftest import VideoSamples
from tests.ui.test_ui_sheetfiles import fast_profile, program, stepped_profile, video_in
from tests.ui.test_ui_windows import Answers, press_stop

# --- Version ------------------------------------------------------------
__version__ = "test_ui_outputs.py 1.1.78"

# --- Version history ----------------------------------------------------
# v1.1.78: The sheet carries the video, the moments and the places of its frames behind its picture (D-028)
# v0.0.69: The orphan clean-up runs in the background (D-026 item 10)
# v0.0.67: A frame file with effects is the whole tile (D-027)
# v0.0.65: The names of the frame files and of the combined picture, the "Internet" folder (D-026, D-027)
# v0.0.63: Frame files are named by the planned time, so Skip finds them; Combine takes every part of a skipped video; Cancel stops
#          the reading of a stalled web address; Export asks before it replaces the file really written (D-027)
# v0.0.61: Initial: the frame files, the combined picture, videos by web address, Import and Export of profiles (D-027)

FRAME_OPTIONS = ("frame_files_on", "frame_files_effects", "frame_files_watermark", "frame_files_original_size", "frame_files_time_in_name",
                 "combine_on", "combine_horizontally", "combine_pack")


def test_the_frame_files_and_the_combined_picture_take_effect_now() -> None:
    # D-010 changed by the owner (D-027): these options are no longer left out, so none is greyed out as a later option
    for key in FRAME_OPTIONS:
        assert BY_KEY[key].takes_effect, key


# --- Save each frame capture as a separate output file -------------------------------------------------------------------------


def test_each_frame_is_saved_next_to_the_sheet_named_with_its_number(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-027: one picture per frame of the sheet, at its tile's size, named after the sheet with the frame's number in time order
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=4, simple_rows=3, simple_tile_width=16)
    grid = make_sheet_image(video, profile, threading.Event()).layout.grid
    result = make_sheet(video, profile, program(frame_files_on=True), threading.Event())
    assert [path.name for path in result.frame_files] == [f"clip.mp4.{number:04d}.jpg" for number in range(12)]
    assert all(path.parent == video.parent for path in result.frame_files)
    shot = QImage(str(result.frame_files[0]))
    assert (shot.width(), shot.height()) == (grid.thumbnail_width, grid.thumbnail_height)
    assert result.frame_files[0].stat().st_mtime_ns == video.stat().st_mtime_ns  # an output file gets the video's date too (D-026)
    assert make_sheet(video, fast_profile(), ProgramSettings(), threading.Event()).frame_files == ()  # off: no frame files


def test_the_frame_files_are_named_after_the_sheet_that_was_saved(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-027: with Prevent collisions the sheet of another video of the same name gets "_(COPY_0001)"; its frames follow that name
    video = video_in(tmp_path, test_videos)
    other = tmp_path / "videos" / "Other" / "clip.mp4"
    other.parent.mkdir(parents=True)
    other.write_bytes(video.read_bytes())
    settings = program(own_folder_on=True, own_folder=str(tmp_path / "out"), prevent_collisions=True, frame_files_on=True)
    first = make_sheet(video, fast_profile(), settings, threading.Event())
    second = make_sheet(other, fast_profile(), settings, threading.Event())
    assert (first.output.name, second.output.name) == ("clip.mp4.jpg", "clip.mp4_(COPY_0001).jpg")
    assert [path.name for path in second.frame_files] == [f"clip.mp4_(COPY_0001).{number:04d}.jpg" for number in range(len(second.frame_files))]
    assert second.frame_files and second.frame_files[0].name == "clip.mp4_(COPY_0001).0000.jpg"
    assert all(path.parent == second.output.parent for path in second.frame_files)


def test_keep_original_frame_size_and_add_time_to_filename(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    video = video_in(tmp_path, test_videos)
    result = make_sheet(video, fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1, simple_tile_width=32),
                        program(frame_files_on=True, frame_files_original_size=True, frame_files_time_in_name=True), threading.Event())
    assert [path.name for path in result.frame_files] == ["clip.mp4.0000 - 00-00-00.jpg", "clip.mp4.0001 - 00-00-02.jpg"]
    shot = QImage(str(result.frame_files[0]))
    assert (shot.width(), shot.height()) == (64, 36)  # the video's own size, not the tile's 32 x 18


def test_apply_effects_and_watermark_on_shot(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-027: with effects the frame file is its tile: grey frames and the outline here; the watermark lies over it in its corner
    video = video_in(tmp_path, test_videos)
    mark = tmp_path / "mark.png"
    red = QImage(4, 4, QImage.Format.Format_RGB32)
    red.fill(QColor("#ff0000"))
    assert red.save(str(mark))
    profile = fast_profile(grid_mode="simple", simple_columns=1, simple_rows=1, simple_tile_width=64, greyscale=True, outline_on=True,
                           outline_colour="#00ff00", outline_px=1, time_on=False, watermark_on=True, watermark_image=str(mark),
                           watermark_opacity=100)
    lossless = {"frame_files_on": True, "output_format": "png"}
    plain = QImage(str(make_sheet(video, profile, program(**lossless), threading.Event()).frame_files[0]))
    assert plain.pixelColor(0, 0) != QColor("#00ff00") and plain.pixelColor(63, 35) != QColor("#ff0000")
    effects = QImage(str(make_sheet(video, profile, program(**lossless, frame_files_effects=True), threading.Event()).frame_files[0]))
    assert effects.pixelColor(0, 0) == QColor("#00ff00")
    inside = effects.pixelColor(20, 10)
    assert inside.red() == inside.green() == inside.blue()
    marked = QImage(str(make_sheet(video, profile, program(**lossless, frame_files_watermark=True), threading.Event()).frame_files[0]))
    assert marked.pixelColor(63, 35) == QColor("#ff0000") and marked.pixelColor(0, 0) == plain.pixelColor(0, 0)


def test_a_frame_file_with_effects_is_the_whole_tile(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-027 (0.0.67): the white border lies around the frame on the sheet, so the frame file is the tile, not the frame alone
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=1, simple_rows=1, simple_tile_width=64, time_on=False,
                           outline_on=False, white_border_on=True, white_border_px=4)
    lossless = {"frame_files_on": True, "output_format": "png", "frame_files_effects": True}
    result = make_sheet(video, profile, program(**lossless), threading.Event())
    shot = QImage(str(result.frame_files[0]))
    assert (shot.width(), shot.height()) == (64, 36)  # the whole tile of this 16:9 video, not the smaller frame
    assert shot.pixelColor(1, 18) == QColor("#ffffff") and shot.pixelColor(62, 18) == QColor("#ffffff")  # the band around it
    assert shot.pixelColor(32, 18) != QColor("#ffffff")  # the frame itself


def test_the_frame_files_of_multi_files_are_named_after_each_sheet(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    video = video_in(tmp_path, test_videos)
    result = make_sheet(video, stepped_profile(), program(multi_files_on=True, frame_files_on=True), threading.Event())
    names = [path.name for path in result.frame_files]
    assert names[:3] == ["clip.mp4_multi.0001.0000.jpg", "clip.mp4_multi.0001.0001.jpg", "clip.mp4_multi.0002.0000.jpg"]


def test_skip_needs_the_frame_files_too(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 8 with D-027: the frame files are output files: a missing one makes the video again
    video = video_in(tmp_path, test_videos)
    make_sheet(video, fast_profile(), ProgramSettings(), threading.Event())
    settings = program(frame_files_on=True, skip_existing=True)
    first = make_sheet(video, fast_profile(), settings, threading.Event())
    assert not first.skipped and first.frame_files
    assert make_sheet(video, fast_profile(), settings, threading.Event()).skipped
    first.frame_files[-1].unlink()
    assert not make_sheet(video, fast_profile(), settings, threading.Event()).skipped


def test_a_replaced_frame_keeps_the_name_of_its_planned_time(qtbot: QtBot, tmp_path: Path) -> None:
    # D-027 (0.0.63): with Add time to filename a frame of one colour replaced by a later one was named by the later time, so Skip
    # looked for another name and made the video again in every run
    video = tmp_path / "videos" / "dark start.mp4"
    video.parent.mkdir()
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "lavfi", "-i", "color=black:size=64x36:rate=10:duration=1.2", "-f",
                    "lavfi", "-i", "testsrc=size=64x36:rate=10:duration=2.8", "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt",
                    "yuv420p", str(video)], check=True, capture_output=True)
    profile = fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1, simple_tile_width=32, replace_single_colour_frames=True)
    settings = program(frame_files_on=True, frame_files_time_in_name=True, skip_existing=True)
    first = make_sheet(video, profile, settings, threading.Event())
    assert [path.name for path in first.frame_files] == ["dark start.mp4.0000 - 00-00-00.jpg", "dark start.mp4.0001 - 00-00-03.jpg"]
    assert QImage(str(first.frame_files[0])).pixelColor(16, 9).lightness() > 20  # the black frame was replaced by a later one
    again = make_sheet(video, profile, settings, threading.Event())
    assert again.skipped and again.frame_files == first.frame_files


# --- Combine all files into one picture --------------------------------------------------------------------------------------


def picture(path: Path, width: int, height: int, colour: str) -> Path:
    image = QImage(width, height, QImage.Format.Format_RGB32)
    image.fill(QColor(colour))
    assert image.save(str(path))
    return path


def test_the_sheets_are_combined_in_one_column_or_in_one_row(qtbot: QtBot, tmp_path: Path) -> None:
    # D-027: in their order, each at its own size, the room around them in the background colour, named after the folder
    sheets = [picture(tmp_path / "a.png", 30, 20, "#ff0000"), picture(tmp_path / "b.png", 10, 40, "#00ff00"),
              picture(tmp_path / "c.png", 30, 20, "#0000ff")]
    settings = program(output_format="png", combine_horizontally=True)
    [row] = combine_sheets(sheets, settings, "#ffffff", "Holiday", threading.Event())
    image = QImage(str(row))
    assert row == tmp_path / "_Holiday.all.png" and (image.width(), image.height()) == (70, 40)
    assert image.pixelColor(0, 0) == QColor("#ff0000") and image.pixelColor(35, 39) == QColor("#00ff00")
    assert image.pixelColor(0, 30) == QColor("#ffffff") and image.pixelColor(69, 0) == QColor("#0000ff")
    [column] = combine_sheets(sheets, program(output_format="png"), "#000000", "Holiday", threading.Event())
    image = QImage(str(column))
    assert column.name == "_Holiday.all.png" and (image.width(), image.height()) == (30, 80)  # one under the other, overwritten


def test_combining_waits_while_the_run_is_held(qtbot: QtBot, tmp_path: Path) -> None:
    # D-018 item 15: Stop holds Combine too, between the sheets it reads
    sheets = [picture(tmp_path / f"{number}.png", 10, 10, "#ff0000") for number in range(6)]
    signal = RunSignal()
    signal.hold()
    made: list[list[Path]] = []
    work = threading.Thread(target=lambda: made.append(combine_sheets(sheets, program(output_format="png"), "#000000", "Holiday", signal)))
    work.start()
    try:
        threading.Event().wait(0.5)
        assert not made and not (tmp_path / "_Holiday.all.png").exists()  # nothing is combined while the run is held
    finally:
        signal.go()
        work.join(20)
    assert not work.is_alive() and made and made[0] == [tmp_path / "_Holiday.all.png"]  # it goes on and writes the picture


def test_in_pack_makes_a_picture_per_so_many_sheets(qtbot: QtBot, tmp_path: Path) -> None:
    sheets = [picture(tmp_path / f"{number}.png", 10, 10, "#ff0000") for number in range(3)]
    made = combine_sheets(sheets, program(output_format="png", combine_pack="2"), "#000000", "Holiday", threading.Event())
    assert [path.name for path in made] == ["_Holiday.all_pack.0001.png", "_Holiday.all_pack.0002.png"]
    assert [QImage(str(path)).width() * QImage(str(path)).height() for path in made] == [200, 100]


def test_a_bad_pack_a_huge_picture_or_a_lost_sheet_fails_with_a_message(qtbot: QtBot, tmp_path: Path) -> None:
    # OR-4: each fails the combined picture only, with a message for the person
    sheets = [picture(tmp_path / "wide1.png", 40000, 1, "#ff0000"), picture(tmp_path / "wide2.png", 40000, 1, "#ff0000")]
    with pytest.raises(ValueError, match="Combine in pack must be All"):
        combine_sheets(sheets, program(combine_pack="none"), "#000000", "Holiday", threading.Event())
    with pytest.raises(ValueError, match="80000 x 1 pixels is too large for a JPEG file"):
        combine_sheets(sheets, program(combine_horizontally=True), "#000000", "Holiday", threading.Event())
    with pytest.raises(OSError, match="could not be read"):
        combine_sheets([tmp_path / "gone.jpg"], ProgramSettings(), "#000000", "Holiday", threading.Event())
    cancelled = threading.Event()
    cancelled.set()
    with pytest.raises(Cancelled):
        combine_sheets(sheets, ProgramSettings(), "#000000", "Holiday", cancelled)
    assert not list(tmp_path.glob("_Holiday*"))  # nothing half made is left


def test_a_run_deletes_the_orphan_sheets_first_without_freezing(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-026 item 10 (0.0.68): the output folder is gone through in the background; the videos start as soon as it is done
    video = video_in(tmp_path, test_videos)
    out = tmp_path / "out"
    out.mkdir()
    gone = out / "gone.mp4.jpg"
    sheetjob.save_image(QImage(8, 8, QImage.Format.Format_RGB32), gone, ProgramSettings(), str(tmp_path / "videos" / "gone.mp4"))
    save_profile(fast_profile())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    for key, value in (("own_folder_on", True), ("own_folder", str(out)), ("delete_orphans", True)):
        window.settings.program.set(key, value)
    window.add_videos([video], [])
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    assert not gone.exists()  # the sheet of a video that is gone went
    assert (out / "clip.mp4.jpg").is_file()  # and the run itself made its own sheet
    assert "Deleted 1 sheet" in window.message.text()
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_cancel_while_the_output_folder_is_gone_through_keeps_the_marks(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path,
                                                                          monkeypatch: pytest.MonkeyPatch) -> None:
    # D-018 with D-026 item 10 (0.0.69): the rows are made ready only when the videos start, so a cancel during the clean-up
    # leaves the ticks of an earlier run where they were
    video = video_in(tmp_path, test_videos)
    out = tmp_path / "out"
    out.mkdir()
    save_profile(fast_profile())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    for key, value in (("own_folder_on", True), ("own_folder", str(out)), ("delete_orphans", True)):
        window.settings.program.set(key, value)
    window.add_videos([video], [])
    window.start_button.click()  # the first run makes the sheet, so the row gets its tick
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    [row] = window.queue_items()
    assert row.text(0) == "✔"
    size = row.text(2)
    reached = threading.Event()
    release = threading.Event()

    def slow_clean(folder: Path, read_source: object, cancelled: threading.Event | None = None) -> tuple[list[Path], list[str]]:
        reached.set()  # the clean-up is going: the videos have not started, whatever the machine's speed
        release.wait(10)
        return [], []

    monkeypatch.setattr(mainwindow, "delete_orphans", slow_clean)
    window.start_button.click()
    assert reached.wait(15)
    press_stop(window, abort=True)  # Stop while the output folder is being gone through, answered with Yes, abort
    release.set()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    assert (row.text(0), row.text(2)) == ("✔", size)  # the tick and the size are still there
    assert window.done_label.text() == "Progress"
    assert window.start_button.isEnabled() and not window.stop_button.isEnabled()
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_a_run_combines_its_sheets_in_the_folder_of_the_first(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-027: after the run, in the list's order; where it went is said under the list
    first, second = video_in(tmp_path, test_videos, "one"), video_in(tmp_path, test_videos, "two")
    save_profile(fast_profile())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    window.settings.program.set("combine_on", True)
    window.add_videos([second, first], [])
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    [combined] = list((tmp_path / "one").glob("_*.all.jpg"))
    sheet, image = QImage(str(tmp_path / "one" / "clip.mp4.jpg")), QImage(str(combined))
    assert (image.width(), image.height()) in ((2 * sheet.width(), sheet.height()), (sheet.width(), 2 * sheet.height()))
    assert window.message.text() == f"Combined picture: {combined}" and window.done_label.text() == "Progress"
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_combine_takes_every_part_of_a_video_skipped_as_existing(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-027 (0.0.63): of a Multi-Files video skipped as existing only the first sheet was combined
    video = video_in(tmp_path, test_videos)
    made = make_sheet(video, stepped_profile(), program(multi_files_on=True), threading.Event())
    assert len(made.outputs) >= 3
    skipped = make_sheet(video, stepped_profile(), program(multi_files_on=True, skip_existing=True), threading.Event())
    assert skipped.skipped and skipped.outputs == made.outputs
    save_profile(stepped_profile())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    for key in ("multi_files_on", "skip_existing", "combine_on", "combine_horizontally"):
        window.settings.program.set(key, True)
    window.add_videos([video], [])
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    [combined] = list(video.parent.glob("_*.all.jpg"))
    widths = sum(QImage(str(path)).width() for path in made.outputs)
    assert QImage(str(combined)).width() == widths
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


# --- videos by web address -----------------------------------------------------------------------------------------------------


def test_the_sheet_of_a_web_address_is_saved_in_the_internet_folder(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, web_videos: str) -> None:
    # D-027: ffprobe and ffmpeg read the address itself; the sheet is named from its last part and goes to the "Internet" folder
    address = WebAddress(web_videos + "plain.mp4")
    result = make_sheet(address, fast_profile(), program(frame_files_on=True), threading.Event(), internet_folder=str(tmp_path))
    assert result.output == tmp_path / "plain.mp4.jpg" and not QImage(str(result.output)).isNull()
    assert [path.name for path in result.frame_files] == ["plain.mp4.0000.jpg"]  # the 3-second video's grid has one tile here
    own = tmp_path / "own"
    assert make_sheet(address, fast_profile(), program(own_folder_on=True, own_folder=str(own)), threading.Event()).output == own / "plain.mp4.jpg"
    # without Output folder and without a folder given, the "Internet" folder of the settings folder, as in the reference program
    assert make_sheet(address, fast_profile(), ProgramSettings(), threading.Event()).output == internet_folder_path() / "plain.mp4.jpg"


def test_a_run_makes_the_sheet_of_a_web_address(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path, web_videos: str) -> None:
    save_profile(fast_profile())
    window = MainWindow()
    qtbot.addWidget(window)
    window.profile_box.setCurrentText("fast")
    window.settings.last_folder = str(tmp_path)
    window.add_videos([], [], None, [WebAddress(web_videos + "plain.mp4"), WebAddress(web_videos + "missing.mp4")])
    window.start_button.click()
    qtbot.waitUntil(lambda: not window.running(), timeout=15000)
    rows = window.queue_items()
    assert [row.text(0) for row in rows] == ["✔", "✘"]  # an address that cannot be read fails alone
    assert (internet_folder_path() / "plain.mp4.jpg").is_file()  # the "Internet" folder of the settings folder (D-027)
    qtbot.waitUntil(lambda: not window._length_runs, timeout=15000)


def test_cancel_stops_the_reading_of_a_stalled_web_address(qtbot: QtBot, tmp_path: Path) -> None:
    # D-027 (0.0.63): Cancel waited until the time limit of a web address that sent nothing
    cancelled = threading.Event()
    timer = threading.Timer(0.5, cancelled.set)
    with socket.create_server(("127.0.0.1", 0)) as server:  # accepts, never answers
        address = WebAddress(f"http://127.0.0.1:{server.getsockname()[1]}/clip.mp4")
        started = time.monotonic()
        timer.start()
        try:
            with pytest.raises(Cancelled):
                make_sheet(address, fast_profile(), ProgramSettings(), cancelled, internet_folder=str(tmp_path))
        finally:
            timer.cancel()
        assert time.monotonic() - started < 5


# --- Import and Export of profiles ---------------------------------------------------------------------------------------------


def test_export_writes_the_profile_as_shown_and_import_adds_it(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-027: Export takes the values on screen; Import of a name that exists asks for another name
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Discard)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    editor.field_changed("margin", 17)
    assert export_as(editor, str(tmp_path / "exported"), replace=False) == []
    written = json.loads((tmp_path / "exported.json").read_text(encoding="utf-8"))
    assert written["name"] == "A" and written["values"]["margin"] == 17

    def open_file(*arguments: object) -> str:
        return str(tmp_path / "exported.json")

    asked: list[str] = []

    def typed_name(parent: QWidget, title: str, label: str, text: str = "") -> tuple[str, bool]:
        asked.append(label)
        return "B", True

    monkeypatch.setattr(profileeditor, "ask_open_file", open_file)
    monkeypatch.setattr(profileeditor, "ask_text", typed_name)
    editor.import_button.click()
    assert answers.shown == ["Save the changes to the profile A?"]  # the edits of A are settled first; discarded here
    assert asked == ["A profile named A already exists. Name of the imported profile:"]
    assert list_profiles() == ["A", "B"] and editor.current_name() == "B"
    assert load_profile("B").profile.whole("margin") == 17 and load_profile("A").profile.whole("margin") == Profile("x").whole("margin")


def test_a_file_that_is_no_profile_is_not_imported(qtbot: QtBot, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: it fails alone with a clear message
    answers = Answers(monkeypatch, QMessageBox.StandardButton.Yes)
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    bad = tmp_path / "notes.json"
    bad.write_text("[1, 2, 3]", encoding="utf-8")

    def open_file(*arguments: object) -> str:
        return str(bad)

    monkeypatch.setattr(profileeditor, "ask_open_file", open_file)
    editor.import_button.click()
    assert answers.shown == [f"{bad} could not be imported: the file is no profile: it holds no profile values."]
    assert list_profiles() == ["A"]


def export_as(editor: ProfileEditor, name: str, replace: bool) -> list[str]:
    """Clicks Export and answers its dialog: types the name and saves; a question to replace a file is answered with `replace`, and
    a dialog that stays open after No is closed. The questions asked, in order."""
    asked: list[str] = []
    typed: list[bool] = []
    finished: list[bool] = []

    def answer() -> None:
        if finished:
            return  # Export is over: no answer reaches a dialog of a later test
        shown = [widget for widget in QApplication.topLevelWidgets() if widget.isVisible() and isinstance(widget, (QMessageBox, QFileDialog))]
        widget = next((box for box in shown if isinstance(box, QMessageBox)), shown[0] if shown else None)
        if isinstance(widget, QMessageBox):
            asked.append(widget.text())
            QTimer.singleShot(50, answer)  # the file dialog stays open after No
            button = widget.button(QMessageBox.StandardButton.Yes if replace else QMessageBox.StandardButton.No)
            assert button is not None
            button.click()
        elif isinstance(widget, QFileDialog):
            if typed:
                widget.reject()
                return
            typed.append(True)
            QTimer.singleShot(50, answer)  # a question to replace a file opens inside accept()
            widget.setDirectory(str(Path(name).parent))
            field = widget.findChild(QLineEdit, "fileNameEdit")  # where the person types the name; selectFile skips it while it has focus
            assert field is not None
            field.setText(Path(name).name)
            widget.accept()
        elif not typed:
            QTimer.singleShot(50, answer)  # the dialog is not open yet

    QTimer.singleShot(50, answer)
    editor.export_button.click()
    finished.append(True)
    return asked


def test_export_asks_before_it_replaces_the_file_really_written(qtbot: QtBot, tmp_path: Path) -> None:
    # D-027 (0.0.63): "backup" was saved as backup.json without asking when backup.json existed
    save_profile(Profile("A"))
    editor = ProfileEditor("A", Settings())
    qtbot.addWidget(editor)
    backup = tmp_path / "backup.json"
    backup.write_text("kept\n", encoding="utf-8")
    assert export_as(editor, str(tmp_path / "backup"), replace=False) == ["backup.json already exists.\nDo you want to replace it?"]
    assert backup.read_text(encoding="utf-8") == "kept\n" and not (tmp_path / "backup").exists()
    assert export_as(editor, str(tmp_path / "backup"), replace=True) == ["backup.json already exists.\nDo you want to replace it?"]
    assert json.loads(backup.read_text(encoding="utf-8"))["name"] == "A"


# --- The block behind the picture (D-028) ---------------------------------------------------------------------------------------


def test_a_saved_sheet_carries_the_video_and_its_frames_behind_the_picture(qtbot: QtBot, test_videos: VideoSamples,
                                                                           tmp_path: Path) -> None:
    # D-028: the sheet keeps the video and the moment and place of every thumbnail, so a viewer can start the video there
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=3, simple_rows=2, simple_tile_width=16)
    result = make_sheet(video, profile, program(), threading.Event())
    sheet = result.output
    picture = QImage(str(sheet))
    assert not picture.isNull()  # the picture still opens as a picture
    block = read_block(sheet.read_bytes())
    assert block is not None
    assert block.video == str(video)
    assert len(block.frames) == 6
    assert all(0 <= mark.left < picture.width() and 0 <= mark.top < picture.height() for mark in block.frames)
    assert all(mark.left + mark.width <= picture.width() and mark.top + mark.height <= picture.height() for mark in block.frames)
    assert [mark.seconds for mark in block.frames] == sorted(mark.seconds for mark in block.frames)  # in time order
    grid = make_sheet_image(video, profile, threading.Event()).layout.grid
    read = read_block(sheet.read_bytes())
    assert read is not None and len(read.frames) == grid.columns * grid.rows
    # every field the reference program's sheets carry stands in ours too, filled or at the value it always has (D-028)
    whole = sheet.read_bytes()
    stream = zlib.decompressobj(16 + 15).decompress(whole[whole.index(b"-VTXBGN-") + 12:])
    assert b"presenceArray" in stream and b"Int32[][]" in stream and b"EnvironmentBean" in stream


@pytest.mark.parametrize("picture_format", ["jpg", "png", "bmp", "tiff"])
def test_a_sheet_of_every_picture_format_still_opens_and_carries_the_block(qtbot: QtBot, test_videos: VideoSamples,
                                                                          tmp_path: Path, picture_format: str) -> None:
    # D-028: the block stands behind the whole picture, whatever picture format the Environment asks for; a TIFF leaves the
    # place for the next write in the middle of the file, so the block must be put at the end of the file itself
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1, simple_tile_width=16)
    result = make_sheet(video, profile, program(output_format=picture_format), threading.Event())
    sheet = result.output
    assert sheet.suffix == f".{picture_format}"
    assert not QImage(str(sheet)).isNull()  # it is still a picture every viewer opens
    block = read_block(sheet.read_bytes())
    assert block is not None and len(block.frames) == 2


def test_the_combined_picture_of_several_videos_carries_no_block(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-028: a picture that belongs to no single video says nothing about a video
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1, simple_tile_width=16)
    first = make_sheet(video, profile, program(), threading.Event()).output
    assert read_block(first.read_bytes()) is not None  # the sheet itself does carry one
    [combined] = combine_sheets([first, first], program(), "#000000", "Holiday", threading.Event())
    assert combined.exists() and read_block(combined.read_bytes()) is None


def test_the_block_holds_the_real_grid_the_real_settings_and_the_planned_moments(qtbot: QtBot, test_videos: VideoSamples,
                                                                                 tmp_path: Path) -> None:
    # D-028: what the block says must be what this sheet and this run really are, not what a default profile holds
    video = video_in(tmp_path, test_videos)
    # the Automatic matrix: the profile holds no grid of its own, so the block can only be right from the sheet's own grid
    profile = fast_profile(timeline_flow="row_by_row", time_corner="top_left")
    settings = program(output_format="png")
    settings.values["jpeg_quality"] = 61  # a quality no default holds, so the block can only be right from this run
    plan = sheetjob.plan_sheets(video, profile)
    result = make_sheet(video, profile, settings, threading.Event())
    whole = result.output.read_bytes()
    root = read_stream(zlib.decompressobj(16 + 15).decompress(whole[whole.index(b"-VTXBGN-") + 12:]))
    assert root is not None
    options, environment = root.thing("options"), root.thing("settings")
    assert options is not None and environment is not None
    grid = plan.sheets[0].layout.grid
    assert grid.columns > 0 and grid.rows > 0
    assert options.whole("xTiles") == grid.columns and options.whole("yTiles") == grid.rows
    assert options.whole("tileWidth") == grid.thumbnail_width and options.whole("tileHeight") == grid.thumbnail_height
    assert options.whole("timePosition") == 0  # top left, the corner this profile asks for
    assert options.whole("timelineDirection") == 1  # row by row
    assert environment.whole("jpegQuality") == 61  # the Environment of this run, not the usual value
    block = read_block(whole)
    assert block is not None
    # the moments are the moments this run planned, in the order the places are filled
    assert [round(mark.seconds, 3) for mark in block.frames] == [round(second, 3) for second in plan.sheets[0].positions]


@pytest.mark.parametrize("header_position", ["top_left", "bottom_right"])
def test_every_rectangle_in_the_block_is_where_the_thumbnail_really_is(qtbot: QtBot, test_videos: VideoSamples,
                                                                      tmp_path: Path, header_position: str) -> None:
    # D-028: a viewer starts the video of the thumbnail that was clicked, so the rectangles must be the real ones, whether the
    # header stands above the thumbnails or below them
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=3, simple_rows=2, simple_tile_width=24,
                           background_colour="#ff00ff", header_position=header_position, time_on=False, shadow_on=False)
    result = make_sheet(video, profile, program(output_format="png"), threading.Event())
    picture = QImage(str(result.output))
    block = read_block(result.output.read_bytes())
    assert block is not None and len(block.frames) == 6
    background = QColor("#ff00ff").rgb()
    for mark in block.frames:
        middles = [(mark.left + 1, mark.top + 1), (mark.left + mark.width // 2, mark.top + mark.height // 2),
                   (mark.left + mark.width - 2, mark.top + mark.height - 2)]
        assert all(picture.pixel(x, y) != background for x, y in middles)  # the thumbnail really stands there
        assert mark.left > 0 and mark.top > 0
        assert picture.pixel(mark.left - 1, mark.top - 1) == background  # and it starts exactly there


def test_a_sheet_without_a_single_frame_carries_no_block(qtbot: QtBot, test_videos: VideoSamples, tmp_path: Path) -> None:
    # D-028: a picture that shows no frame has nothing to say about a video
    video = video_in(tmp_path, test_videos)
    profile = fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1, simple_tile_width=16)
    sheet = make_sheet_image(video, profile, threading.Event())
    empty = sheetjob.Sheet(sheet.image, sheet.layout, sheet.part, sheet.shots, ())
    assert sheetjob.sheet_block(video, profile, program(), empty) == b""
    assert sheetjob.sheet_block(video, profile, program(), sheet) != b""


def test_the_block_of_a_web_address_holds_that_address(qtbot: QtBot, tmp_path: Path, web_videos: str) -> None:
    # D-028: a video given by a web address has no path; the block holds the address itself (D-027)
    address = WebAddress(web_videos + "plain.mp4")
    profile = fast_profile(grid_mode="simple", simple_columns=2, simple_rows=1, simple_tile_width=16)
    sheet = make_sheet_image(address, profile, threading.Event())
    block = read_block(b"\xff\xd8" + sheetjob.sheet_block(address, profile, program(), sheet))
    assert block is not None and block.video == str(address)
