"""The audit findings a person sees in the windows (changelist 3.0.130, step 2, D-034): Dutch where English stood, ffprobe's reason on
hover, texts and widths that follow a change of language, the drawing pane's sizes that follow the UI scaling, the header text box at
the height of the profile shown, no limit of 1024 videos at the same time, and a settings file that cannot be written is said."""
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtWidgets import QApplication, QComboBox, QPushButton, QWidget
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.config.fields import GENERAL
from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import Settings, load_settings
from chrono_thumbnails.core import language
from chrono_thumbnails.core.autogrid import GridError
from chrono_thumbnails.engine import sheetrules
from chrono_thumbnails.ui import languageswitch, mainwindow, ownwindows
from chrono_thumbnails.ui.mainwindow import LENGTH, MainWindow
from chrono_thumbnails.ui.optionwindows import WIDER_THAN_WORDS, ColourButton, LinesBox, _combo_width
from chrono_thumbnails.ui.programscale import set_program_scale
from chrono_thumbnails.ui.settingswindow import SettingsWindow
from chrono_thumbnails.ui.sketchpane import SheetSketch
from tests.conftest import VideoSamples
from tests.ui.test_ui_windows import window_with_videos

# --- Version ------------------------------------------------------------
__version__ = "test_ui_audit_seen.py 3.0.134"

# --- Version history ----------------------------------------------------
# v3.0.134: Check for updates has a width of its own, so the lists that follow their choice are the others (the owner)
# v3.0.133: Tests run in Dutch too; a test of the US English words is marked english_words (D-034)
# v3.0.132: A row waits for its length by its data, not by an empty cell; special_layout comes from engine/sheetrules.py (D-034)
# v3.0.131: Initial (D-034)


def application() -> QApplication:
    found = QApplication.instance()
    assert isinstance(found, QApplication)
    return found


@pytest.fixture(autouse=True)
def every_message_answered(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """A message the program shows is noted and answered, so no test stands waiting for a person."""
    shown: list[str] = []

    def message(icon: CMessageBox.Icon, parent: QWidget | None, title: str, text: str, buttons: CMessageBox.StandardButton,
                default: CMessageBox.StandardButton) -> CMessageBox.StandardButton:
        shown.append(text)
        return CMessageBox.StandardButton.Ok

    monkeypatch.setattr(ownwindows, "_message", message)
    return shown


@pytest.fixture
def dutch() -> Iterator[None]:
    """The program's own Dutch, switched as the Language list switches it; US English again afterwards."""
    languageswitch.install()
    languageswitch.switch(application(), "nl")
    yield
    languageswitch.switch(application(), language.DEFAULT_LANGUAGE)


def test_a_video_that_cannot_be_read_says_so_in_dutch_with_ffprobes_reason_on_hover(qtbot: QtBot, test_videos: VideoSamples,
                                                                                     dutch: None) -> None:
    # part 3 #1 and #2, the owner's decision C 22
    window = window_with_videos(qtbot, [test_videos.plain])
    path = next(iter(window._items))
    item = window._items[path]
    item.setText(LENGTH, "")  # as before its length came in
    item.setData(LENGTH, mainwindow.LENGTH_ROLE, None)
    window.show_length(path, None, "Invalid data found when processing input")
    assert item.text(LENGTH) == "onleesbaar" and item.toolTip(LENGTH) == "Invalid data found when processing input"


def test_an_own_set_that_cannot_be_read_names_its_field_in_dutch(dutch: None) -> None:
    # part 3 #3
    profile = Profile("A")
    profile.set("special_use", "construction_set")
    profile.set("special_layout", "...")  # no tile at all
    with pytest.raises(GridError) as error:
        sheetrules.special_layout(profile)
    assert str(error.value).startswith("Bouwset: ")


def test_after_a_change_of_language_every_list_is_as_wide_as_its_choice_in_the_new_words(qtbot: QtBot, dutch: None) -> None:
    # part 4 #5: a list kept the width of its English word
    save_profile(Profile("A"))
    languageswitch.switch(application(), language.DEFAULT_LANGUAGE)
    window = SettingsWindow("A", load_settings())
    qtbot.addWidget(window)
    languageswitch.switch(application(), "nl")
    fitted = [editor.widget for key, editor in window.editors.items()
              if isinstance(editor.widget, QComboBox) and editor.fit is not None and key not in WIDER_THAN_WORDS]
    assert fitted
    for box in fitted:
        assert isinstance(box, QComboBox)
        assert box.width() == _combo_width(box, box.currentText()), box.currentText()


def test_the_color_button_and_the_sidebar_are_as_wide_as_their_words_need(qtbot: QtBot) -> None:
    # part 4 #10 and #11: fitted to English; never narrower than the owner's 60 and 160 pixels
    button = ColourButton(lambda colour: None)
    qtbot.addWidget(button)
    assert button.width() == 60  # "Color" fits in the owner's width
    button.setText("Kleurenwaaier voor het palet")
    languageswitch.notifier().changed.emit()
    assert button.width() > button.fontMetrics().horizontalAdvance("Kleurenwaaier voor het palet") > 60
    save_profile(Profile("A"))
    window = SettingsWindow("A", load_settings(), opening=GENERAL)
    qtbot.addWidget(window)
    window.items[GENERAL].setText(0, "Een heel lange naam van een pagina")
    languageswitch.notifier().changed.emit()
    assert window.sidebar.width() >= window.sidebar.sizeHintForColumn(0) > 160


def test_the_drawing_pane_sizes_follow_the_ui_scaling(qtbot: QtBot) -> None:
    # part 4 #8 and #9
    sketch = SheetSketch()
    qtbot.addWidget(sketch)
    try:
        set_program_scale(200)
        assert sketch.heightForWidth(10) == 120
    finally:
        set_program_scale(100)
    assert sketch.heightForWidth(10) == 60


def test_the_header_text_box_takes_the_height_of_the_profile_shown(qtbot: QtBot) -> None:
    # part 4 #13: the box kept the height of the profile shown before
    many = Profile("Many")
    many.set("header_template", "\n".join(f"line {number}" for number in range(12)))
    save_profile(many)
    save_profile(Profile("Few"))
    window = SettingsWindow("Many", load_settings())
    qtbot.addWidget(window)
    box = window.editors["header_template"].widget.findChildren(LinesBox)[0]
    tall = box.wanted
    window.show_profile("Few")
    assert box.wanted < tall


def test_as_many_videos_at_the_same_time_as_the_person_types(qtbot: QtBot) -> None:
    # part 3 #4, the owner's decision C 20: OR-2, no maximum of the program's own
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.parallel_box.maximum() > 1024
    window.parallel_box.setValue(5000)
    assert window.parallel_box.value() == 5000


@pytest.mark.english_words
def test_a_settings_file_that_cannot_be_written_is_said_under_the_list(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch,
                                                                       tmp_path: Path) -> None:
    # part 3 #6
    window = MainWindow()
    qtbot.addWidget(window)

    def full(settings: Settings) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(mainwindow, "save_settings", full)
    def folder(*arguments: object) -> tuple[str, bool]:
        return str(tmp_path), False

    monkeypatch.setattr(mainwindow, "ask_folder_and_subfolders", folder)
    def nothing_added(files: object, folders: object) -> None:
        return None

    monkeypatch.setattr(window, "add_videos", nothing_added)
    window.ask_folders()
    assert window.message.text() == "The settings could not be written (the disk is full)."
