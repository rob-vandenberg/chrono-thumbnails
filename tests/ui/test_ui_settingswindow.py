import json
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QByteArray, QPoint, QRect, QSize, Qt
from PySide6.QtGui import QFontMetrics, QImage, QScreen, QShortcut
from PySide6.QtWidgets import (
    QApplication, QComboBox, QGroupBox, QLabel, QPlainTextEdit, QProgressBar, QPushButton, QRadioButton, QSpinBox,
    QWidget,
)
from pytestqt.qtbot import QtBot

from chrono_thumbnails.ui.c_message_box import CMessageBox
from chrono_thumbnails.config.applies import STEP
from chrono_thumbnails.config.fields import BY_KEY, FIELDS, GENERAL, LAYOUT, PROFILE_PAGES, SHARED_PAGES
from chrono_thumbnails.config.profile import Profile, file_of, list_profiles, load_profile, save_profile
from chrono_thumbnails.config.settings import Settings, load_settings, save_settings
from chrono_thumbnails.core.headertext import DEFAULT_TEMPLATE, VARIABLES
from chrono_thumbnails.core.specialgrid import PRESETS, layout_picture
from chrono_thumbnails.ui import colours, mainwindow, ownwindows, scaledstyle, settingswindow
from chrono_thumbnails.ui.bundledfonts import register_bundled_fonts
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.settingswindow import PAGE_ROLE, PAGE_WIDTH, PROFILES, SettingsWindow
from chrono_thumbnails.ui.sketchpane import HANDLE_WIDTH, LEAST_WIDTH, plan_summary, sample_info
from tests.conftest import VideoSamples
from tests.ui.test_ui_sheet import fast_profile
from tests.ui.test_ui_windows import Answers, Chooses

# --- Version ------------------------------------------------------------
__version__ = "test_ui_settingswindow.py 3.1.157"

# --- Version history ----------------------------------------------------
# v3.1.157: The strip's tab is scrollbar_handle, 10 wide with 1 free on each side
# v3.1.156: The strip stays with the pane open, its triangle points where a click takes the pane, clicked only; the handle keeps the window's width
# v3.1.155: The least inside 760 x 559, worked out from the gaps of the application requirements 4, in the program's own style
# v3.1.151: Started with --dark, Theme shows Dark, Cancel keeps it, OK keeps the stored theme unless one is chosen (D-037)
# v3.1.146: The title, minimize and maximize, the system's button order, no default button, the Unsaved changes and Restore defaults questions, 6 between round buttons (D-037)
# v3.0.144: The short text of the ellipsis test fits beside the buttons in every language
# v3.0.136: The inside first opens and is at least 720 x 550, scaled; exactly 24 above the buttons; a frame of width 0 is known (the owner)
# v3.0.135: The pane on screen widens the window and the pane gone narrows it, a switch of page and a drag included; the size is kept without the pane (the owner)
# v3.0.134: The pane widens the window by its width and narrows it by that again, on its screen (the owner)
# v3.0.133: Tests run in Dutch too: a sidebar row is known by its page, a group by a field it holds, a list entry by its key; a test of the US English words is marked english_words (D-034)
# v3.0.132: The info button is clicked as the person does (D-034)
# v3.0.130: The Settings window's place under its fixed key; messages answered where the program shows them all (D-034)
# v2.0.121: Language stands first on General (D-033)
# v2.0.120: General also holds Check for updates and Factory reset (D-032)
# v2.0.117: Up from Layout reaches General; Apply is grey while nothing is pending
# v2.0.116: General first with Theme as round buttons; Settings opens on General, the cogwheel on Layout; the own button icons
# v2.0.115: The cogwheel beside the profile opens the Settings window and is off during a run
# v2.0.114: The Moments test is named after the least page place, not 500
# v2.0.113: The page place 515
# v2.0.112: "When they do not fit:"; Moments fits at 500 with the longest choice
# v2.0.111: A list is as wide as its choice, opened it shows every entry; Moments fits at 500
# v2.0.110: The header variables at the top and as high as their lines; the Header text block without room to spare
# v2.0.109: A pane dragged shut opens again while held; the Mosaic's names above their boxes; Color 60; the page place 500
# v2.0.108: The page place at least 520 wide; every page fits in it, the header's variables wrap
# v2.0.107: The page place at least 560 wide (PAGE_WIDTH)
# v2.0.105: The page place at least 700 wide, the pane that widens the window, extra width to the open pane, the first size
# v2.0.103: The preview's progress in the pane, Enter means OK, sideways scroll bars only when needed
# v2.0.102: The type's place as high as the chosen type, Tiles in one column, the header text box that gives way, the Mosaic in 16:9
# v2.0.101: The least and first size, pages that scroll, the sidebar's width and end, the header text box that grows
# v2.0.100: Initial: the one Settings window, its sidebar, profile row, bottom row and drawing pane (D-029); the tests of the
#           Profiles, Environment and Settings windows that still hold are carried over to it


def settings_window(qtbot: QtBot, chosen: str = "A", settings: Settings | None = None, shown: bool = False) -> SettingsWindow:
    if not file_of(chosen).exists():
        save_profile(Profile(chosen))
    window = SettingsWindow(chosen, settings if settings is not None else load_settings())

    def without_question(window: QWidget) -> None:  # the end of the test closes the window: changes it left are thrown away unasked
        if isinstance(window, SettingsWindow) and window.isVisible() and window.pending():
            window.discard()

    qtbot.addWidget(window, before_close_func=without_question)
    if shown:
        window.show()
        qtbot.waitExposed(window)
        qtbot.wait(20)  # the window takes its size and opens its pane one turn after it shows, as Qt sizes a new window itself
    return window


def file_answer(path: Path) -> Callable[..., str]:
    """What a file window answers: this file."""
    def answer(*arguments: object) -> str:
        return str(path)

    return answer


def typed(monkeypatch: pytest.MonkeyPatch, *names: str) -> None:
    """The names the person types, one per question for a name."""
    answers = iter(names)

    def ask_text(parent: QWidget | None, title: str, label: str, start: str = "") -> tuple[str, bool]:
        return next(answers), True

    monkeypatch.setattr(settingswindow, "ask_text", ask_text)


# --- the sidebar and the pages ----------------------------------------------------------------------------------------------------


def test_the_sidebar_holds_ten_fixed_items_and_one_click_shows_a_page(qtbot: QtBot) -> None:
    # D-029: Profiles with its five parts indented under it, then Files, Extra files and Program; always open. D-030: General first
    window = settings_window(qtbot, shown=True)
    top = [window.sidebar.topLevelItem(index) for index in range(window.sidebar.topLevelItemCount())]
    # each row is known by the page it opens, the same in every language (D-034)
    assert [item.data(0, PAGE_ROLE) for item in top if item is not None] == [GENERAL, PROFILES, *SHARED_PAGES[1:]]
    profiles = window.items[PROFILES]
    children = [profiles.child(index) for index in range(profiles.childCount())]
    assert [item.data(0, PAGE_ROLE) for item in children if item is not None] == list(PROFILE_PAGES)
    assert profiles.isExpanded() and not window.sidebar.itemsExpandable()
    assert window.page() == PROFILE_PAGES[0]  # it opens on Layout
    for page in (*PROFILE_PAGES, *SHARED_PAGES):
        window.sidebar.setCurrentItem(window.items[page])  # one click
        assert window.page() == page and window.pages[page].isVisible()
        assert window.names.isVisible() == (page in PROFILE_PAGES)  # the profile row stands on the profile pages only


def test_a_click_on_profiles_shows_layout_with_layout_lit(qtbot: QtBot) -> None:
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items["Files"])
    window.sidebar.setCurrentItem(window.items[PROFILES])
    qtbot.waitUntil(lambda: window.sidebar.currentItem() is window.items[PROFILE_PAGES[0]])
    assert window.pages[PROFILE_PAGES[0]].isVisible()


def test_every_field_has_its_editor_on_its_own_page(qtbot: QtBot) -> None:
    window = settings_window(qtbot)
    shown = {spec.key for spec in FIELDS if spec.shown}
    assert set(window.editors) == shown
    for key, editor in window.editors.items():
        page = BY_KEY[key].tab
        assert window.pages[page].isAncestorOf(editor.widget) or window.matrix_stack.isAncestorOf(editor.widget), key


