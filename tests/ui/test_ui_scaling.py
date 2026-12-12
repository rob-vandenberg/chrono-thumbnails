"""UI Scaling (D-031): the slider on General, when the scale applies, Cancel, what grows and what keeps its size."""
from collections import Counter
from collections.abc import Iterator

import pytest
from PySide6.QtCore import QPoint, QPointF, QRect, Qt
from PySide6.QtGui import QImage, QWheelEvent
from PySide6.QtWidgets import (QApplication, QGroupBox, QPushButton, QSlider, QSpinBox, QStyle, QStyleOptionSlider, QVBoxLayout,
                               QWidget)
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import GENERAL
from chrono_thumbnails.config.profile import Profile, save_profile
from chrono_thumbnails.config.settings import load_settings, save_settings
from chrono_thumbnails.ui import scaledstyle
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.programscale import program_scale, scaled_size, set_program_scale, usable_scale
from chrono_thumbnails.ui.settingswindow import LEAST_INSIDE_HEIGHT, SettingsWindow

# --- Version ------------------------------------------------------------
__version__ = "test_ui_scaling.py 3.1.153"

# --- Version history ----------------------------------------------------
# v3.1.153: The tick of a value stands under the middle of the handle at that value (the owner)
# v3.1.152: The slider handle is drawn whole and every tick is one sharp pixel (the owner)
# v3.1.146: Cancel with changes answers Discard (D-037)
# v3.0.141: The main window has 12 between its edge and its content, scaled (the application requirements, 2.5)
# v3.0.136: The least height is the inside's, 550 (the owner)
# v2.0.119: Lines on whole pixels, and the Settings window on its screen at a large scale (the owner's test of 2.0.118)
# v2.0.118: Initial release (D-031)
from tests.ui.test_ui_windows import Chooses


@pytest.fixture(autouse=True)
def scaled_style(qtbot: QtBot) -> Iterator[None]:
    """Every test runs with the program's own scaled style and ends at 100 %, whatever it did."""
    application = QApplication.instance()
    assert isinstance(application, QApplication)
    earlier = application.style().name()
    scaledstyle.use_fusion(application, "linux")
    try:
        yield
    finally:
        set_program_scale(100)
        application.setStyle(earlier)


def general_window(qtbot: QtBot) -> SettingsWindow:
    save_profile(Profile("A"))
    window = SettingsWindow("A", load_settings(), None, GENERAL)
    qtbot.addWidget(window)
    return window


def test_the_slider_runs_from_50_to_200_in_steps_of_5_with_a_mark_every_25(qtbot: QtBot) -> None:
    # APPLICATION-REQUIREMENTS 5.1
    window = general_window(qtbot)
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    assert (slider.minimum(), slider.maximum(), slider.singleStep(), slider.tickInterval(), slider.value()) == (50, 200, 5, 25, 100)
    slider.setValue(133)
    assert slider.value() == 135  # on a step


