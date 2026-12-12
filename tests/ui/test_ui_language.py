"""Settings > General > Language, step 4 (D-033): a language picked shows at once in every window, Cancel puts the one before back, a
name the person typed never changes, the list names every language in its own words, and Japanese has a font on every computer."""
from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication, QComboBox, QFileDialog, QLabel
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.applies import DENSE
from chrono_thumbnails.config.fields import GENERAL, PROFILE_PAGES, SHARED_PAGES
from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import load_settings
from chrono_thumbnails.core import language
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.app import start_language
from chrono_thumbnails.ui.bundledfonts import FONT_FOLDER, JAPANESE_FONT_FILES, japanese_font_when_missing
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.settingswindow import SettingsWindow

from tests.test_language import write_mo

# --- Version ------------------------------------------------------------
__version__ = "test_ui_language.py 3.1.147"

# --- Version history ----------------------------------------------------
# v3.1.147: The language list starts with the language in use (D-037)
# v3.1.146: The Settings window's title names the program (D-037)
# v3.0.133: The tests of switching languages start in US English, so they are marked english_words (D-034)
# v2.0.125: Every page of the Settings window opens from its sidebar row in another language
# v2.0.121: Initial release (D-033)

DUTCH: dict[str, str | tuple[str, ...]] = {"Settings": "Instellingen", "{program} - Settings": "{program} - Instellingen", "Start": "Beginnen", "Language": "Taal", "General": "Algemeen"}
from tests.ui.test_ui_windows import Chooses


def application() -> QApplication:
    found = QApplication.instance()
    assert isinstance(found, QApplication)
    return found


