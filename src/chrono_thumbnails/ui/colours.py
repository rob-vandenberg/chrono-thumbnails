"""Light or dark windows (D-017): the Colours setting asks Qt for a colour scheme, so every window, title bar and dialog follows;
"Follow the system" gives the choice back to the system, and the program then switches along when the system switches.

The program draws with Qt's Fusion style on Windows and Linux alike, as Chrono IP Scanner does, and gives it the light or dark colours
itself (D-030): the Windows style draws only light (0.0.53), and on Linux the desktop's own style and colours would follow the desktop's
theme instead of the program's."""

import sys
from pathlib import Path
from typing import override

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QGuiApplication, QIcon, QPainter, QPalette
from PySide6.QtWidgets import QAbstractButton, QApplication, QProxyStyle, QStyle, QStyleFactory, QStyleHintReturn, QStyleOption, QWidget

# --- Version ------------------------------------------------------------
__version__ = "colours.py 2.0.116"

# --- Version history ----------------------------------------------------
# v2.0.116: Fusion and the program's own light and dark colours on Linux too, as on Windows (D-030)
# v0.0.72: faded and readable_on: the colours of something switched off, for a part the window\'s own style does not draw (D-018
#          item 12)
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


ICONS: Path = Path(__file__).parent / "resources" / "icons"
OWN_ICONS: dict[QStyle.StandardPixmap, str] = {  # the buttons of every window and message, as Chrono IP Scanner gives them (D-030)
    QStyle.StandardPixmap.SP_DialogOkButton: "ok", QStyle.StandardPixmap.SP_DialogYesButton: "ok",
    QStyle.StandardPixmap.SP_DialogApplyButton: "ok", QStyle.StandardPixmap.SP_DialogCancelButton: "cancel",
    QStyle.StandardPixmap.SP_DialogNoButton: "cancel", QStyle.StandardPixmap.SP_DialogCloseButton: "close"}


def is_dark() -> bool:
    """Whether the windows are dark now: their own colour tells, whatever chose it."""
    return QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128


def own_icon(name: str) -> QIcon:
    """One of the program's own button icons, in the set of the windows' theme now, never the desktop's icon theme: the desktop's are
    coloured for the desktop's theme and cannot be seen on a window of the other theme (D-030)."""
    return QIcon(str(ICONS / f"{name}-{'dark' if is_dark() else 'light'}.svg"))


INDICATORS = (QStyle.PrimitiveElement.PE_IndicatorRadioButton, QStyle.PrimitiveElement.PE_IndicatorCheckBox,
              QStyle.PrimitiveElement.PE_IndicatorItemViewItemCheck)


def outline_indicator(element: QStyle.PrimitiveElement, option: QStyleOption, painter: QPainter) -> None:
    """Chrono IP Scanner's outline of a tick box and a round button (D-030). Fusion outlines them darker than the window, which cannot
    be seen on a dark one; and it picks its outline by the desktop's colour scheme, not by the program's colours, so on a desktop that
    reports dark a box of the light theme is outlined so light that it cannot be seen on white. Both get an outline of the program's own."""
    colours: QPalette = option.palette  # pyrefly: ignore[bad-assignment]  (the stubs give the attribute no type)
    dark_window = colours.window().color().lightness() <= 127
    dark_desktop = QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark
    if element not in INDICATORS or (not dark_window and not dark_desktop):
        return
    colour = QColor(colours.text().color())
    state: QStyle.StateFlag = option.state  # pyrefly: ignore[bad-assignment]  (the stubs give the attribute no type)
    colour.setAlphaF(0.5 if state & QStyle.StateFlag.State_Enabled else 0.25)
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.setPen(colour)
    place: QRect = option.rect  # pyrefly: ignore[bad-assignment]  (the stubs give the attribute no type)
    outline = QRectF(place).adjusted(0.5, 0.5, -0.5, -0.5)
    if element == QStyle.PrimitiveElement.PE_IndicatorRadioButton:
        painter.drawEllipse(outline)
    else:
        painter.drawRoundedRect(outline, 2, 2)
    painter.restore()


class OwnIcons(QProxyStyle):
    """Fusion with the program's own outline of tick boxes and round buttons, and its own icons on OK, Apply, Yes, Cancel, No and
    Close. On Linux the buttons of every window carry
    them; on Windows no button carries an icon, as Windows does itself (the owner, D-030)."""

    def __init__(self, base: QStyle | None, platform: str = sys.platform) -> None:
        super().__init__(base)
        self.with_icons = platform != "win32"

    @override
    def standardIcon(self, standardIcon: QStyle.StandardPixmap, option: QStyleOption | None = None, widget: QWidget | None = None) -> QIcon:
        name = OWN_ICONS.get(standardIcon)
        return own_icon(name) if name is not None else super().standardIcon(standardIcon, option, widget)

    @override
    def drawPrimitive(self, element: QStyle.PrimitiveElement, option: QStyleOption, painter: QPainter, widget: QWidget | None = None) -> None:
        super().drawPrimitive(element, option, painter, widget)
        outline_indicator(element, option, painter)

    @override
    def styleHint(self, hint: QStyle.StyleHint, option: QStyleOption | None = None, widget: QWidget | None = None,
                  returnData: QStyleHintReturn | None = None) -> int:
        if hint == QStyle.StyleHint.SH_DialogButtonBox_ButtonsHaveIcons:
            return int(self.with_icons)
        return super().styleHint(hint, option, widget, returnData)


def use_fusion(application: QApplication, platform: str = sys.platform) -> None:
    """At the start, before any window: the style that draws light and dark in the program's own colours, on every system, with the
    program's own button icons (D-030)."""
    application.setStyle(OwnIcons(QStyleFactory.create("Fusion"), platform))


def button_icon(button: QAbstractButton, which: QStyle.StandardPixmap) -> None:
    """A button the program makes itself gets the icon its kind has in the style: on Linux the program's own, on Windows none (D-030).
    Called again when the theme changes, so the icon follows."""
    style = QApplication.style()
    with_icons = bool(style.styleHint(QStyle.StyleHint.SH_DialogButtonBox_ButtonsHaveIcons))
    button.setIcon(style.standardIcon(which) if with_icons else QIcon())


def _paint() -> None:
    choice = _chosen[0]
    dark = choice == "dark" or (choice not in SCHEMES and QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Dark)
    QApplication.setPalette(dark_palette() if dark else QApplication.style().standardPalette())


def apply_colours(choice: str) -> None:
    """Applies at once to every open window; an unknown value follows the system."""
    _chosen[0] = choice
    hints = QGuiApplication.styleHints()
    hints.setColorScheme(SCHEMES.get(choice, Qt.ColorScheme.Unknown))
    if not _following[0]:
        _following[0] = True

        def system_switched(scheme: Qt.ColorScheme) -> None:  # matters with "Follow the system"
            _paint()

        hints.colorSchemeChanged.connect(system_switched)
    _paint()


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