def test_the_spacing_follows_the_application_requirements(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 2.5: 12 px to the edge, 18 between the sidebar and the page, 24 above the buttons, 6 between them
    window = settings_window(qtbot, shown=True)
    layout = window.layout()
    assert layout is not None
    margins = layout.contentsMargins()
    assert (margins.left(), margins.top(), margins.bottom()) == (12, 12, 12)
    assert window.pages[PROFILE_PAGES[0]].mapTo(window, QPoint(0, 0)).x() - (window.sidebar.x() + window.sidebar.width()) == 18
    shown = sorted((window.ok_button, window.apply_button, window.cancel_button), key=lambda button: button.x())  # the system's order
    assert [right.x() - (left.x() + left.width()) for left, right in zip(shown, shown[1:])] == [6, 6]
    assert window.width() - (shown[-1].x() + shown[-1].width()) == 12
    assert window.ok_button.mapTo(window, QPoint(0, 0)).y() - (window.sidebar.y() + window.sidebar.height()) == 24  # exactly (3.0.136)
    assert window.height() - (window.ok_button.mapTo(window, QPoint(0, 0)).y() + window.ok_button.height()) == 12


@pytest.fixture
def programs_style() -> Iterator[None]:
    """The program's own style, which sets the gaps the least height is worked out from (3.1.155); the style of before afterwards."""
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = application.style().name()
    scaledstyle.use_fusion(application, "linux")
    try:
        yield
    finally:
        application.setStyle(earlier)


@pytest.mark.usefixtures("programs_style")
def test_the_inside_first_opens_and_is_at_least_760_by_559_scaled(qtbot: QtBot) -> None:
    # 3.0.136, the owner: the size of the inside, the part the program controls; on General as small as that, at 100 % and 110 %;
    # since 3.1.155 760 wide and as high as General needs by the gaps of the application requirements 4.3: 559 at 100 %
    from chrono_thumbnails.ui.programscale import program_scale, set_program_scale

    was = program_scale()
    try:
        for scale in (100, 110):
            set_program_scale(scale)
            save_profile(Profile("A"))
            window = SettingsWindow("A", load_settings(), None, GENERAL)
            qtbot.addWidget(window)
            window.show()
            qtbot.waitExposed(window)
            size = QSize(round(760 * scale / 100), window.least_inside_height())
            assert scale != 100 or size == QSize(760, 559)
            qtbot.waitUntil(lambda: window.size() == size)
            assert window.minimumSize() == size
            window.reject()
    finally:
        set_program_scale(was)


def test_a_frame_without_side_borders_is_known_by_its_height(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.136: KDE draws a 42 pixel title bar and no side borders; that frame was taken for unknown and a 24 pixel title bar guessed
    window = settings_window(qtbot)
    inside = QRect(100, 142, 720, 550)

    def geometry() -> QRect:
        return inside

    def frame() -> QRect:
        return QRect(100, 100, 720, 592)

    monkeypatch.setattr(window, "geometry", geometry)
    monkeypatch.setattr(window, "frameGeometry", frame)
    monkeypatch.setattr(settingswindow.QGuiApplication, "platformName", lambda: "xcb")
    assert window.frame_size() == QSize(0, 42)


def test_a_long_message_beside_the_buttons_ends_in_an_ellipsis_on_its_one_line(qtbot: QtBot) -> None:
    # 3.0.136, reviewer: on one line, a longer message showed half a second line with nothing to say it went on
    window = settings_window(qtbot, shown=True)
    long = " ".join(["a message far longer than the room beside the buttons"] * 6)
    window.say(long)
    assert window.message.height() <= window.ok_button.height() and window.message.toolTip() == long
    picture = window.message.grab().toImage()
    window.message.setText(long[:5])  # "a mes": fits the room beside the buttons in every language, Dutch too
    short = window.message.grab().toImage()
    assert picture != short  # drawn, and differently from a text that fits
    shown = window.message.fontMetrics().elidedText(long, Qt.TextElideMode.ElideRight, window.message.contentsRect().width())
    assert shown.endswith("…")


def wide_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    """The test screen is 800 pixels wide; these tests are about a screen wide enough for the page place of PAGE_WIDTH."""

    def wide(window: QWidget) -> int:
        return 2560

    monkeypatch.setattr(settingswindow, "available_width", wide)


def narrow_screen(monkeypatch: pytest.MonkeyPatch) -> None:
    """A screen of 800 x 800, narrower than the window with its pane open: the test screen is 1920 x 1080 (D-037)."""

    def narrow(screen: QScreen) -> QRect:
        return QRect(0, 0, 800, 800)

    monkeypatch.setattr(QScreen, "availableGeometry", narrow)


@pytest.mark.usefixtures("programs_style")
def test_the_window_opens_at_its_least_width_with_the_pane_open_and_559_high_inside(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.105, the owner: the page place never narrower than PAGE_WIDTH (515 since 2.0.113); 3.0.136: the inside 550 high, the
    # title bar and frame on top; 559, as high as General needs, since 3.1.155
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    assert window.height() == window.minimumHeight() == 559
    assert window.pane.isVisible() and window.width() == window.minimumWidth()
    assert (window.profile_stack.width(), window.pane.width()) == (515, LEAST_WIDTH)  # the owner, 2.0.113
    window.resize(window.minimumSize())
    for page in (*PROFILE_PAGES, *SHARED_PAGES):  # every page fits or scrolls in a place of at least PAGE_WIDTH; the buttons stay in view
        window.sidebar.setCurrentItem(window.items[page])
        holder = window.shared_stack.currentWidget()
        assert holder is not None
        place = window.profile_stack if page in PROFILE_PAGES else holder.findChildren(QWidget)[0]
        qtbot.waitUntil(lambda: place.width() >= PAGE_WIDTH)
        assert window.cancel_button.geometry().bottom() < window.height()


def test_a_page_taller_than_the_window_scrolls_and_the_sidebar_and_buttons_stay(qtbot: QtBot) -> None:
    window = settings_window(qtbot, shown=True)
    window.resize(window.minimumSize())
    window.sidebar.setCurrentItem(window.items["Moments"])
    scroll = window.scrolls["Moments"]
    qtbot.waitUntil(lambda: scroll.verticalScrollBar().maximum() > 0)
    places = (window.sidebar.geometry(), window.names.mapTo(window, QPoint(0, 0)), window.ok_button.mapTo(window, QPoint(0, 0)))
    scroll.verticalScrollBar().setValue(scroll.verticalScrollBar().maximum())
    assert (window.sidebar.geometry(), window.names.mapTo(window, QPoint(0, 0)), window.ok_button.mapTo(window, QPoint(0, 0))) == places


def test_the_sidebar_is_160_wide_and_ends_level_with_the_pages_above_the_buttons(qtbot: QtBot) -> None:
    # 2.0.101, the owner's mockup: the row of buttons stands under the pages only, Restore Defaults at the page's left edge
    window = settings_window(qtbot, shown=True)
    assert window.sidebar.width() == 160
    assert window.sidebar.geometry().bottom() == window.area.geometry().bottom()
    assert window.sidebar.geometry().bottom() < window.defaults_button.mapTo(window, QPoint(0, 0)).y()
    assert window.defaults_button.mapTo(window, QPoint(0, 0)).x() == window.area.geometry().left()


def test_switching_the_layout_type_swaps_only_its_group_and_moves_nothing_above_it(qtbot: QtBot) -> None:
    # D-029: the three types are radio buttons; the group of the chosen one stands at the bottom of the page, so nothing above it
    # moves; 2.0.102: its place is as high as that group, not as the tallest
    window = settings_window(qtbot, shown=True)
    sheet_size = window.editors["sheet_max_width"].widget
    place = (window.matrix_stack.pos(), sheet_size.mapTo(window, QPoint(0, 0)))
    for mode, holder in window.matrix_boxes.items():
        window.field_changed("grid_mode", mode)
        assert window.matrix_stack.currentWidget() is holder
        assert (window.matrix_stack.pos(), sheet_size.mapTo(window, QPoint(0, 0))) == place
        qtbot.waitUntil(lambda: window.matrix_stack.minimumSizeHint().height() == holder.minimumSizeHint().height())
    assert len(window.editors["grid_mode"].options) == 3


def test_the_layout_page_scrolls_only_when_the_chosen_type_does_not_fit(qtbot: QtBot) -> None:
    # 2.0.102, the owner: a scroll bar only when the content really does not fit; Automatic fits at the least size
    window = settings_window(qtbot, shown=True)
    window.resize(window.minimumSize())
    scroll, page = window.scrolls["Layout"], window.pages["Layout"]
    for mode in window.matrix_boxes:
        window.field_changed("grid_mode", mode)

        def follows_the_room() -> bool:
            return scroll.verticalScrollBar().maximum() == max(0, page.minimumSizeHint().height() - scroll.viewport().height())

        qtbot.waitUntil(follows_the_room)
        if mode == "automatic":
            assert scroll.verticalScrollBar().maximum() == 0


def group_on_page(window: SettingsWindow, page: str, group: str) -> QGroupBox:
    """The group box of a group of a page, found by a field it holds, so it is found the same in every language (D-034)."""
    key = next(spec.key for spec in FIELDS if spec.tab == page and spec.group == group and spec.key in window.editors)
    widget: QWidget | None = window.editors[key].widget
    while widget is not None and not isinstance(widget, QGroupBox):
        widget = widget.parentWidget()
    assert isinstance(widget, QGroupBox), group
    return widget


def test_tiles_shows_time_on_each_tile_below_look(qtbot: QtBot) -> None:
    # 2.0.102, the owner: one column
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items["Tiles"])
    look, time = group_on_page(window, "Tiles", "Look"), group_on_page(window, "Tiles", "Time on each tile")
    assert time.x() == look.x() and time.y() > look.y() + look.height()


@pytest.mark.english_words
def test_what_does_not_apply_is_greyed_and_says_why(qtbot: QtBot) -> None:
    # D-029: no setting is ever silently ignored
    window = settings_window(qtbot)
    overflow = window.editors["overflow"].widget
    assert not overflow.isEnabled() and overflow.toolTip().startswith(STEP)
    window.field_changed("specific_step_on", True)
    assert overflow.isEnabled() and not overflow.toolTip().startswith(STEP)
    always = window.editors["name_taken"].options["number_always"]
    assert always.isEnabled()
    window.field_changed("existing_sheets", "skip")
    assert not always.isEnabled() and always.toolTip()


# --- the profile row ----------------------------------------------------------------------------------------------------------------


@pytest.mark.english_words
def test_new_save_as_rename_and_delete_act_at_once(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-029: + makes a profile with the defaults, Save as a copy of the profile shown, ✎ renames, ✕ asks and deletes
    answers = Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    typed(monkeypatch, "New one", "Copied", "Renamed")
    window = settings_window(qtbot)
    window.field_changed("margin", 17)
    window.new_button.click()
    assert list_profiles() == ["A", "New one"] and window.names.currentText() == "New one"
    assert window.current("margin") == BY_KEY["margin"].default
    window.names.setCurrentText("A")
    assert window.current("margin") == 17  # the change of A stays while another profile was shown
    window.save_as_action.trigger()
    assert list_profiles() == ["A", "Copied", "New one"] and window.names.currentText() == "Copied"
    assert load_profile("Copied").profile.whole("margin") == 17
    window.rename_button.click()
    assert list_profiles() == ["A", "New one", "Renamed"]
    window.delete_button.click()
    assert answers.shown == ["Delete the profile Renamed?"] and list_profiles() == ["A", "New one"]


def test_a_rename_may_keep_the_name_or_change_only_its_case(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # review of 2.0.100: OK on the name as it stood said that the profile already exists; on Windows a change of case did too
    answers = Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    typed(monkeypatch, "movies", "Movies")
    window = settings_window(qtbot, chosen="movies")
    window.rename_button.click()
    assert list_profiles() == ["movies"] and answers.shown == []
    window.rename_button.click()
    assert list_profiles() == ["Movies"] and window.names.currentText() == "Movies" and answers.shown == []


@pytest.mark.english_words
def test_the_last_profile_cannot_be_deleted(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    window = settings_window(qtbot)
    assert not window.delete_button.isEnabled() and "last" in window.delete_button.toolTip()
    window.delete_current()
    assert list_profiles() == ["A"] and answers.shown == []


@pytest.mark.english_words
def test_a_name_that_exists_is_asked_again(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    answers = Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    typed(monkeypatch, "A", "B")
    window = settings_window(qtbot)
    window.new_button.click()
    assert answers.shown == ["A profile named A already exists."] and list_profiles() == ["A", "B"]


def test_the_window_opens_on_the_chosen_profile_and_leaves_the_main_windows_choice(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-029: changing the dropdown here does not change the main window's choice; a rename is followed, a delete gives the first
    Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    for name in ("A", "M", "Z"):
        save_profile(Profile(name))
    main = MainWindow()
    qtbot.addWidget(main)
    main.profile_box.setCurrentText("M")
    steps: list[str] = []

    def browse(window: SettingsWindow) -> int:
        steps.append(window.names.currentText())
        window.names.setCurrentText("Z")
        return 0

    monkeypatch.setattr(SettingsWindow, "exec", browse)
    main.settings_button.click()
    assert steps == ["M"] and main.profile_box.currentText() == "M"
    typed(monkeypatch, "M2")

    def rename(window: SettingsWindow) -> int:
        window.rename_button.click()
        window.names.setCurrentText("A")
        return 0

    monkeypatch.setattr(SettingsWindow, "exec", rename)
    main.edit_settings()
    assert main.profile_box.currentText() == "M2"

    def delete(window: SettingsWindow) -> int:
        window.delete_button.click()
        return 0

    monkeypatch.setattr(SettingsWindow, "exec", delete)
    main.edit_settings()
    assert main.profile_box.currentText() == "A" and list_profiles() == ["A", "Z"]


# --- the bottom row -------------------------------------------------------------------------------------------------------------------


def test_ok_keeps_every_change_of_every_profile_and_page(qtbot: QtBot) -> None:
    save_profile(Profile("B"))
    window = settings_window(qtbot)
    window.field_changed("margin", 17)
    window.names.setCurrentText("B")
    window.field_changed("margin", 23)
    window.field_changed("existing_sheets", "skip")
    window.ok_button.click()
    assert load_profile("A").profile.whole("margin") == 17 and load_profile("B").profile.whole("margin") == 23
    assert load_settings().program.text("existing_sheets") == "skip"
    assert "existing_sheets" not in load_profile("B").profile.values  # a shared setting belongs to no profile (D-017)
    assert not window.isVisible()


def test_apply_keeps_and_stays_and_cancel_keeps_nothing_since(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_settings()
    window = settings_window(qtbot, settings=settings, shown=True)
    window.field_changed("margin", 17)
    window.field_changed("existing_sheets", "skip")
    window.apply_button.click()
    assert window.isVisible() and load_profile("A").profile.whole("margin") == 17 and load_settings().program.text("existing_sheets") == "skip"
    window.field_changed("margin", 29)
    window.field_changed("existing_sheets", "make_again")
    chooses = Chooses(monkeypatch, "discard")
    window.cancel_button.click()
    assert len(chooses.asked) == 1 and not window.isVisible()
    assert load_profile("A").profile.whole("margin") == 17
    assert settings.program.text("existing_sheets") == "skip" and load_settings().program.text("existing_sheets") == "skip"


def test_cancel_puts_the_colours_back_at_once(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017 (0.0.52): Colours shows at once; D-029: Cancel puts it back; D-030: a click on Dark, on General
    applied: list[str] = []
    monkeypatch.setattr(settingswindow, "apply_colours", applied.append)
    window = settings_window(qtbot)
    colours = window.editors["colour_scheme"]
    assert [text for _, text in colours.spec.choices] == ["Light", "Dark", "Follow the system"]
    colours.options["dark"].click()
    assert applied == ["dark"]
    Chooses(monkeypatch, "discard")
    window.reject()
    assert applied == ["dark", "system"] and load_settings().program.text("colour_scheme") == "system"


def started_dark(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """The program as --dark starts it, over the stored "Follow the system"; the colours put in use from here are listed."""
    monkeypatch.setattr(colours, "_this_run", ["dark"])
    applied: list[str] = []
    monkeypatch.setattr(settingswindow, "apply_colours", applied.append)
    return applied


def test_started_with_dark_the_theme_shows_dark_and_cancel_changes_nothing(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # the owner, 3.1.151: Settings shows the theme in use; APPLICATION-REQUIREMENTS 9.3.8: the stored setting stays (D-037)
    applied = started_dark(monkeypatch)
    window = settings_window(qtbot)
    assert window.editors["colour_scheme"].options["dark"].isChecked()
    window.reject()
    assert applied == [] and load_settings().program.text("colour_scheme") == "system"


def test_started_with_dark_cancel_after_another_theme_gives_dark_back(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    applied = started_dark(monkeypatch)
    window = settings_window(qtbot)
    window.editors["colour_scheme"].options["light"].click()
    Chooses(monkeypatch, "discard")
    window.reject()
    assert applied[0] == "light" and applied[-1] == "dark" and colours.theme_of_this_run() == "dark"
    assert load_settings().program.text("colour_scheme") == "system"


def test_started_with_dark_ok_without_touching_the_theme_keeps_the_stored_one(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    started_dark(monkeypatch)
    window = settings_window(qtbot)
    window.field_changed("update_check", "weekly")
    window.ok_button.click()
    stored = load_settings().program
    assert stored.text("update_check") == "weekly" and stored.text("colour_scheme") == "system"
    assert colours.theme_of_this_run() == "dark"


def test_started_with_dark_a_theme_chosen_in_settings_is_stored(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    started_dark(monkeypatch)
    window = settings_window(qtbot)
    window.editors["colour_scheme"].options["light"].click()
    window.ok_button.click()
    assert load_settings().program.text("colour_scheme") == "light" and colours.theme_of_this_run() is None


def test_colours_chosen_and_kept_apply_at_the_next_start(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    applied: list[str] = []
    monkeypatch.setattr(settingswindow, "apply_colours", applied.append)
    monkeypatch.setattr(mainwindow, "apply_colours", applied.append)
    window = settings_window(qtbot)
    window.field_changed("colour_scheme", "dark")
    window.ok_button.click()
    again = MainWindow()
    qtbot.addWidget(again)
    assert applied == ["dark", "dark"]


@pytest.mark.english_words
def test_restore_defaults_puts_back_the_page_in_view_after_a_question(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-029: on a profile page that part of the profile shown; on a shared page that page. APPLICATION-REQUIREMENTS 5.3 rule 3: the
    # same question everywhere, with Restore Defaults and Cancel, Cancel the default (D-037)
    window = settings_window(qtbot)
    window.field_changed("margin", 17)
    window.field_changed("timeline_flow", "column_by_column")
    window.field_changed("existing_sheets", "skip")
    chooses = Chooses(monkeypatch, "cancel")
    window.defaults_button.click()
    assert window.current("margin") == 17  # Cancel changes nothing
    assert chooses.asked == ["Restore defaults"] and chooses.texts == ["Restore the default values on this page?"]
    assert chooses.buttons == [([], ["Restore Defaults", "Cancel"], "cancel")]
    chooses = Chooses(monkeypatch, "restore")
    window.defaults_button.click()
    assert window.current("margin") == BY_KEY["margin"].default and window.current("timeline_flow") == "column_by_column"
    assert window.current("existing_sheets") == "skip"
    window.sidebar.setCurrentItem(window.items["Files"])
    window.defaults_button.click()
    assert chooses.texts == ["Restore the default values on this page?"] * 2 and window.current("existing_sheets") == "make_again"
    assert window.current("timeline_flow") == "column_by_column"


@pytest.mark.english_words
def test_a_profile_that_cannot_be_written_keeps_the_window_open(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # OR-4: a full or read-only disk may not swallow the person's work; the window stays so they can try again
    answers = Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    window = settings_window(qtbot, shown=True)

    def refuse(profile: object) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(settingswindow, "save_profile", refuse)
    window.field_changed("margin", 17)
    window.ok_button.click()
    assert window.isVisible() and window.current("margin") == 17
    assert any("could not be saved" in said for said in answers.shown)


def test_the_window_keeps_its_place_and_a_settings_file_with_problems_is_never_written_for_it(qtbot: QtBot,
                                                                                            monkeypatch: pytest.MonkeyPatch) -> None:
    # D-017: a window opens where it was left; a file this program could not read in full is not written over for that alone
    settings = load_settings()
    window = settings_window(qtbot, settings=settings, shown=True)
    window.resize(QSize(1300, 800))
    window.cancel_button.click()
    kept = load_settings().window_places.get(settingswindow.PLACE)
    assert kept  # written at once
    restored: list[bytes] = []

    def restore(self: SettingsWindow, geometry: QByteArray) -> bool:
        restored.append(bytes(geometry.data()))
        return True

    monkeypatch.setattr(SettingsWindow, "restoreGeometry", restore)
    settings_window(qtbot, settings=load_settings(), shown=True)  # the test screen is smaller than the window, so Qt would shrink it
    assert restored == [QByteArray.fromBase64(kept.encode()).data()]
    monkeypatch.undo()
    written: list[Settings] = []
    monkeypatch.setattr(settingswindow, "save_settings", written.append)
    troubled = load_settings()
    troubled.problems.append("Settings: something had an unusable value; it is back at its default")
    third = settings_window(qtbot, settings=troubled, shown=True)
    third.cancel_button.click()
    assert troubled.window_places.get(settingswindow.PLACE) and written == []


# --- the drawing pane ---------------------------------------------------------------------------------------------------------------


def triangle_points_right(strip: QWidget) -> bool:
    """Whether the strip's triangle points right: its broad side, with the most drawn pixels, is then at the left of its tab."""
    assert isinstance(strip, settingswindow.PaneStrip)
    image = strip.grab().toImage()
    tab = strip.tab()
    background = image.pixel(tab.left() + 1, tab.top() + 1)

    def drawn(x: int) -> int:
        return sum(1 for y in range(tab.top(), tab.bottom() + 1) if image.pixel(x, y) != background)

    columns = [x for x in range(tab.left(), tab.right() + 1) if drawn(x)]
    assert columns, "no triangle drawn"
    return drawn(columns[0]) > drawn(columns[-1])


def test_the_pane_starts_open_closes_by_its_button_and_the_strip_opens_it_again(qtbot: QtBot) -> None:
    # D-029: behind the (i); a strip in the window's margin opens and closes it; open or closed is kept. Since 3.1.156 (the owner,
    # as Chrono IP Scanner) the strip stays while the pane is open, right of it, its triangle pointing left; closed it points right
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    assert window.info_button.isChecked() and window.strip.isVisible() and not triangle_points_right(window.strip)
    assert window.strip.mapTo(window, QPoint(0, 0)).x() >= window.pane.mapTo(window, QPoint(window.pane.width(), 0)).x()
    page_width = window.profile_stack.width()
    window.info_button.click()
    assert not window.pane.isVisible() and window.strip.isVisible() and not window.info_button.isChecked()
    assert triangle_points_right(window.strip)
    qtbot.waitUntil(lambda: window.profile_stack.width() > page_width)  # the page takes the room of the pane
    window.ok_button.click()
    assert load_settings().sketch_open is False
    again = settings_window(qtbot, settings=load_settings(), shown=True)
    assert not again.pane.isVisible() and again.strip.isVisible()
    again.strip.clicked.emit()
    assert again.pane.isVisible() and again.info_button.isChecked() and again.strip.isVisible()
    again.strip.clicked.emit()  # a click on the open pane's strip closes it
    assert not again.pane.isVisible() and not again.info_button.isChecked() and again.strip.isVisible()


@pytest.mark.parametrize("scale", [100, 150])
def test_the_strip_s_tab_is_scrollbar_handle_10_wide_with_1_free_on_each_side_scaled(qtbot: QtBot, scale: int) -> None:
    # 3.1.157, the owner: clearly seen on the window in Dark and Light, filling the margin, the same with the pane open and closed
    from chrono_thumbnails.ui.programscale import program_scale, set_program_scale
    from chrono_thumbnails.ui.themes import DARK, LIGHT, set_theme_in_use, theme_in_use

    was_scale, was_theme = program_scale(), theme_in_use()
    try:
        set_program_scale(scale)
        window = settings_window(qtbot, shown=True)
        qtbot.waitUntil(lambda: window.pane.isVisible())
        strip = window.strip
        assert isinstance(strip, settingswindow.PaneStrip)
        for theme in (DARK, LIGHT):
            set_theme_in_use(theme)
            for _round in range(2):  # open, then closed
                image = strip.grab().toImage()
                row = strip.tab().center().y()
                inset = round(1 * scale / 100)  # the same on both sides: 10 + 1 + 1 at 100 %, 14 + 2 + 2 at 150 %
                wide = strip.width() - 2 * inset
                assert strip.width() == round(12 * scale / 100) and (scale != 100 or wide == 10)
                filled = [x for x in range(strip.width()) if image.pixelColor(x, strip.tab().top() + 1).name() == theme.scrollbar_handle.lower()]
                assert filled == list(range(inset, inset + wide)), (theme.name, filled)
                assert image.pixelColor(strip.width() // 2, row).name() != theme.scrollbar_handle.lower()  # the triangle in its middle
                window.info_button.click()
    finally:
        set_theme_in_use(was_theme)
        set_program_scale(was_scale)


def test_the_strip_answers_a_click_on_its_tab_and_nothing_else(qtbot: QtBot) -> None:
    # 3.1.156, the owner: clicked only, never dragged; the pointer over it is the normal one, a hand over the tab
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    strip = window.strip
    assert isinstance(strip, settingswindow.PaneStrip)
    tab = strip.tab().center()
    beside = QPoint(tab.x(), max(0, strip.tab().top() - 20))
    qtbot.mousePress(strip, Qt.MouseButton.LeftButton, pos=beside)
    qtbot.mouseMove(strip, QPoint(beside.x() - 200, beside.y()))
    qtbot.mouseRelease(strip, Qt.MouseButton.LeftButton, pos=QPoint(beside.x() - 200, beside.y()))
    assert window.pane.isVisible()  # a drag beside the tab does nothing
    qtbot.mouseMove(strip, beside)
    assert strip.cursor().shape() == Qt.CursorShape.ArrowCursor
    qtbot.mouseMove(strip, tab)
    assert strip.cursor().shape() == Qt.CursorShape.PointingHandCursor
    qtbot.mouseClick(strip, Qt.MouseButton.LeftButton, pos=tab)
    assert not window.pane.isVisible()
    qtbot.mouseClick(strip, Qt.MouseButton.LeftButton, pos=tab)
    assert window.pane.isVisible()


def test_the_pane_dragged_past_its_least_width_closes_and_its_width_is_kept(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    wide_screen(monkeypatch)  # 2.0.105: on the 800 pixel test screen the window cannot get wider than the screen
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    total = sum(window.splitter.sizes())
    window.splitter.setSizes([total - LEAST_WIDTH - 40, LEAST_WIDTH + 40])
    window.splitter.splitterMoved.emit(total - LEAST_WIDTH - 40, 1)
    assert window.settings.sketch_width == window.splitter.sizes()[1] >= LEAST_WIDTH
    window.splitter.setSizes([total, 0])  # what Qt does when the handle is dragged past the least width of a collapsible pane
    window.splitter.splitterMoved.emit(total, 1)
    assert window.pane.isVisible() and window.splitter.sizes()[1] == 0  # 2.0.109: folded, not closed, while the mouse is held
    window.splitter.setSizes([total - LEAST_WIDTH - 20, LEAST_WIDTH + 20])  # the mouse goes back to the left, still held
    window.splitter.splitterMoved.emit(total - LEAST_WIDTH - 20, 1)
    assert window.pane.isVisible() and window.splitter.sizes()[1] >= LEAST_WIDTH and window.strip.isVisible()
    window.splitter.setSizes([total, 0])
    window.splitter.splitterMoved.emit(total, 1)
    window.splitter.let_go.emit()  # let go at nothing: closed, with its strip
    assert not window.pane.isVisible() and window.strip.isVisible() and window.settings.sketch_open is False


def test_the_pane_stands_on_the_profile_pages_only(qtbot: QtBot) -> None:
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    window.sidebar.setCurrentItem(window.items["Program"])
    assert not window.pane.isVisible() and not window.info_button.isVisible()


def numbered_places(window: SettingsWindow) -> list[tuple[int, int]]:
    """The places of the tiles, as (left, top), in the order of the numbers the drawing gives them."""
    plan = window.pane.sketch.plan
    assert plan is not None
    sheet = plan.sheets[0]
    places = sheet.layout.places()
    return [(places[place].left, places[place].top) for place in sheet.order]


def test_the_drawing_numbers_the_tiles_row_by_row_or_column_by_column(qtbot: QtBot) -> None:
    # D-029, D-024: the numbers follow the order the frames fill the tiles
    window = settings_window(qtbot, shown=True)
    for key, value in (("grid_mode", "simple"), ("simple_columns", 3), ("simple_rows", 2)):
        window.field_changed(key, value)
    by_rows = numbered_places(window)
    assert len(by_rows) == 6 and by_rows == sorted(by_rows, key=lambda place: (place[1], place[0]))
    window.field_changed("timeline_flow", "column_by_column")
    by_columns = numbered_places(window)
    assert by_columns == sorted(by_columns) and by_columns != by_rows
    assert window.pane.summary.text().startswith("3 x 2, ")


@pytest.mark.english_words
def test_the_drawing_is_made_for_the_sample_video_and_its_line_says_the_grid(qtbot: QtBot) -> None:
    window = settings_window(qtbot, shown=True)
    profile = window.profile
    assert profile is not None and window.pane.seconds() == 5400 and window.pane.shape.currentText() == "16:9"
    plan = window.pane.sketch.plan
    assert plan is not None and window.pane.summary.text() == plan_summary(plan)
    assert "a frame every" in window.pane.summary.text()
    window.pane.shape.setCurrentText("9:16")
    assert window.settings.sketch_shape == "9:16" and window.pane.sketch.plan is not plan
    assert sample_info(10, "9:16").stored_height == 1920


def test_the_drawing_makes_several_sheets_only_when_the_profile_asks_for_them(qtbot: QtBot) -> None:
    # D-029: Multi-Files is the profile's own choice; the drawing follows it as a run does
    window = settings_window(qtbot, shown=True)
    for key, value in (("grid_mode", "simple"), ("simple_columns", 2), ("simple_rows", 2), ("specific_step_on", True),
                       ("specific_step_seconds", 60.0), ("overflow", "grow")):
        window.field_changed(key, value)
    plan = window.pane.sketch.plan
    assert plan is not None and plan.parts == (0,) and "sheets" not in window.pane.summary.text()
    window.field_changed("overflow", "several")
    plan = window.pane.sketch.plan
    assert plan is not None and len(plan.parts) > 1 and 0 not in plan.parts
    assert window.pane.summary.text().endswith(f"{len(plan.parts)} sheets")


def test_the_drawing_shows_each_tiles_time_on_moments(qtbot: QtBot) -> None:
    window = settings_window(qtbot, shown=True)
    assert not window.pane.sketch.times
    window.sidebar.setCurrentItem(window.items["Moments"])
    assert window.pane.sketch.times


def test_the_preview_button_shows_a_sheet_without_saving(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, test_videos: VideoSamples,
                                                         tmp_path: Path) -> None:
    # D-029: [Preview] in the pane does what Preview… did: a video, then its real sheet with the settings as they stand
    save_profile(fast_profile())
    window = settings_window(qtbot, chosen="fast", shown=True)
    folder = tmp_path / "videos"
    folder.mkdir()
    video = folder / "clip.mp4"
    video.write_bytes(test_videos.plain.read_bytes())
    monkeypatch.setattr(settingswindow, "ask_open_file", file_answer(video))
    window.pane.preview_button.click()
    qtbot.waitUntil(lambda: window.last_preview is not None, timeout=10000)
    assert window.last_preview is not None
    window.last_preview.close()
    qtbot.waitUntil(lambda: window.pane.preview_button.isEnabled(), timeout=10000)
    assert sorted(path.name for path in folder.iterdir()) == ["clip.mp4"]


def test_cancel_stops_a_preview_that_is_still_being_made(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, test_videos: VideoSamples) -> None:
    # review of 2.0.100: OK, Cancel and Esc left the preview's work running after the window was gone
    save_profile(fast_profile())
    window = settings_window(qtbot, chosen="fast", shown=True)
    window.preview(test_videos.plain)
    run = window._preview
    assert run is not None
    window.cancel_button.click()
    assert run.cancelled.is_set() and not window.isVisible()
    qtbot.waitUntil(lambda: window._preview is None, timeout=10000)
    assert window.last_preview is None  # no preview window comes after the window closed


# --- the fields of the pages ----------------------------------------------------------------------------------------------------------


def test_a_click_on_a_variable_puts_it_at_the_cursor(qtbot: QtBot) -> None:
    # D-020: the header text over the whole width; the variables below it are links that put themselves where the cursor is
    register_bundled_fonts()  # as the program does at its start, whatever test ran before
    window = settings_window(qtbot)
    field = window.editors["header_template"].widget
    text = field.findChildren(QPlainTextEdit)[0]
    links = [label for label in field.findChildren(QLabel) if "<a " in label.text()][0]
    assert text.toPlainText() == DEFAULT_TEMPLATE and text.tabChangesFocus()
    typing = QFontMetrics(text.font())
    assert typing.horizontalAdvance("i") == typing.horizontalAdvance("W")  # what lines up while typing lines up on the sheet
    assert [variable for variable, _ in VARIABLES] == [part.split(">")[1].split("<")[0] for part in links.text().split("<a ")[1:]]
    cursor = text.textCursor()
    cursor.setPosition(len("File Name  : "))
    text.setTextCursor(cursor)
    links.linkActivated.emit("6")  # what a click on %fps% sends
    assert window.current("header_template") == DEFAULT_TEMPLATE.replace("File Name  : ", "File Name  : %fps%", 1)
    window.ok_button.click()
    assert load_profile("A").profile.values["header_template"] == window.current("header_template")


def group_of(widget: QWidget) -> QGroupBox:
    parent = widget.parentWidget()
    while not isinstance(parent, QGroupBox):
        assert parent is not None
        parent = parent.parentWidget()
    return parent


def test_the_header_text_box_gives_way_and_never_what_stands_below_it(qtbot: QtBot) -> None:
    # 2.0.102, the owner: it starts at 120 and grows with its lines, pushing what is below it down, while there is room; then it
    # scrolls itself; a lower window makes the box lower, never the groups below it; a taller one gives the box its room back
    window = settings_window(qtbot, shown=True)
    window.resize(window.width(), window.minimumHeight() + 150)  # the test screen is 800 high: room to make it lower later
    window.sidebar.setCurrentItem(window.items["Header"])
    scroll = window.scrolls["Header"]
    text = window.editors["header_template"].widget.findChildren(QPlainTextEdit)[0]
    below = group_of(window.editors["header_font"].widget)
    tall = below.sizeHint().height()

    def below_keeps_its_size() -> bool:
        return below.height() == tall and scroll.verticalScrollBar().maximum() == 0

    page = window.pages["Header"]
    last = max(page.findChildren(QGroupBox), key=lambda group: group.geometry().bottom())

    def the_box_fills_the_page() -> bool:  # no room is left below the last group: the box has all the room there is
        return text.verticalScrollBar().maximum() > 0 and last.geometry().bottom() == page.height() - 1

    qtbot.waitUntil(lambda: text.height() == 120)
    assert text.verticalScrollBar().maximum() == 0 and below_keeps_its_size()
    start = below.y()
    text.setPlainText("\n".join(f"line {number}" for number in range(3)))  # fits in 120
    qtbot.waitUntil(lambda: text.height() == 120)
    text.setPlainText("\n".join(f"line {number}" for number in range(9)))  # more than 120 holds
    qtbot.waitUntil(lambda: text.height() > 120 and below.y() > start)
    assert text.verticalScrollBar().maximum() == 0 and below_keeps_its_size()
    text.setPlainText("\n".join(f"line {number}" for number in range(60)))  # more than the page holds: the box scrolls itself
    qtbot.waitUntil(the_box_fills_the_page)
    assert below_keeps_its_size()
    high = text.height()
    window.resize(window.width(), window.minimumHeight())  # a lower window: the box gives way, by exactly the height taken away
    qtbot.waitUntil(lambda: text.height() == high - 150 and the_box_fills_the_page())
    assert below_keeps_its_size()
    window.resize(window.width(), window.minimumHeight() + 150)  # a taller one: the box takes its room back
    qtbot.waitUntil(lambda: text.height() == high and the_box_fills_the_page())
    assert below_keeps_its_size()
    text.setPlainText("one line")
    qtbot.waitUntil(lambda: text.height() == 120 and text.verticalScrollBar().maximum() == 0)


def test_each_mosaic_box_is_16_by_9(qtbot: QtBot) -> None:
    # 2.0.102, the owner: the Construction Set and the three slots keep their width and are 9/16 of it high
    window = settings_window(qtbot, shown=True)
    window.field_changed("grid_mode", "special")
    boxes = [window.editors[key].widget for key in ("special_layout", "special_slot_1", "special_slot_2", "special_slot_3")]
    qtbot.waitUntil(lambda: all(box.height() == round(box.width() * 9 / 16) for box in boxes))


@pytest.mark.english_words
def test_the_mosaic_shows_the_preset_and_the_own_sets(qtbot: QtBot) -> None:
    # D-023: the preset's number with its picture, a box of several lines for the Construction Set and each slot
    window = settings_window(qtbot)
    window.field_changed("grid_mode", "special")
    preset = window.editors["special_preset"].widget
    spin = preset.findChildren(QSpinBox)[0]
    picture = preset.findChildren(QLabel)[0]
    assert picture.text() == layout_picture(PRESETS[0])
    spin.setValue(29)
    assert picture.text() == layout_picture(PRESETS[28]) and window.current("special_preset") == 29
    spin.setValue(99)
    assert picture.text() == "No preset 99"
    window.field_changed("special_use", "construction_set")
    box = window.editors["special_layout"].widget
    assert isinstance(box, QPlainTextEdit) and box.isEnabled()
    box.setPlainText("AA#\nAA#")
    assert window.current("special_layout") == "AA#\nAA#"


def test_export_writes_the_profile_as_shown_and_import_adds_it_under_a_new_name(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch,
                                                                                tmp_path: Path) -> None:
    # D-027: Export takes the values on screen; Import of a name that exists asks for another name
    Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    window = settings_window(qtbot)
    window.field_changed("margin", 17)
    monkeypatch.setattr(settingswindow, "ask_save_file", file_answer(tmp_path / "exported"))
    window.export_action.trigger()
    written = json.loads((tmp_path / "exported.json").read_text(encoding="utf-8"))
    assert written["name"] == "A" and written["values"]["margin"] == 17
    monkeypatch.setattr(settingswindow, "ask_open_file", file_answer(tmp_path / "exported.json"))
    typed(monkeypatch, "B")
    window.import_action.trigger()
    assert list_profiles() == ["A", "B"] and window.names.currentText() == "B"
    assert load_profile("B").profile.whole("margin") == 17
    assert load_profile("A").profile.whole("margin") == BY_KEY["margin"].default  # A is kept by OK or Apply only


@pytest.mark.english_words
def test_a_file_that_is_no_profile_is_not_imported(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    # OR-4: it fails alone with a clear message
    answers = Answers(monkeypatch, CMessageBox.StandardButton.Yes)
    window = settings_window(qtbot)
    bad = tmp_path / "notes.json"
    bad.write_text("[1, 2, 3]", encoding="utf-8")
    monkeypatch.setattr(settingswindow, "ask_open_file", file_answer(bad))
    window.import_action.trigger()
    assert answers.shown == [f"{bad} could not be imported: the file is no profile: it holds no profile values."]
    assert list_profiles() == ["A"] and not file_of("notes").exists()


# --- the main window ------------------------------------------------------------------------------------------------------------------


@pytest.mark.english_words
def test_the_main_window_has_one_settings_button_under_clear_all_and_ctrl_s(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-029: the left column is gone; F2 and F3 went with it
    main = MainWindow()
    qtbot.addWidget(main)
    main.show()
    qtbot.waitExposed(main)
    assert not [button for button in main.findChildren(QPushButton) if button.text() in ("Profiles", "Environment")]
    button = main.settings_button
    assert button.text() == "Settings" and button.isVisible()
    gap = button.y() - (main.clear_button.y() + main.clear_button.height())
    assert gap > 0 and abs(button.x() - main.clear_button.x()) <= 2
    keys = {shortcut.key().toString(): shortcut for shortcut in main.findChildren(QShortcut)}
    assert "Ctrl+S" in keys and "F2" not in keys and "F3" not in keys
    opened: list[str] = []

    def record(window: SettingsWindow) -> int:
        opened.append(window.windowTitle())
        return 0

    monkeypatch.setattr(SettingsWindow, "exec", record)
    keys["Ctrl+S"].activated.emit()
    assert opened == ["Chrono Thumbnails - Settings"]  # APPLICATION-REQUIREMENTS 1.1 (D-037)


def test_the_cogwheel_beside_the_profile_opens_the_settings_window(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.115, the owner: a cogwheel just right of the profile does what the Settings button does
    main = MainWindow()
    qtbot.addWidget(main)
    main.show()
    qtbot.waitExposed(main)
    cogwheel = main.cogwheel_button
    profile = main.profile_box
    assert cogwheel.isVisible() and cogwheel.isFlat() and not cogwheel.icon().isNull()
    assert 0 <= cogwheel.x() - (profile.x() + profile.width()) <= 12 and cogwheel.height() == profile.sizeHint().height()
    assert cogwheel.toolTip() == main.settings_button.toolTip()
    opened: list[SettingsWindow] = []

    def record(window: SettingsWindow) -> int:
        opened.append(window)
        return 0

    monkeypatch.setattr(SettingsWindow, "exec", record)
    qtbot.mouseClick(cogwheel, Qt.MouseButton.LeftButton)
    assert len(opened) == 1  # the Settings window opened, once, known by what it is in every language (D-034)


def test_settings_and_ctrl_s_open_on_general_and_the_cogwheel_on_layout(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-030, the owner: the Settings button opens the program's own settings, the cogwheel the profile's
    main = MainWindow()
    qtbot.addWidget(main)
    opened: list[str] = []

    def record(window: SettingsWindow) -> int:
        opened.append(window.page())
        return 0

    monkeypatch.setattr(SettingsWindow, "exec", record)
    main.settings_button.click()
    keys = {shortcut.key().toString(): shortcut for shortcut in main.findChildren(QShortcut)}
    keys["Ctrl+S"].activated.emit()
    main.cogwheel_button.click()
    assert opened == [GENERAL, GENERAL, LAYOUT]


@pytest.mark.english_words
def test_general_shows_theme_as_three_round_buttons_with_the_choice_kept(qtbot: QtBot) -> None:
    # D-033: Language stands first on General, above Theme
    # D-030: Theme, the field that was Colours on Program, keeps its key and values, so a choice made before stays
    assert BY_KEY["colour_scheme"].tab == GENERAL and BY_KEY["colour_scheme"].program
    settings = load_settings()
    settings.program.set("colour_scheme", "dark")
    save_settings(settings)
    window = settings_window(qtbot, settings=load_settings(), shown=True)
    window.sidebar.setCurrentItem(window.items[GENERAL])
    page = window.pages[GENERAL]
    assert [box.title() for box in page.findChildren(QGroupBox)] == ["Language", "Theme", "UI scaling", "Check for updates", "Factory reset"]
    buttons = page.findChildren(QRadioButton)
    assert [button.text() for button in buttons] == ["Light", "Dark", "Follow the system"]
    assert [button.isChecked() for button in buttons] == [False, True, False]
    assert all(button.isVisible() for button in buttons)
    assert not [spec for spec in FIELDS if spec.tab == "Program" and spec.key == "colour_scheme"]


def test_the_cogwheel_is_off_and_grey_during_a_run(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.115, the owner: off during a run, as the Settings button
    main = MainWindow()
    qtbot.addWidget(main)
    size = main.cogwheel_button.iconSize()
    on = main.cogwheel_button.icon().pixmap(size).toImage()
    monkeypatch.setattr(main, "running", lambda: True)
    main.update_buttons()
    assert not main.cogwheel_button.isEnabled() and not main.settings_button.isEnabled()
    assert main.cogwheel_button.icon().pixmap(size).toImage() != on  # drawn again in the greyed text colour


# --- 2.0.103 ----------------------------------------------------------------------------------------------------------------------


@pytest.mark.english_words
def test_the_previews_progress_and_failure_stand_in_the_pane_not_beside_the_buttons(qtbot: QtBot) -> None:
    # 2.0.103, the owner
    window = settings_window(qtbot, shown=True)
    window.preview_progress("video.mp4", 6, 20)
    assert window.pane.progress.text() == "Frame 6 of 20…" and window.message.text() == ""
    window.preview_ready("video.mp4", None, "the file cannot be read")
    assert window.pane.progress.text() == "The preview could not be made: the file cannot be read" and window.message.text() == ""


def test_enter_never_presses_ok_and_no_button_is_the_default(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 5.3 rules 4 and 5: OK is not the default button and Restore Defaults never is (D-037)
    window = settings_window(qtbot, shown=True)
    pressed: list[str] = []
    for button in window.findChildren(QPushButton):
        button.pressed.connect(lambda button=button: pressed.append(button.objectName() or "a button"))
    assert not [button for button in window.findChildren(QPushButton) if button.isDefault()]
    for button in (window.defaults_button, window.cancel_button, window.ok_button):
        button.setFocus()
        qtbot.keyClick(button, Qt.Key.Key_Return)
    window.sidebar.setFocus()
    qtbot.keyClick(window.sidebar, Qt.Key.Key_Enter)
    assert pressed == [] and window.isVisible()


@pytest.mark.english_words
def test_cancel_with_unsaved_changes_asks_discard_save_or_cancel(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # APPLICATION-REQUIREMENTS 5.3 rule 7: Discard at the left, Save and Cancel at the right; Cancel keeps the window and its changes,
    # Save does what OK does; Esc and the window's cross ask as Cancel does (D-037)
    window = settings_window(qtbot, shown=True)
    window.field_changed("margin", 31)
    chooses = Chooses(monkeypatch, "cancel")
    window.cancel_button.click()
    qtbot.keyClick(window, Qt.Key.Key_Escape)
    window.close()
    assert chooses.asked == ["Unsaved changes"] * 3 and chooses.texts[0] == "Save the changes you made in Settings?"
    assert chooses.buttons[0] == (["Discard"], ["Save", "Cancel"], "")
    assert window.isVisible() and window.current("margin") == 31
    Chooses(monkeypatch, "save")
    window.cancel_button.click()
    assert not window.isVisible() and load_profile("A").profile.whole("margin") == 31


def test_cancel_without_changes_closes_at_once(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 5.3 row 4: no question when nothing changed (an unanswered question fails the test, D-037)
    window = settings_window(qtbot, shown=True)
    window.field_changed("margin", 31)
    window.apply_button.click()
    window.cancel_button.click()
    assert not window.isVisible()


def test_the_settings_window_has_minimize_maximize_and_close(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 2.2: the Settings window is a window, never a dialog box (D-037)
    flags = settings_window(qtbot).windowFlags()
    for hint in (Qt.WindowType.WindowMinimizeButtonHint, Qt.WindowType.WindowMaximizeButtonHint, Qt.WindowType.WindowCloseButtonHint):
        assert flags & hint


def test_a_page_scrolls_sideways_only_when_its_widest_visible_line_does_not_fit(qtbot: QtBot) -> None:
    # 2.0.103, the owner: the same rule as the vertical scroll bar; the hidden types of the Layout page ask for no width
    window = settings_window(qtbot, shown=True)
    window.resize(window.minimumSize())
    for page in PROFILE_PAGES:
        window.sidebar.setCurrentItem(window.items[page])
        scroll, shown = window.scrolls[page], window.pages[page]
        widest = max(group.minimumSizeHint().width() for group in shown.findChildren(QGroupBox) if group.isVisibleTo(shown))

        def follows_the_room() -> bool:
            return (shown.minimumSizeHint().width() == widest
                    and scroll.horizontalScrollBar().maximum() == max(0, widest - scroll.viewport().width()))

        qtbot.waitUntil(follows_the_room)
    automatic = window.matrix_boxes["automatic"]
    window.field_changed("grid_mode", "automatic")
    qtbot.waitUntil(lambda: window.matrix_stack.minimumSizeHint().width() == automatic.minimumSizeHint().width())


# --- 2.0.105 ----------------------------------------------------------------------------------------------------------------------


def wider_than_the_least_inside(qtbot: QtBot, window: SettingsWindow) -> None:
    """The page 100 wider than its least, so the window without the pane stays above the least width of the inside (3.0.136) and
    the pane alone decides how far it narrows."""
    qtbot.waitUntil(lambda: window.pane.isVisible())
    open_width = window.width()
    window.info_button.click()  # the window narrows one turn later: until then its least width is still the one with the pane
    qtbot.waitUntil(lambda: window.width() < open_width and window.width() == window.minimumWidth())
    window.resize(window.width() + 100, window.height())
    window.info_button.click()
    qtbot.waitUntil(lambda: window.pane.isVisible() and window.width() > window.minimumWidth() + 90)


def test_opening_the_pane_widens_the_window_by_its_width_and_closing_narrows_it_by_that_again(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.134, the owner: opening the pane widens the window by the width the pane takes, closing it narrows the window by that
    # width; the page keeps its width either way, also after the window or the pane was made wider while it was open
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    wider_than_the_least_inside(qtbot, window)
    page, wide = window.profile_stack.width(), window.width()
    taken = window.splitter.handleWidth() + window.pane.width()
    window.info_button.click()
    assert not window.pane.isVisible()
    qtbot.waitUntil(lambda: window.width() == wide - taken and window.profile_stack.width() == page)
    narrow = window.width()
    window.info_button.click()
    assert window.pane.isVisible() and window.width() == narrow + window.splitter.handleWidth() + window.pane_width()
    qtbot.waitUntil(lambda: (window.profile_stack.width(), window.pane.width()) == (page, window.pane_width()))
    window.resize(window.width() + 300, window.height())  # the extra width goes to the open pane
    qtbot.waitUntil(lambda: window.pane.width() == window.pane_width() + 300)
    window.info_button.click()
    qtbot.waitUntil(lambda: window.width() == narrow and window.profile_stack.width() == page)
    window.strip.clicked.emit()  # the strip opens it as the button does
    assert window.width() == narrow + window.splitter.handleWidth() + window.pane_width()


def test_on_a_screen_without_room_the_window_grows_by_what_fits_and_gives_back_only_that(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.134, the owner: the window stays on its screen; it grows by what fits, and closing the pane gives back only what it grew
    room = 1400

    def screen_of(window: QWidget) -> int:
        return room

    monkeypatch.setattr(settingswindow, "available_width", screen_of)
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    open_width = window.width()
    window.info_button.click()  # narrowed by the pane one turn later
    qtbot.waitUntil(lambda: window.width() < open_width and window.width() < window.minimumWidth() + 1)
    window.resize(room - window.frame_size().width() - 100, window.height())  # 100 pixels from the edge of the screen
    qtbot.waitUntil(lambda: window.width() == room - window.frame_size().width() - 100)
    before, page = window.width(), window.profile_stack.width()
    window.info_button.click()
    assert window.width() == before + 100 < before + window.splitter.handleWidth() + window.pane_width()  # what fits
    window.info_button.click()
    qtbot.waitUntil(lambda: window.width() == before and window.profile_stack.width() == page)  # only what it grew


def test_the_handle_shares_the_window_s_width_and_the_window_s_edge_widens_the_pane_or_the_page(qtbot: QtBot,
                                                                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.1.156, the owner: the handle between the page and the pane never changes the window's width; a wider window gives the extra
    # width to the open pane, and to the page while the pane is closed
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    first = window.pane.width()
    window.resize(window.width() + 200, window.height())
    qtbot.waitUntil(lambda: window.pane.width() == first + 200)
    wide, page, pane = window.width(), window.profile_stack.width(), window.pane.width()
    handle = window.splitter.handle(1)
    middle = QPoint(handle.width() // 2, handle.height() // 2)
    qtbot.mousePress(handle, Qt.MouseButton.LeftButton, pos=middle)
    qtbot.mouseMove(handle, QPoint(middle.x() + 100, middle.y()))
    qtbot.mouseRelease(handle, Qt.MouseButton.LeftButton, pos=QPoint(middle.x() + 100, middle.y()))
    qtbot.waitUntil(lambda: window.profile_stack.width() == page + 100)
    assert (window.width(), window.pane.width()) == (wide, pane - 100)  # the page took from the pane; the window kept its width
    page, pane = window.profile_stack.width(), window.pane.width()
    window.resize(window.width() + 50, window.height())
    qtbot.waitUntil(lambda: window.pane.width() == pane + 50)
    assert window.profile_stack.width() == page
    window.info_button.click()
    qtbot.waitUntil(lambda: not window.pane.isVisible() and window.width() < wide)
    page = window.profile_stack.width()
    window.resize(window.width() + 50, window.height())
    qtbot.waitUntil(lambda: window.profile_stack.width() == page + 50)


def test_a_page_without_the_pane_narrows_the_window_by_it_and_a_profile_page_widens_it_again(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.135, the owner: the pane gone for whatever reason, a switch to General, Files, Extra files or Program included, narrows
    # the window by the width it took; back on a profile page it widens the window by it again, the page keeping its width
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    wider_than_the_least_inside(qtbot, window)
    page, wide = window.profile_stack.width(), window.width()
    taken = window.splitter.handleWidth() + window.pane.width()
    for shared in SHARED_PAGES:
        window.sidebar.setCurrentItem(window.items[shared])
        qtbot.waitUntil(lambda: window.width() == wide - taken)
        window.sidebar.setCurrentItem(window.items[PROFILE_PAGES[0]])
        qtbot.waitUntil(lambda: window.pane.isVisible() and window.profile_stack.width() == page)
        wide = window.width()
        taken = window.splitter.handleWidth() + window.pane.width()
        assert wide == page + (wide - window.splitter.width()) + taken


def test_the_window_keeps_its_size_without_the_pane_and_opens_right_on_every_page(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.135, the owner: kept on General with the pane open, it opens there as narrow as it was; on Layout the pane widens it
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    window.sidebar.setCurrentItem(window.items[GENERAL])
    qtbot.waitUntil(lambda: not window.pane.isVisible() and window.width() == window.minimumWidth())
    narrow = window.width()
    window.ok_button.click()
    assert load_settings().window_places[settingswindow.PANE_PLACE] == "0"
    again = SettingsWindow("A", load_settings(), None, GENERAL)
    qtbot.addWidget(again)
    again.show()
    qtbot.waitExposed(again)
    qtbot.wait(20)
    assert again.width() == narrow and again.settings.sketch_open
    again.sidebar.setCurrentItem(again.items[PROFILE_PAGES[0]])
    qtbot.waitUntil(lambda: again.pane.isVisible() and again.width() == narrow + again.splitter.handleWidth() + again.pane_width())


def test_a_size_kept_by_an_earlier_version_is_read_once_as_holding_the_open_pane(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.135, the owner: up to 3.0.134 the kept size held the open pane on every page; read once by that rule, nobody's window
    # jumps. (A reopened size itself cannot be measured here: Qt restores a window no wider than the 800 pixel test screen.)
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    window.resize(window.width() + 400, window.height())  # the pane takes the extra width
    qtbot.waitUntil(lambda: window.pane.width() > window.pane_width() + 300)
    taken = window.splitter.handleWidth() + window.pane.width()
    window.ok_button.click()
    settings = load_settings()
    assert settings.window_places[settingswindow.PANE_PLACE] == str(taken)  # what this version keeps
    again = SettingsWindow("A", settings, None, GENERAL)
    qtbot.addWidget(again)
    assert again._kept_pane_width() == taken
    del settings.window_places[settingswindow.PANE_PLACE]  # as 3.0.134 left it: the open pane at its kept width
    assert again._kept_pane_width() == again.splitter.handleWidth() + again.pane_width()
    settings.sketch_open = False
    assert again._kept_pane_width() == 0


def test_a_maximized_window_keeps_the_pane_width_of_its_normal_size(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.135, reviewer: maximized, the pane does not change the normal size, so the width kept for the pane is the normal size's,
    # or the window came back narrower by the pane at each start. (The test screen cannot maximize: the state stands in for it.)
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    window.resize(window.width() + 10, window.height())
    qtbot.waitUntil(lambda: window._normal_given == window.splitter.handleWidth() + window.pane.width())
    given = window._normal_given

    def maximized() -> bool:
        return True

    monkeypatch.setattr(window, "isMaximized", maximized)
    window.info_button.click()  # closed while maximized: the normal size still holds the pane
    window.ok_button.click()
    assert load_settings().window_places[settingswindow.PANE_PLACE] == str(given)


def test_a_window_kept_maximized_opens_without_the_pane_taken_off_its_size(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.135, reviewer: maximized, the window keeps the size of its screen; the pane's width is never taken off it
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    window.ok_button.click()
    settings = load_settings()
    settings.window_places[settingswindow.PANE_PLACE] = "300"
    again = SettingsWindow("A", settings, None, GENERAL)
    qtbot.addWidget(again)

    def maximized() -> bool:
        return True

    monkeypatch.setattr(again, "isMaximized", maximized)
    sizes: list[tuple[object, ...]] = []

    def resized(*size: object) -> None:
        sizes.append(size)

    monkeypatch.setattr(again, "resize", resized)
    again.show()
    qtbot.waitExposed(again)
    assert sizes == []


def test_opened_on_a_smaller_screen_the_pane_gives_back_only_what_the_window_grew(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 3.0.135, reviewer: restored with the pane on a screen too narrow for both, closing the pane gave back the whole pane
    narrow_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    qtbot.waitUntil(lambda: window.pane.isVisible())
    window.ok_button.click()
    settings = load_settings()
    settings.window_places[settingswindow.PANE_PLACE] = "0"  # kept without the pane: opening adds it, more than the screen has
    again = settings_window(qtbot, settings=settings, shown=True)
    qtbot.waitUntil(lambda: again.pane.isVisible())
    short = again._pane_short
    assert short > 0
    taken = again.splitter.handleWidth() + again.pane.width()
    wide = again.width()
    again.info_button.click()
    qtbot.wait(20)  # the narrowing comes one turn later
    assert again.width() == wide - max(0, taken - short)  # on this screen it could grow by nothing, so it gives nothing back


def test_extra_width_goes_to_the_open_pane_else_to_the_page(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.105, the owner: a wider window gives all its extra width to the open pane, or to the page when the pane is closed; a
    # narrower one takes from the pane first, down to its least width, then from the page, down to PAGE_WIDTH
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    least = window.width()
    window.resize(least + 200, window.height())
    qtbot.waitUntil(lambda: (window.profile_stack.width(), window.pane.width()) == (PAGE_WIDTH, LEAST_WIDTH + 200))
    window.splitter.setSizes([PAGE_WIDTH + 100, LEAST_WIDTH + 100])  # the handle moved by hand: the page 100 wider
    window.resize(least + 150, window.height())
    qtbot.waitUntil(lambda: (window.profile_stack.width(), window.pane.width()) == (PAGE_WIDTH + 100, LEAST_WIDTH + 50))
    window.resize(least + 50, window.height())
    qtbot.waitUntil(lambda: (window.profile_stack.width(), window.pane.width()) == (PAGE_WIDTH + 50, LEAST_WIDTH))
    window.info_button.click()
    window.resize(window.width() + 150, window.height())
    qtbot.waitUntil(lambda: window.profile_stack.width() == window.splitter.width())


def test_on_a_screen_too_narrow_the_window_is_as_wide_as_the_screen_and_the_page_scrolls(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.105, the owner (Q209): a screen 800 pixels wide, less than the 1150 the window needs with the pane open
    narrow_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    room = window.screen().availableGeometry().width() - window.frame_size().width()
    qtbot.waitUntil(lambda: window.pane.isVisible() and window.width() == room)
    assert window.profile_stack.width() < PAGE_WIDTH and window.pane.width() == LEAST_WIDTH
    window.sidebar.setCurrentItem(window.items["Moments"])
    scroll = window.scrolls["Moments"]
    qtbot.waitUntil(lambda: scroll.horizontalScrollBar().maximum() > 0)
    assert window.cancel_button.mapTo(window, QPoint(window.cancel_button.width(), 0)).x() <= window.width()



def test_back_on_a_profile_page_the_window_stays_on_its_screen(qtbot: QtBot) -> None:
    # 2.0.105, review: from a shared page to a profile page with the pane open the window may grow; it moves back onto the screen
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items["Program"])
    screen = window.screen().availableGeometry()
    window.move(screen.right() - window.frameGeometry().width() // 2, window.y())  # half off the right edge
    qtbot.waitUntil(lambda: window.frameGeometry().right() > screen.right())
    window.sidebar.setCurrentItem(window.items["Layout"])
    qtbot.waitUntil(lambda: window.frameGeometry().right() <= screen.right())


def test_every_page_fits_in_the_least_page_place_and_the_header_variables_wrap(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.108 and 2.0.109, the owner: at a page place of 500 no page scrolls sideways; the variables wrap, and the group below keeps its height
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    window.resize(1, window.height())
    for page in PROFILE_PAGES:
        window.sidebar.setCurrentItem(window.items[page])
        scroll = window.scrolls[page]
        qtbot.waitUntil(lambda: window.profile_stack.width() == PAGE_WIDTH and window.pages[page].isVisible())
        assert window.pages[page].minimumSizeHint().width() <= scroll.viewport().width()  # a vertical scroll bar included
        qtbot.waitUntil(lambda: scroll.horizontalScrollBar().maximum() == 0)  # once the scroll area has caught up
    variables = [label for label in window.editors["header_template"].widget.findChildren(QLabel) if label.wordWrap()][0]
    assert variables.height() > 2 * variables.fontMetrics().lineSpacing()  # more than one line at this width
    below = group_of(window.editors["header_font"].widget)
    assert below.height() == below.sizeHint().height()


def test_the_mosaic_names_stand_above_their_boxes_and_a_colour_button_is_60_wide(qtbot: QtBot) -> None:
    # 2.0.109, the owner's picture: Construction Set above its box, Slot 1 to 3 each above their own, side by side
    window = settings_window(qtbot, shown=True)
    window.field_changed("grid_mode", "special")
    page = window.pages["Layout"]
    for key in ("special_layout", "special_slot_1", "special_slot_2", "special_slot_3"):
        editor = window.editors[key]
        assert editor.label is not None
        label, box = editor.label, editor.widget
        qtbot.waitUntil(lambda: box.isVisible())
        assert label.mapTo(page, QPoint(0, 0)).x() == box.mapTo(page, QPoint(0, 0)).x()
        assert label.mapTo(page, QPoint(0, label.height())).y() <= box.mapTo(page, QPoint(0, 0)).y()
    slots = [window.editors[f"special_slot_{number}"].widget.mapTo(page, QPoint(0, 0)) for number in (1, 2, 3)]
    assert slots[0].y() == slots[1].y() == slots[2].y() and slots[0].x() < slots[1].x() < slots[2].x()
    assert window.editors["header_colour"].widget.width() == 60


def test_the_header_variables_stand_at_the_top_and_are_as_high_as_their_lines(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.110, the owner: they stood centred in an area as high as their lines at the narrowest width, which made the block too tall
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    window.resize(1147, 860)
    window.sidebar.setCurrentItem(window.items["Header"])
    variables = [label for label in window.editors["header_template"].widget.findChildren(QLabel) if label.wordWrap()][0]
    lines = QLabel.heightForWidth(variables, 409)  # the width of the owner's screenshot: four lines
    qtbot.waitUntil(lambda: variables.width() >= 400 and variables.height() == QLabel.heightForWidth(variables, variables.width()))
    assert variables.alignment() & Qt.AlignmentFlag.AlignTop and variables.height() <= lines + 1
    block = group_of(window.editors["header_template"].widget)
    text = window.editors["header_template"].widget.findChildren(QPlainTextEdit)[0]
    assert block.height() == block.sizeHint().height() < text.height() + variables.height() + 60  # only title, gaps, margins



def test_a_list_is_as_wide_as_its_choice_and_opened_shows_every_entry(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.111, the owner: a list is as wide as the choice it shows, not its longest entry, so Moments fits at 500 without a sideways scroll bar
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    window.resize(1, window.height())
    window.sidebar.setCurrentItem(window.items["Moments"])
    combo = window.editors["overflow"].widget
    assert isinstance(combo, QComboBox)
    combo.setCurrentIndex(combo.findData("leave_out"))
    metrics = combo.fontMetrics()
    longest = max(metrics.horizontalAdvance(combo.itemText(index)) for index in range(combo.count()))
    shown = metrics.horizontalAdvance(combo.currentText())
    assert shown < combo.width() < longest  # room for its own text and arrow, not for the longest entry
    narrow = combo.width()
    combo.setCurrentIndex(combo.findData("several_and_all"))  # several sheets plus one with all frames
    assert combo.width() > longest  # a longer choice makes the list wider
    combo.setCurrentIndex(combo.findData("leave_out"))
    assert combo.width() == narrow
    window.editors["overflow"].show("several_and_all")  # a choice the program shows, as for another profile or Restore Defaults
    assert combo.currentData() == "several_and_all" and combo.width() > longest
    window.editors["overflow"].show("leave_out")
    assert combo.width() == narrow
    combo.showPopup()
    qtbot.waitUntil(lambda: combo.view().isVisible())
    assert combo.view().viewport().width() >= longest  # opened, every entry is shown in full
    combo.hidePopup()
    qtbot.waitUntil(lambda: not combo.view().isVisible())
    scroll = window.scrolls["Moments"]
    qtbot.waitUntil(lambda: window.profile_stack.width() == PAGE_WIDTH and window.pages["Moments"].isVisible())
    qtbot.waitUntil(lambda: scroll.horizontalScrollBar().maximum() == 0)


@pytest.mark.english_words
def test_moments_fits_in_the_least_page_place_with_the_longest_choice(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # 2.0.112, the owner (Q218): "When they do not fit:", so the line of the longest choice fits in a page place of 500
    wide_screen(monkeypatch)
    window = settings_window(qtbot, shown=True)
    window.resize(1, window.height())
    window.sidebar.setCurrentItem(window.items["Moments"])
    editor = window.editors["overflow"]
    assert editor.label is not None and editor.label.text() == "When they do not fit:"
    editor.show("several_and_all")
    scroll = window.scrolls["Moments"]
    qtbot.waitUntil(lambda: window.profile_stack.width() == PAGE_WIDTH and window.pages["Moments"].isVisible())
    assert window.pages["Moments"].minimumSizeHint().width() <= scroll.viewport().width()
    qtbot.waitUntil(lambda: scroll.horizontalScrollBar().maximum() == 0)


# --- 2.0.116 ----------------------------------------------------------------------------------------------------------------------


def test_fusion_with_the_own_icons_is_the_style_on_every_system(qtbot: QtBot) -> None:
    # D-030 (Q221): Fusion on Linux too, as on Windows, with the program's own icons and outlines on top
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = application.style().name()
    try:
        scaledstyle.use_fusion(application, "linux")
        style = application.style()
        assert isinstance(style, scaledstyle.ScaledStyle) and style.baseStyle().name().lower() == "fusion"
    finally:
        application.setStyle(earlier)


def test_on_linux_ok_apply_and_cancel_carry_the_own_icons_of_the_theme_and_on_windows_none(qtbot: QtBot) -> None:
    # D-030 (Q226): on Linux the buttons have icons, from the program's own light and dark sets; on Windows not
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier_style, earlier_palette = application.style().name(), QApplication.palette()
    try:
        scaledstyle.use_fusion(application, "linux")
        pictures: list[QImage] = []
        for theme in ("light", "dark"):
            colours.apply_colours(theme)
            window = settings_window(qtbot)
            for button in (window.ok_button, window.apply_button, window.cancel_button):
                assert not button.icon().isNull()
            pictures.append(window.ok_button.icon().pixmap(QSize(16, 16)).toImage())
            assert window.ok_button.icon().pixmap(QSize(16, 16)).toImage() == window.apply_button.icon().pixmap(QSize(16, 16)).toImage()
            window.reject()
        assert pictures[0] != pictures[1]  # the tick of the dark set is not the tick of the light set
        scaledstyle.use_fusion(application, "win32")
        window = settings_window(qtbot)
        assert all(button.icon().isNull() for button in (window.ok_button, window.apply_button, window.cancel_button))
        window.reject()
    finally:
        application.setStyle(earlier_style)
        colours.apply_colours("system")
        QApplication.setPalette(earlier_palette)


def test_the_progress_bar_is_drawn_by_fusion_under_the_own_layer(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # D-030: the own layer over Fusion has no name; the bar's style is made from the style under it, never Windows' light-only one
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = application.style().name()
    monkeypatch.setattr(mainwindow, "_plain_progress_text", [])
    try:
        scaledstyle.use_fusion(application, "win32")
        bar = mainwindow.centred_bar(QProgressBar())
        qtbot.addWidget(bar)
        style = bar.style()
        assert isinstance(style, mainwindow.PlainProgressText) and isinstance(style.baseStyle(), scaledstyle.ScaledStyle)
    finally:
        application.setStyle(earlier)


# --- 2.0.117 ----------------------------------------------------------------------------------------------------------------------


def test_the_arrow_keys_pass_profiles_both_ways_between_general_and_layout(qtbot: QtBot) -> None:
    # 2.0.117, the owner: Up from Layout stopped on Profiles, which sends the choice on to Layout
    window = settings_window(qtbot, shown=True)
    window.sidebar.setFocus()
    assert window.page() == LAYOUT
    qtbot.keyClick(window.sidebar, Qt.Key.Key_Up)
    qtbot.waitUntil(lambda: window.page() == GENERAL, timeout=2000)
    qtbot.keyClick(window.sidebar, Qt.Key.Key_Down)
    qtbot.waitUntil(lambda: window.page() == LAYOUT, timeout=2000)
    window.sidebar.setCurrentItem(window.items[PROFILES])  # a click on Profiles still shows Layout
    qtbot.waitUntil(lambda: window.page() == LAYOUT, timeout=2000)


def test_apply_is_grey_while_nothing_differs_from_what_was_kept(qtbot: QtBot) -> None:
    # 2.0.117, the owner: Apply is greyed out with no changes pending
    save_profile(Profile("B"))
    window = settings_window(qtbot)
    assert not window.apply_button.isEnabled()
    window.field_changed("colour_scheme", "dark")  # a setting of the program
    assert window.apply_button.isEnabled()
    window.field_changed("colour_scheme", "system")  # put back: no change
    assert not window.apply_button.isEnabled()
    window.field_changed("gap_width", 9)  # a value of the profile shown
    assert window.apply_button.isEnabled()
    window.names.setCurrentText("B")  # another profile: the change of A is still pending
    assert window.apply_button.isEnabled()
    window.apply_button.click()
    assert not window.apply_button.isEnabled() and load_profile("A").profile.values["gap_width"] == 9
    window.field_changed("gap_width", 7)
    window.field_changed("gap_width", load_profile("B").profile.values["gap_width"])  # put back on B
    assert not window.apply_button.isEnabled()


def test_round_buttons_one_under_another_are_6_apart(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 4.3: every gap a multiple of 6 at 100 %; it was 2 (D-037)
    window = settings_window(qtbot, shown=True)
    window.sidebar.setCurrentItem(window.items[GENERAL])
    options = window.editors["colour_scheme"].options
    light, dark = options["light"], options["dark"]
    assert dark.mapTo(window, QPoint(0, 0)).y() - (light.mapTo(window, QPoint(0, 0)).y() + light.height()) == 6