@pytest.fixture(autouse=True)
def dutch_at_hand(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Iterator[Path]:
    """A Dutch translation of a few texts, made for the test; afterwards US English again, as for every other test."""
    folder = tmp_path / "translations"
    folder.mkdir()
    write_mo(folder / "nl.mo", DUTCH)
    monkeypatch.setattr(language, "TRANSLATIONS_FOLDER", folder)
    languageswitch.install()
    yield folder
    languageswitch.switch(application(), language.DEFAULT_LANGUAGE)
    language.start(language.DEFAULT_LANGUAGE)


def windows(qtbot: QtBot) -> tuple[MainWindow, SettingsWindow]:
    save_profile(Profile("Start"))  # a name the person typed that is also a text of the program
    main = MainWindow()
    qtbot.addWidget(main)
    settings = SettingsWindow("Start", load_settings(), main, GENERAL)
    qtbot.addWidget(settings)
    return main, settings


def pick(settings: SettingsWindow, code: str) -> None:
    box = settings.editors["language"].widget
    assert isinstance(box, QComboBox)
    box.setCurrentIndex(box.findData(code))


@pytest.mark.english_words
def test_a_language_picked_shows_at_once_in_every_window_and_cancel_puts_the_one_before_back(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    main, settings = windows(qtbot)
    assert (main.start_button.text(), settings.windowTitle()) == ("Start", "Chrono Thumbnails - Settings")
    pick(settings, "nl")
    assert language.in_use() == "nl"
    assert (main.start_button.text(), main.settings_button.text()) == ("Beginnen", "Instellingen")  # the main window, at once
    assert settings.windowTitle() == "Chrono Thumbnails - Instellingen" and settings.items[GENERAL].text(0) == "Algemeen"  # and Settings itself
    settings.reject()
    assert language.in_use() == language.DEFAULT_LANGUAGE
    assert (main.start_button.text(), settings.items[GENERAL].text(0)) == ("Start", "General")


def test_ok_keeps_the_language_picked(qtbot: QtBot) -> None:
    _main, settings = windows(qtbot)
    pick(settings, "nl")
    settings.ok_button.click()
    assert load_settings().program.values.get("language") == "nl" and language.in_use() == "nl"


def test_a_name_the_person_typed_never_changes_with_the_language(qtbot: QtBot) -> None:
    _main, settings = windows(qtbot)
    pick(settings, "nl")
    assert settings.names.currentText() == "Start"  # the profile's name, though "Start" is also a text of the program


def test_the_list_names_every_language_in_its_own_words_in_any_language(qtbot: QtBot) -> None:
    _main, settings = windows(qtbot)
    box = settings.editors["language"].widget
    assert isinstance(box, QComboBox)
    names = [box.itemText(index) for index in range(box.count())]
    assert sorted(names) == sorted(name for _code, name in language.LANGUAGES)  # the one in use first (D-037)
    pick(settings, "nl")
    assert sorted(box.itemText(index) for index in range(box.count())) == sorted(names)  # the same names, never translated


def test_a_language_value_that_cannot_be_used_starts_us_english() -> None:
    # OR-4: a value from a damaged settings file, or a language whose file is gone, never stops the start
    assert start_language(application(), "../../somewhere") == language.DEFAULT_LANGUAGE
    assert start_language(application(), 12) == language.DEFAULT_LANGUAGE
    assert start_language(application(), "de") == language.DEFAULT_LANGUAGE  # no file for it in this test's folder
    assert start_language(application(), "nl") == "nl"


def test_japanese_has_a_font_on_every_computer() -> None:
    # D-033: Noto Sans JP comes with the program and is used only where the computer has no Japanese font
    for name in JAPANESE_FONT_FILES:
        font_id = QFontDatabase.addApplicationFont(str(FONT_FOLDER / name))
        assert font_id >= 0 and "Noto Sans JP" in QFontDatabase.applicationFontFamilies(font_id)
    assert japanese_font_when_missing() in (None, "Noto Sans JP")
    assert QFontDatabase.families(QFontDatabase.WritingSystem.Japanese)  # after it, there is always one


@pytest.mark.english_words
def test_every_sidebar_row_opens_its_own_page_in_another_language(qtbot: QtBot, dutch_at_hand: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.125, the owner: in Dutch "Indeling" was lit but General stayed in view, as the window took the row's words for its page
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    pages = (*PROFILE_PAGES, *SHARED_PAGES)
    write_mo(dutch_at_hand / "nl.mo", {**DUTCH, **{page: f"NL {page}" for page in pages}})
    _main, settings = windows(qtbot)
    pick(settings, "nl")
    settings.show()
    for page in pages:
        settings.sidebar.setCurrentItem(settings.items[page])
        row = settings.sidebar.currentItem()
        assert row is not None and row.text(0) == f"NL {page}"  # it shows the Dutch words
        assert settings.page() == page and settings.pages[page].isVisible()


@pytest.mark.english_words
def test_the_sort_buttons_of_the_main_window_change_with_the_language(qtbot: QtBot, dutch_at_hand: Path) -> None:
    write_mo(dutch_at_hand / "nl.mo", {**DUTCH, "Name": "Naam", "Date": "Datum"})
    main, settings = windows(qtbot)
    assert (main.sort_name_button.text().split()[0], main.sort_date_button.text().split()[0]) == ("Name", "Date")
    pick(settings, "nl")
    assert (main.sort_name_button.text().split()[0], main.sort_date_button.text().split()[0]) == ("Naam", "Datum")


@pytest.mark.english_words
def test_the_headers_of_the_file_list_and_the_cogwheel_follow_every_change_of_language(qtbot: QtBot, dutch_at_hand: Path) -> None:
    write_mo(dutch_at_hand / "nl.mo", {**DUTCH, "Length": "Lengte", "The profiles, where the sheets go, and the program's own settings": "Profielen"})
    write_mo(dutch_at_hand / "de.mo", {"Length": "Länge"})
    main, settings = windows(qtbot)
    header = main.queue.headerItem()
    assert header is not None
    column = [header.text(index) for index in range(header.columnCount())].index("Length")
    for code, words in (("nl", "Lengte"), ("de", "Länge"), (language.DEFAULT_LANGUAGE, "Length"), ("nl", "Lengte")):
        pick(settings, code)
        assert header.text(column) == words
    assert main.cogwheel_button.toolTip() == "Profielen" == main.settings_button.toolTip()


@pytest.mark.english_words
def test_the_hover_text_of_a_greyed_answer_comes_in_the_chosen_language(qtbot: QtBot, dutch_at_hand: Path) -> None:
    write_mo(dutch_at_hand / "nl.mo", {**DUTCH, DENSE: "Alleen met één frame per zoveel seconden"})
    _main, settings = windows(qtbot)
    answer = settings.editors["intro_density"].options["oftener"]
    assert not answer.isEnabled() and answer.toolTip() == DENSE  # spread evenly, the default: a denser intro does nothing
    pick(settings, "nl")
    assert answer.toolTip() == "Alleen met één frame per zoveel seconden"


THE_PROGRAMS_TRANSLATIONS = language.TRANSLATIONS_FOLDER  # before dutch_at_hand points it at a folder of the test


def file_window_labels() -> list[str]:
    dialog = QFileDialog(None, "", "", "")
    dialog.setOption(QFileDialog.Option.DontUseNativeDialog)
    labels = [label.text() for label in dialog.findChildren(QLabel) if label.text()]
    dialog.deleteLater()
    return labels


@pytest.mark.english_words
@pytest.mark.parametrize("code", [code for code, _name in language.LANGUAGES if code not in (language.DEFAULT_LANGUAGE, "en_GB")])
def test_the_file_window_has_no_english_label_left_in_any_language(qtbot: QtBot, code: str, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-033: Qt's own words follow the language; Qt's own file of most languages lacks "Look in" and "Files of type" with their
    # shortcut letter, which Qt 6 asks for, so the program's own qtfix files give them
    monkeypatch.setattr(language, "TRANSLATIONS_FOLDER", THE_PROGRAMS_TRANSLATIONS)
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    english = file_window_labels()
    assert "&Look in:" in english and "Files of &type:" in english
    try:
        languageswitch.install_qt_translation(application, code)
        assert not {"&Look in:", "Files of &type:"} & set(file_window_labels())
    finally:
        languageswitch.install_qt_translation(application, language.DEFAULT_LANGUAGE)
    assert file_window_labels() == english  # back to US English: every one of Qt's own words in English again



def test_after_a_switch_the_language_in_use_stands_at_the_top_of_the_list(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 8.1.3: the current language at the top, also right after it was picked (D-037)
    _main, settings = windows(qtbot)
    box = settings.editors["language"].widget
    assert isinstance(box, QComboBox)
    pick(settings, "nl")
    assert box.itemData(0) == "nl" and box.currentData() == "nl" and language.in_use() == "nl"
    others = [box.itemText(index) for index in range(1, box.count())]
    assert others == sorted(others, key=str.casefold) and "English (United States)" in others
