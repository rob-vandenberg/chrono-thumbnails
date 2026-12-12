"""Light or dark windows (D-017): the Colours setting asks Qt for a colour scheme, so every window, title bar and dialog follows;
"Follow the system" gives the choice back to the system, and the program then switches along when the system switches.

The program draws with Qt's Fusion style on Windows and Linux alike, as Chrono IP Scanner does, and gives it the light or dark colours
itself (D-030), from its own tables in themes.py (D-036): the Windows style draws only light (0.0.53), and on Linux the desktop's own style and colours would follow the desktop's
theme instead of the program's."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QGuiApplication, QIcon
from PySide6.QtWidgets import QAbstractButton, QApplication, QStyle

from chrono_thumbnails.config.fields import SCHEME_DARK, SCHEME_LIGHT, SCHEME_SYSTEM
from chrono_thumbnails.ui.themes import DARK, LIGHT, palette_of, set_theme_in_use, theme_in_use

# --- Version ------------------------------------------------------------
__version__ = "colours.py 3.1.151"

# --- Version history ----------------------------------------------------
# v3.1.151: The theme of this run, from --dark or --light, is kept apart from the stored one (D-037)
# v3.0.140: The palette comes from the program's own Dark and Light tables (themes.py); the outline of tick boxes is drawn with them (D-036)
# v3.0.132: A comment says why _following is module-wide (D-034)
# v2.0.118: The layer over Fusion moved into the scaled style (scaledstyle.py, D-031); the icons and outlines stay here
# v2.0.116: Fusion and the program's own light and dark colours on Linux too, as on Windows (D-030)
# v0.0.72: faded and readable_on: the colours of something switched off, for a part the window\'s own style does not draw (D-018
#          item 12)
# v0.0.54: On Windows Fusion with the light or dark colours set by the program, which follows the system when asked
# v0.0.52: Initial: Follow the system, Light or Dark

SCHEMES: dict[str, Qt.ColorScheme] = {SCHEME_LIGHT: Qt.ColorScheme.Light, SCHEME_DARK: Qt.ColorScheme.Dark,
                                     SCHEME_SYSTEM: Qt.ColorScheme.Unknown}  # Qt follows the system when told Unknown
_chosen: list[str] = [SCHEME_SYSTEM]  # the last choice, for when the system switches while "Follow the system" is chosen
_following: list[bool] = [False]  # whether the palette now follows the system; module-wide, as the application palette is


ICONS: Path = Path(__file__).parent / "resources" / "icons"
OWN_ICONS: dict[QStyle.StandardPixmap, str] = {  # the buttons of every window and message, as Chrono IP Scanner gives them (D-030)
    QStyle.StandardPixmap.SP_DialogOkButton: "ok", QStyle.StandardPixmap.SP_DialogYesButton: "ok",
    QStyle.StandardPixmap.SP_DialogApplyButton: "ok", QStyle.StandardPixmap.SP_DialogCancelButton: "cancel",
    QStyle.StandardPixmap.SP_DialogNoButton: "cancel", QStyle.StandardPixmap.SP_DialogCloseButton: "close"}


def is_dark() -> bool:
    """Whether the windows are dark now: the theme in use tells, whatever chose it (D-036)."""
    return theme_in_use() is DARK


def own_icon(name: str) -> QIcon:
    """One of the program's own button icons, in the set of the windows' theme now, never the desktop's icon theme: the desktop's are
    coloured for the desktop's theme and cannot be seen on a window of the other theme (D-030)."""
    return QIcon(str(ICONS / f"{name}-{'dark' if is_dark() else 'light'}.svg"))


def button_icon(button: QAbstractButton, which: QStyle.StandardPixmap) -> None:
    """A button the program makes itself gets the icon its kind has in the style: on Linux the program's own, on Windows none (D-030).
    Called again when the theme changes, so the icon follows."""
    style = QApplication.style()
    with_icons = bool(style.styleHint(QStyle.StyleHint.SH_DialogButtonBox_ButtonsHaveIcons))
    button.setIcon(style.standardIcon(which) if with_icons else QIcon())


def _paint() -> None:
    choice = _chosen[0]
    dark = choice == SCHEME_DARK or (choice == SCHEME_SYSTEM and QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark)
    theme = DARK if dark else LIGHT
    set_theme_in_use(theme)
    QApplication.setPalette(palette_of(theme))  # every colour from the program's own table, never Qt's or the desktop's (D-036)


def apply_colours(choice: str) -> None:
    """Applies at once to every open window."""
    _chosen[0] = choice
    hints = QGuiApplication.styleHints()
    hints.setColorScheme(SCHEMES[choice])  # a stored choice was checked where the settings were read (D-034)
    if not _following[0]:
        _following[0] = True

        def system_switched(scheme: Qt.ColorScheme) -> None:  # matters with "Follow the system"
            _paint()

        hints.colorSchemeChanged.connect(system_switched)
    _paint()


_this_run: list[str | None] = [None]  # the theme --dark or --light started this run in; the stored setting stays (D-037)


def start_in_theme(choice: str) -> None:
    """This run in this theme, over the stored one, which stays as it is (APPLICATION-REQUIREMENTS 9.3.8)."""
    _this_run[0] = choice
    apply_colours(choice)


def theme_of_this_run() -> str | None:
    """The theme of --dark or --light, until the person saves a theme of their own in Settings."""
    return _this_run[0]


def forget_theme_of_this_run() -> None:
    _this_run[0] = None


def faded(colour: QColor) -> QColor:
    """The same colour with half its life taken out, for a button that is switched off; never the lively colour itself, so a
    window that gives no colour of its own for something switched off still shows the difference (D-018 item 12)."""
    hue = max(colour.hue(), 0)  # a grey has no hue of its own (-1), which is no hue to build a colour from
    quiet = QColor.fromHsv(hue, colour.saturation() // 2, max(0, colour.value() - 40))
    # the colours are compared by their red, green and blue, for the same colour built in another way is not equal in Qt
    return quiet if quiet.rgb() != colour.rgb() else QColor.fromHsv(hue, colour.saturation() // 2, min(255, colour.value() + 60))


def readable_on(colour: QColor) -> QColor:
    """Black or white, whichever can be read on this colour, so a text is never grey on grey. How light a colour looks is not the
    middle of its highest and lowest part: yellow and green look far lighter than blue does, so the eye's own weights are used
    (D-018 item 12)."""
    parts = [part / 255 for part in (colour.redF() * 255, colour.greenF() * 255, colour.blueF() * 255)]
    straight = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
    brightness = 0.2126 * straight[0] + 0.7152 * straight[1] + 0.0722 * straight[2]
    return QColor("#000000") if brightness > 0.179 else QColor("#ffffff")  # 0.179 is where black and white read equally well
