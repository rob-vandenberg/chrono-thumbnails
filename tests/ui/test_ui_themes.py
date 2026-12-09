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
__version__ = "test_ui_themes.py 3.0.140"

# --- Version history ----------------------------------------------------
# v3.0.140: Initial (D-036)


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
