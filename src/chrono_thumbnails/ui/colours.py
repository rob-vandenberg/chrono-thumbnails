"""Light or dark windows (D-017): the Colours setting asks Qt for a colour scheme, so every window, title bar and dialog follows;
"Follow the system" gives the choice back to the system, and the program then switches along when the system switches."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication

# --- Version ------------------------------------------------------------
__version__ = "colours.py 0.0.52"

# --- Version history ----------------------------------------------------
# v0.0.52: Initial: Follow the system, Light or Dark

SCHEMES: dict[str, Qt.ColorScheme] = {"light": Qt.ColorScheme.Light, "dark": Qt.ColorScheme.Dark}


def apply_colours(choice: str) -> None:
    """Applies at once to every open window; an unknown value follows the system."""
    QGuiApplication.styleHints().setColorScheme(SCHEMES.get(choice, Qt.ColorScheme.Unknown))
