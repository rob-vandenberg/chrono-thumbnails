from PySide6.QtGui import QFont, QFontDatabase, QFontInfo, QFontMetrics
from pytestqt.qtbot import QtBot

from chrono_thumbnails.config.fields import BY_KEY
from chrono_thumbnails.ui.bundledfonts import FONT_FILES, FONT_FOLDER, register_bundled_fonts

# --- Version ------------------------------------------------------------
__version__ = "test_ui_bundledfonts.py 2.0.106"

# --- Version history ----------------------------------------------------
# v2.0.106: The default is Noto Sans Mono, which comes with the program with its license (the owner)
# v0.0.35: Fixed width is checked by equal letter widths, as Windows does not flag Roboto Mono fixed-width
# v0.0.20: Initial: Roboto Mono comes with the program, with its license (D-020)


def test_the_default_header_font_comes_with_the_program_and_is_fixed_width(qtbot: QtBot) -> None:
    # D-020: a header lined up with spaces looks the same on every computer
    assert {"Noto Sans Mono", "Roboto Mono"} <= set(register_bundled_fonts())  # Roboto Mono for the profiles that hold it
    assert all((FONT_FOLDER / name).is_file() for name in FONT_FILES)
    assert (FONT_FOLDER / "OFL.txt").is_file() and (FONT_FOLDER / "OFL-NotoSansMono.txt").is_file()
    assert BY_KEY["header_font"].default == "Noto Sans Mono"
    family = str(BY_KEY["header_font"].default)
    assert family in QFontDatabase.families()
    font = QFont(family)
    font.setBold(True)
    shown = QFontInfo(font)
    letters = QFontMetrics(font)
    assert shown.family() == family and shown.bold() and letters.horizontalAdvance("i") == letters.horizontalAdvance("W")
