"""Light or dark windows (D-017): the Colours setting asks Qt for a colour scheme, so every window, title bar and dialog follows;
"Follow the system" gives the choice back to the system, and the program then switches along when the system switches.

On Windows the Windows style draws only light, whatever is asked (0.0.53); there the program uses Qt's Fusion style, as Chrono Mail
does, and gives it the light or dark colours itself. Linux draws both with its own style."""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication

# --- Version ------------------------------------------------------------
__version__ = "colours.py 0.0.54"

# --- Version history ----------------------------------------------------
# v0.0.54: On Windows Fusion with the light or dark colours set by the program, which follows the system when asked
# v0.0.52: Initial: Follow the system, Light or Dark

SCHEMES: dict[str, Qt.ColorScheme] = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}
_chosen: list[str] = ["system"]  # the last choice, for when the system switches while "Follow the system" is chosen
_following: list[bool] = [False]


def dark_palette() -> QPalette:
    """Fusion's colours for dark windows."""
    palette = QPalette()
    window, base, text, dim = QColor(45, 45, 45), QColor(30, 30, 30), QColor(230, 230, 230), QColor(130, 130, 130)
    for role, colour in ((QPalette.ColorRole.Window, window), (QPalette.ColorRole.WindowText, text), (QPalette.ColorRole.Base, base),
                         (QPalette.ColorRole.AlternateBase, QColor(40, 40, 40)), (QPalette.ColorRole.Text, text),
                         (QPalette.ColorRole.Button, QColor(55, 55, 55)), (QPalette.ColorRole.ButtonText, text),
                         (QPalette.ColorRole.BrightText, QColor(255, 80, 80)), (QPalette.ColorRole.Highlight, QColor(42, 130, 218)),
                         (QPalette.ColorRole.HighlightedText, QColor(255, 255, 255)), (QPalette.ColorRole.ToolTipBase, window),
                         (QPalette.ColorRole.ToolTipText, text), (QPalette.ColorRole.PlaceholderText, dim),
                         (QPalette.ColorRole.Link, QColor(100, 170, 255)), (QPalette.ColorRole.Light, QColor(70, 70, 70)),
                         (QPalette.ColorRole.Midlight, QColor(60, 60, 60)), (QPalette.ColorRole.Mid, QColor(50, 50, 50)),
                         (QPalette.ColorRole.Dark, QColor(25, 25, 25)), (QPalette.ColorRole.Shadow, QColor(0, 0, 0))):
        palette.setColor(role, colour)
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, dim)
    return palette


def use_fusion_on_windows(application: QApplication, platform: str = sys.platform) -> None:
    """At the start, before any window: on Windows the style that can draw dark."""
    if platform == "win32":
        application.setStyle("Fusion")


def _paint(platform: str) -> None:
    if platform != "win32":
        return  # the system's own style draws light and dark
    choice = _chosen[0]
    dark = choice == "dark" or (choice not in SCHEMES and QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark)
    QApplication.setPalette(dark_palette() if dark else QApplication.style().standardPalette())


def apply_colours(choice: str, platform: str = sys.platform) -> None:
    """Applies at once to every open window; an unknown value follows the system."""
    _chosen[0] = choice
    hints = QGuiApplication.styleHints()
    hints.setColorScheme(SCHEMES.get(choice, Qt.ColorScheme.Unknown))
    if platform == "win32" and not _following[0]:
        _following[0] = True

        def system_switched(scheme: Qt.ColorScheme) -> None:  # matters with "Follow the system"
            _paint(platform)

        hints.colorSchemeChanged.connect(system_switched)
    _paint(platform)
