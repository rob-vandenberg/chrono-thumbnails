"""What the audit found fragile in the windows (D-034, step 3): state is kept as data, never read back from what a cell or label
shows."""

from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QApplication, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import load_settings
from chrono_thumbnails.core import language
from chrono_thumbnails.engine.jobs import CANCELLED_JOB
from chrono_thumbnails.ui import languageswitch, mainwindow, ownwindows
from chrono_thumbnails.ui.mainwindow import MARK, SIZE, RowState
from chrono_thumbnails.ui.settingswindow import SettingsWindow
from tests.conftest import VideoSamples
from tests.ui.test_ui_windows import window_with_videos

# --- Version ------------------------------------------------------------
__version__ = "test_ui_audit_fragile.py 3.0.132"

# --- Version history ----------------------------------------------------
# v3.0.132: Initial (D-034)


def application() -> QApplication:
    found = QApplication.instance()
    assert isinstance(found, QApplication)
    return found


@pytest.fixture(autouse=True)
def every_message_answered(monkeypatch: pytest.MonkeyPatch) -> None:
    """A message the program shows is answered, so no test stands waiting for a person."""
    def message(icon: CMessageBox.Icon, parent: QWidget | None, title: str, text: str, buttons: CMessageBox.StandardButton,
                default: CMessageBox.StandardButton) -> CMessageBox.StandardButton:
        return CMessageBox.StandardButton.Ok

    monkeypatch.setattr(ownwindows, "_message", message)


@pytest.fixture
def dutch() -> Iterator[None]:
    languageswitch.install()
    languageswitch.switch(application(), "nl")
    yield
    languageswitch.switch(application(), language.DEFAULT_LANGUAGE)


def test_a_video_whose_reason_is_the_word_cancelled_failed_and_was_not_cancelled(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # part 3, identity and state: a failure was told from a cancel by the words of its reason
    window = window_with_videos(qtbot, [test_videos.plain])
    path = next(iter(window._items))
    window.video_finished(path, None, "cancelled")
    item = window._items[path]
    assert mainwindow.row_state(item) is RowState.FAILED and item.text(MARK) == mainwindow.FAILED_MARK


def test_a_cancelled_video_is_told_by_its_mark_whatever_its_reason_says(qtbot: QtBot, test_videos: VideoSamples) -> None:
    window = window_with_videos(qtbot, [test_videos.plain])
    path = next(iter(window._items))
    window.video_finished(path, CANCELLED_JOB, "")
    assert mainwindow.row_state(window._items[path]) is RowState.CANCELLED


def test_a_row_ready_before_a_change_of_language_shows_its_size_again_after_the_run(qtbot: QtBot, test_videos: VideoSamples,
                                                                                    dutch: None) -> None:
    # part 3, identity and state: show_sizes_again compared the Size cell with the word Ready of the language in use
    window = window_with_videos(qtbot, [test_videos.plain])
    item = next(iter(window._items.values()))
    item.setData(MARK, mainwindow.STATE_ROLE, RowState.READY)
    window.show_in_size_cell(item, "Ready")  # the word of the language the run started in
    window.show_sizes_again()
    assert item.text(SIZE) == str(item.data(SIZE, mainwindow.SIZE_ROLE))


def test_a_line_added_under_the_list_keeps_the_lines_before_it_whatever_the_label_shows(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # part 3, identity and state: orphans_cleaned and combine_finished read the label back
    window = window_with_videos(qtbot, [test_videos.plain])
    window.show_message("first")
    window.message.setText("")  # the label says something else, as after an elision or a language switch
    window.combine_finished("folder", ["picture.jpg"], "")
    assert window.message_lines[0] == "first" and len(window.message_lines) == 2


def test_the_drawing_shape_is_kept_by_its_value_not_by_its_words(qtbot: QtBot) -> None:
    # part 4, identity and state: the pane's shape was read from its shown text
    save_profile(Profile("A"))
    settings = load_settings()
    settings.sketch_shape = "9:16"
    window = SettingsWindow("A", settings)
    qtbot.addWidget(window)
    window.pane.shape.setItemText(window.pane.shape.currentIndex(), "portrait")  # its words may change, its value may not
    assert window.pane.shape_name() == "9:16"


def test_a_new_profile_under_the_name_of_a_deleted_one_shows_none_of_its_problems(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # part 4, one source of truth: the problems of a profile were kept apart from it and outlived its deletion
    from chrono_thumbnails.config.profile import file_of
    from tests.ui.test_ui_settingswindow import typed

    save_profile(Profile("A"))
    file_of("B").write_text("not a profile", encoding="utf-8")  # B loads with a problem

    def agreed(*arguments: object, **named: object) -> bool:
        return True

    monkeypatch.setattr("chrono_thumbnails.ui.settingswindow.ask_yes_no", agreed)
    typed(monkeypatch, "B")
    window = SettingsWindow("A", load_settings())
    qtbot.addWidget(window)
    window.names.setCurrentText("B")
    assert window.message.text()  # what loading B reported
    window.delete_current()
    window.new_button.click()  # a new B, with the defaults
    assert window.names.currentText() == "B" and window.message.text() == ""


def test_the_number_of_videos_at_the_same_time_is_kept_in_the_settings_as_it_changes(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # part 3, identity and state: the number lived in the box and reached the settings only when the window closed
    window = window_with_videos(qtbot, [test_videos.plain])
    window.parallel_box.setValue(7)
    assert window.settings.parallel_videos == 7 and window.parallel_videos() == 7


def test_a_clean_up_result_of_an_unknown_kind_is_a_fault_of_the_program(qtbot: QtBot, test_videos: VideoSamples) -> None:
    # part 3, errors: anything but the two lists was ignored without a word
    window = window_with_videos(qtbot, [test_videos.plain])
    window.orphans_cleaned("folder", CANCELLED_JOB, "")  # a cancel says nothing
    with pytest.raises(TypeError):
        window.orphans_cleaned("folder", "nonsense", "")


def test_the_drop_border_follows_the_ui_scaling() -> None:
    # part 3, sizes: the border of 2 pixels stayed 2 at every scale
    from chrono_thumbnails.ui.programscale import program_scale, set_program_scale

    was = program_scale()
    try:
        set_program_scale(150)
        assert "border: 3px" in mainwindow.drop_mark()
    finally:
        set_program_scale(was)


def test_the_settings_window_opened_on_a_damaged_profile_says_so() -> None:
    # found with part 4: the settings' own line, empty or not, took the place of what loading the first profile reported
    from chrono_thumbnails.config.profile import file_of

    save_profile(Profile("A"))
    file_of("B").write_text("not a profile", encoding="utf-8")
    window = SettingsWindow("B", load_settings())
    try:
        assert "B" in window.message.text()
    finally:
        window.deleteLater()