def test_the_scale_applies_when_the_slider_is_let_go_and_cancel_puts_it_back(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # the owner: at once when the mouse button is let go, not while it is dragged; Cancel puts the scale in use before back
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    window = general_window(qtbot)
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    slider.setSliderDown(True)
    slider.setValue(150)
    assert program_scale() == 100  # still dragged
    slider.setSliderDown(False)
    slider.sliderReleased.emit()
    assert program_scale() == 150 and window.apply_button.isEnabled()
    window.reject()
    assert program_scale() == 100 and load_settings().program.values["ui_scale"] == 100


def test_the_keyboard_applies_the_scale_at_once_and_ok_keeps_it(qtbot: QtBot) -> None:
    window = general_window(qtbot)
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    slider.setValue(120)  # as an arrow key moves it
    assert program_scale() == 120
    window.ok_button.click()
    assert load_settings().program.values["ui_scale"] == 120


def test_sizes_and_the_font_follow_the_scale(qtbot: QtBot) -> None:
    # D-031: never the font alone; a button, a margin and the words all grow together
    button = QPushButton("Words")
    qtbot.addWidget(button)
    font_at_100, height_at_100 = QApplication.font().pixelSize(), button.sizeHint().height()
    words_at_100 = button.fontMetrics().height()
    set_program_scale(200)
    assert scaled_size(12) == 24 and scaled_size(0) == 0 and scaled_size(0.2) == 1
    QApplication.processEvents()
    assert button.fontMetrics().height() > 1.6 * words_at_100
    assert button.sizeHint().height() > 1.6 * height_at_100
    set_program_scale(100)
    QApplication.processEvents()
    assert button.sizeHint().height() == height_at_100 and QApplication.font().pixelSize() == font_at_100


def test_the_main_window_keeps_its_size_and_the_settings_window_follows_the_scale(qtbot: QtBot) -> None:
    # the owner: the main window keeps its size, only its contents scale; every other window scales in size too
    main = MainWindow()
    qtbot.addWidget(main)
    main.resize(900, 600)
    main.show()
    qtbot.waitExposed(main)
    window = general_window(qtbot)
    window.show()
    qtbot.waitExposed(window)
    qtbot.waitUntil(lambda: window.width() > 0)
    main_size, settings_width = main.size(), window.width()
    set_program_scale(60)  # smaller: the offscreen screen of the tests is too narrow to show a larger one
    qtbot.waitUntil(lambda: window.width() < settings_width * 0.7, timeout=3000)
    assert main.size() == main_size
    window.reject()
    main.close()


@pytest.mark.parametrize(("stored", "used"), [(100, 100), (150, 150), (57, 55), (500, 100), (10, 100), ("big", 100), (None, 100), (True, 100)])
def test_a_stored_scale_that_cannot_be_used_gives_100(stored: object, used: int) -> None:
    # D-031: a whole number from 50 to 200, on a step; anything else gives 100
    assert usable_scale(stored) == used


def test_the_stored_scale_is_read_back_from_the_settings_file(qtbot: QtBot) -> None:
    settings = load_settings()
    settings.program.set("ui_scale", 175)
    save_settings(settings)
    assert usable_scale(load_settings().program.values.get("ui_scale")) == 175


def test_cancel_keeps_the_settings_window_as_large_as_at_the_scale_put_back(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 2.0.118: Cancel saved the window at the size of the scale it took back, so it opened at that size next time
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    window = general_window(qtbot)
    window.show()
    qtbot.waitExposed(window)
    qtbot.wait(20)  # the window takes its first size one turn after it shows (as settings_window in the Settings tests)
    width = window.width()
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    slider.setValue(60)
    qtbot.waitUntil(lambda: window.width() < width * 0.7, timeout=3000)
    window.reject()
    again = SettingsWindow("A", load_settings(), None, GENERAL)
    qtbot.addWidget(again)
    again.show()
    qtbot.waitExposed(again)
    qtbot.wait(20)
    assert abs(again.width() - width) <= 2
    again.reject()


def test_a_stored_scale_that_cannot_be_used_shows_100_on_the_slider(qtbot: QtBot) -> None:
    # a reviewer of 2.0.118: 500 in the file ran the program at 100 % while the slider said 200 %
    settings = load_settings()
    settings.program.values["ui_scale"] = 500
    save_settings(settings)
    window = general_window(qtbot)
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider) and slider.value() == 100


def test_the_wheel_over_the_slider_scrolls_the_page_until_the_slider_is_chosen(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # a reviewer of 2.0.118: scrolling the page past the slider rescaled the whole program
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    window = general_window(qtbot)
    window.show()
    qtbot.waitExposed(window)
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    middle = QPointF(slider.rect().center())
    wheel = QWheelEvent(middle, slider.mapToGlobal(middle), QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton,
                        Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False)
    QApplication.sendEvent(slider, wheel)
    assert slider.value() == 100 and program_scale() == 100
    slider.setFocus()
    QApplication.sendEvent(slider, QWheelEvent(middle, slider.mapToGlobal(middle), QPoint(0, 0), QPoint(0, 120), Qt.MouseButton.NoButton,
                                               Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
    assert slider.value() != 100
    window.reject()


def edge_pixels(qtbot: QtBot, widget: QWidget) -> list[int]:
    """The lightness of the first pixels from the left and from the right edge, at half the widget's height."""
    qtbot.addWidget(widget)
    widget.resize(widget.sizeHint().expandedTo(widget.minimumSize()))
    widget.show()
    QApplication.processEvents()
    image = widget.grab().toImage()
    middle = image.height() // 2
    return ([image.pixelColor(x, middle).lightness() for x in range(4)]
            + [image.pixelColor(image.width() - 1 - x, middle).lightness() for x in range(4)])


def new_parts() -> list[QWidget]:
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setTickPosition(QSlider.TickPosition.TicksAbove)
    group = QGroupBox("Group")
    group.setMinimumSize(200, 200)  # high enough that half its height is far from the rounded corners at every scale
    return [group, slider, QPushButton("Button"), QSpinBox()]


@pytest.mark.parametrize("scale", [135, 170])
def test_every_line_falls_on_a_whole_pixel(qtbot: QtBot, scale: int) -> None:
    # the owner's test of 2.0.118: drawn at 100 % and enlarged, a line of one pixel became 1.35 or 1.7 pixels, a faint or double
    # line; a reviewer of 2.0.119: the group frame's right line fell a pixel outside the box at 170 %
    at_100 = [edge_pixels(qtbot, part) for part in new_parts()]
    set_program_scale(scale)
    at_scale = [edge_pixels(qtbot, part) for part in new_parts()]
    for part_at_100, part_at_scale in zip(at_100, at_scale, strict=True):
        # the same pixels within 3 steps of lightness, for the gradients of Fusion; a faint second line differed by 20 and more
        assert all(abs(one - other) <= 3 for one, other in zip(part_at_100, part_at_scale, strict=True)), (part_at_100, part_at_scale)


def shown_slider(qtbot: QtBot, value: int = 100) -> tuple[QWidget, QSlider, QImage, QRect]:
    """The UI scaling's slider as General shows it, drawn at its own size: the picture and the place of its handle."""
    host = QWidget()
    column = QVBoxLayout(host)
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(50, 200)
    slider.setTickInterval(25)
    slider.setTickPosition(QSlider.TickPosition.TicksAbove)
    slider.setValue(value)
    column.addWidget(slider)
    qtbot.addWidget(host)
    host.resize(470, host.sizeHint().height())
    host.show()
    QApplication.processEvents()
    option = QStyleOptionSlider()
    slider.initStyleOption(option)
    handle = slider.style().subControlRect(QStyle.ComplexControl.CC_Slider, option, QStyle.SubControl.SC_SliderHandle, slider)
    return host, slider, slider.grab().toImage(), handle  # the host too: the slider lives only as long as it does


@pytest.mark.parametrize("scale", [100, 150])
def test_the_slider_handle_is_drawn_whole_and_every_tick_is_one_sharp_pixel(qtbot: QtBot, scale: int) -> None:
    # the owner, 3.1.152: the handle lost its bottom row, as the slider was one pixel lower than where Fusion puts the handle; the
    # ticks fell on the line between two pixels and were drawn half in each
    set_program_scale(scale)
    _host, slider, image, handle = shown_slider(qtbot)
    assert handle.bottom() < slider.height()
    middle = handle.center().x()
    bottom, above = image.pixelColor(middle, handle.bottom()), image.pixelColor(middle, handle.bottom() - 1)
    assert bottom.lightness() < above.lightness() - 20  # the outline, darker than the fill just above it
    row = [image.pixelColor(x, 1).name() for x in range(image.width())]
    background = Counter(row).most_common(1)[0][0]
    marks = [x for x, name in enumerate(row) if name != background]
    runs = [x for x in marks if x - 1 not in marks]
    assert len(runs) == 7 and len(marks) == 7, marks  # 50 to 200 in marks of 25: seven ticks, each one pixel wide
    assert len({row[x] for x in marks}) == 1  # all at full strength, never half of two


@pytest.mark.parametrize("scale", [100, 150])
@pytest.mark.parametrize("value", [50, 100, 200])
def test_the_tick_of_a_value_stands_under_the_middle_of_the_handle_at_that_value(qtbot: QtBot, scale: int, value: int) -> None:
    # the owner, 3.1.153: the ticks ran over the whole groove, up to 7 pixels beside the handle's middle at the ends
    set_program_scale(scale)
    _host, _slider, image, handle = shown_slider(qtbot, value)
    middle = handle.left() + handle.width() // 2
    row = [image.pixelColor(x, 1).name() for x in range(image.width())]
    background = Counter(row).most_common(1)[0][0]
    assert row[middle] != background and row[middle - 1] == background and row[middle + 1] == background


def test_at_200_on_a_low_screen_the_settings_window_and_its_buttons_stay_on_it(qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
    # the owner, Q227: the least height gives way to the screen, so the buttons stay on it; the test screen is 800 pixels high
    Chooses(monkeypatch, "discard")  # Cancel and the end of the test throw the changes away (D-037)
    window = general_window(qtbot)
    window.show()
    qtbot.waitExposed(window)
    qtbot.wait(20)  # the window takes its first size one turn after it shows
    screen = window.screen().availableGeometry()
    slider = window.pages[GENERAL].findChild(QSlider)
    assert isinstance(slider, QSlider)
    slider.setValue(200)
    qtbot.waitUntil(lambda: window.height() >= screen.height() - window.frame_size().height(), timeout=3000)
    qtbot.wait(20)  # the turn after it grew, when it moves onto its screen
    assert window.frameGeometry().height() <= screen.height() and window.frameGeometry().bottom() <= screen.bottom()
    assert window.y() >= screen.top()
    for button in (window.ok_button, window.apply_button):
        assert button.mapTo(window, button.rect().bottomLeft()).y() < window.height()
    window.reject()


def test_at_100_the_least_height_of_the_inside_is_550_on_a_screen_high_enough(qtbot: QtBot) -> None:
    # 3.0.136, the owner: the inside, without the title bar and frame the desktop draws
    window = general_window(qtbot)
    window.show()
    qtbot.waitExposed(window)
    qtbot.wait(20)
    assert window.screen().availableGeometry().height() >= LEAST_INSIDE_HEIGHT + window.frame_size().height()
    assert window.minimumHeight() == LEAST_INSIDE_HEIGHT == 550
    window.reject()



def test_moved_to_a_lower_screen_the_settings_window_fits_that_screen(qtbot: QtBot) -> None:
    # a reviewer of 2.0.119: the least height of a taller screen stayed after a move to a lower one, so the buttons fell off it
    window = general_window(qtbot)
    window.show()
    qtbot.waitExposed(window)
    qtbot.wait(20)
    screen = window.screen().availableGeometry()
    window.setMinimumHeight(screen.height() + 400)  # as set on a taller screen
    handle = window.windowHandle()
    assert handle is not None
    handle.screenChanged.emit(window.screen())
    qtbot.waitUntil(lambda: window.frameGeometry().height() <= screen.height(), timeout=3000)
    assert window.frameGeometry().bottom() <= screen.bottom()
    window.reject()


@pytest.mark.parametrize("scale", [100, 150])
def test_the_main_window_has_12_between_its_edge_and_its_content_scaled(qtbot: QtBot, scale: int) -> None:
    set_program_scale(scale)
    window = MainWindow()
    qtbot.addWidget(window)
    window.show()
    QApplication.processEvents()
    central = window.centralWidget()
    assert central is not None
    edge = scaled_size(12)
    box = window.items_box.geometry()
    assert (box.left(), box.top(), central.width() - box.right() - 1, central.height() - box.bottom() - 1) == (edge, edge, edge, edge)
