"""The program's own Dark and Light themes (D-036): every colour from its own table, every icon its own."""

import pytest
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QFileDialog, QStyle, QStyleFactory
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import SCHEME_DARK, SCHEME_LIGHT
from chrono_thumbnails.ui.colours import apply_colours
from chrono_thumbnails.ui.ownwindows import ask_open_file
from chrono_thumbnails.ui.scaledstyle import ScaledStyle
from chrono_thumbnails.ui.themeicons import OwnFileIcons
from chrono_thumbnails.ui.themes import DARK, LIGHT, Theme, colour_names, theme_in_use

# --- Version ------------------------------------------------------------
__version__ = "test_ui_themes.py 3.1.160"

# --- Version history ----------------------------------------------------
# v3.1.160: The scroll bar groove #1A1C1F and #FFFFFF, as section 9.2 of the application requirements
# v3.0.141: Every colour of both themes is the one of section 3.4 of the application requirements
# v3.0.140: Initial (D-036)

# Section 3.4 of the application requirements: every colour, Dark then Light (the owner, 3.0.141)
REQUIRED_COLOURS: dict[str, tuple[str, str]] = {
    "window": ("#202326", "#EFF0F1"), "window_text": ("#FCFCFC", "#232629"), "base": ("#1A1C1F", "#FFFFFF"),
    "alternate_base": ("#1D1F22", "#F7F7F7"), "text": ("#FCFCFC", "#232629"), "placeholder": ("#A1A9B1", "#707D8A"),
    "disabled_text": ("#6E7175", "#A0A4A8"), "button": ("#292C30", "#FCFCFC"), "button_top": ("#3D4044", "#FCFCFC"),
    "button_bottom": ("#34373A", "#F0F0F1"), "button_pressed": ("#1E5774", "#A3D4FA"), "button_border": ("#505357", "#B8BABC"),
    "button_text": ("#FCFCFC", "#232629"), "field_border": ("#505357", "#B8BABC"), "view_border": ("#191B1D", "#B8BABC"),
    "frame": ("#303336", "#C6C8CA"), "header_top": ("#37393D", "#F3F4F5"), "header_bottom": ("#323538", "#E3E5E7"),
    "header_border": ("#4F5154", "#C6C8CA"), "highlight": ("#3DAEE9", "#3DAEE9"), "highlighted_text": ("#FCFCFC", "#FFFFFF"),
    "focus": ("#3DAEE9", "#3DAEE9"), "tooltip_base": ("#292C30", "#F7F7F7"), "tooltip_text": ("#FCFCFC", "#232629"),
    "link": ("#1D99F3", "#2980B9"), "link_visited": ("#9B59B6", "#7F8C8D"), "bright_text": ("#DA4453", "#DA4453"),
    "light": ("#3C3F43", "#FFFFFF"), "midlight": ("#33363A", "#F7F7F7"), "mid": ("#1A1C1E", "#C6C8CA"),
    "dark": ("#0F1012", "#888E93"), "shadow": ("#000000", "#474A4C"), "scrollbar_groove": ("#1A1C1F", "#FFFFFF"),
    "scrollbar_handle": ("#4E5155", "#B8BABC"), "scrollbar_handle_hover": ("#3DAEE9", "#3DAEE9"),
    "slider_groove": ("#4E5155", "#C6C8CA"), "indicator_border": ("#8E9093", "#8C9196"), "indicator_fill": ("#1A1C1F", "#FFFFFF"),
    "indicator_mark": ("#3DAEE9", "#3DAEE9"), "menu_base": ("#292C30", "#FFFFFF"), "separator": ("#3C3F43", "#D1D3D5"),
    "icon": ("#FCFCFC", "#232629"), "icon_folder": ("#3DAEE9", "#3DAEE9"), "icon_information": ("#3DAEE9", "#3DAEE9"),
    "icon_warning": ("#F67400", "#F67400"), "icon_critical": ("#DA4453", "#DA4453"), "icon_on_colour": ("#FFFFFF", "#FFFFFF"),
    "danger": ("#D9302C", "#D9302C"),
}


@pytest.mark.parametrize(("choice", "theme"), [(SCHEME_DARK, DARK), (SCHEME_LIGHT, LIGHT)])
def test_the_palette_is_the_table_of_the_chosen_theme(qtbot: QtBot, choice: str, theme: Theme) -> None:
    del qtbot
    apply_colours(choice)
    palette = QApplication.palette()
    assert theme_in_use() is theme
    assert palette.color(QPalette.ColorRole.Window) == QColor(theme.window)
    assert palette.color(QPalette.ColorRole.Base) == QColor(theme.base)
    assert palette.color(QPalette.ColorRole.Button) == QColor(theme.button)
    assert palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText) == QColor(theme.disabled_text)


def test_every_colour_of_both_tables_is_given() -> None:
    for theme in (DARK, LIGHT):
        assert all(QColor(str(getattr(theme, name))).isValid() for name in colour_names())


def test_every_colour_is_the_one_the_application_requirements_name() -> None:
    for name, (dark, light) in REQUIRED_COLOURS.items():
        assert (str(getattr(DARK, name)).lower(), str(getattr(LIGHT, name)).lower()) == (dark.lower(), light.lower()), name


def test_the_file_window_shows_the_programs_own_icons(qtbot: QtBot) -> None:
    del qtbot
    providers: list[object] = []

    def answer() -> None:
        for widget in QApplication.topLevelWidgets():
            if isinstance(widget, QFileDialog) and widget.isVisible():
                providers.append(widget.iconProvider())
                widget.reject()

    QTimer.singleShot(0, answer)
    assert ask_open_file(None, "Open", "", "", "test_place") == ""
    assert len(providers) == 1 and isinstance(providers[0], OwnFileIcons)


def test_an_icon_the_program_has_no_shape_for_is_none_at_all() -> None:
    style = ScaledStyle(QStyleFactory.create("Fusion"))
    assert not style.standardIcon(QStyle.StandardPixmap.SP_DirIcon).isNull()
    assert style.standardIcon(QStyle.StandardPixmap.SP_MediaPlay).isNull()  # never the desktop's or Qt's
