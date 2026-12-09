"""The fonts that come with Chrono Thumbnails (decision D-020): Noto Sans Mono, the header's default since 2.0.106, and Roboto Mono, the
default before, so a header lined up with spaces looks the same on every computer, whatever fonts are installed. Their license, the SIL
Open Font License 1.1, is in fonts/OFL-NotoSansMono.txt and fonts/OFL.txt. Noto Sans JP comes too, for the windows in Japanese on a
computer without a Japanese font (D-033); its licence, the same, is in fonts/NotoSansCJK-OFL.txt. Noto Sans, at 10 points, is the
font of every window on Linux and Windows alike (the owner, 3.0.138); its licence, the same, is in fonts/OFL-NotoSans.txt."""
import sys
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase

# --- Version ------------------------------------------------------------
__version__ = "bundledfonts.py 3.0.138"

# --- Version history ----------------------------------------------------
# v3.0.138: Noto Sans comes with the program and is the font of every window, at 10 points (the owner)
# v3.0.132: A bundled font that is missing is said on stderr (D-034)
# v2.0.121: Noto Sans JP, used only on a computer without a Japanese font (D-033)
# v2.0.106: Noto Sans Mono regular and bold, the header's new default (the owner)
# v0.0.20: Initial: Roboto Mono regular and bold

FONT_FOLDER: Path = Path(__file__).with_name("fonts")
FONT_FILES: tuple[str, ...] = ("NotoSansMono-Regular.ttf", "NotoSansMono-Bold.ttf", "RobotoMono-Regular.ttf", "RobotoMono-Bold.ttf",
                               "NotoSans-Regular.ttf", "NotoSans-Bold.ttf", "NotoSans-Italic.ttf", "NotoSans-BoldItalic.ttf")
WINDOW_FAMILY = "Noto Sans"
WINDOW_POINTS = 10  # the size of the windows' text at 100 % UI scaling, on Linux and Windows alike (the owner, 3.0.138)



def _not_found(name: str) -> None:
    """A font the package should hold is missing: a fault of the package, said where such faults are looked for (D-034). The
    program goes on with the system's fonts."""
    print(f"bundled font missing or unreadable: {FONT_FOLDER / name}", file=sys.stderr)

def register_bundled_fonts() -> list[str]:
    """Makes the fonts usable in this run; needs a QGuiApplication. Returns the families added. A missing or damaged file is skipped:
    the header then shows in a stand-in font, never a crash."""
    families: list[str] = []
    for name in FONT_FILES:
        font_id = QFontDatabase.addApplicationFont(str(FONT_FOLDER / name))
        if font_id >= 0:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))
        else:
            _not_found(name)
    return families


def window_font(fallback: str | None) -> QFont:
    """The font of every window: Noto Sans at 10 points, whatever the desktop's own font is; a family for Japanese after it when the
    computer had none (D-033). Needs the bundled fonts registered."""
    font = QFont(WINDOW_FAMILY)
    font.setPointSizeF(WINDOW_POINTS)
    font.setFamilies([WINDOW_FAMILY, *([fallback] if fallback is not None else [])])
    return font


JAPANESE_FONT_FILES: tuple[str, ...] = ("NotoSansJP-Regular.otf", "NotoSansJP-Bold.otf")


def japanese_font_when_missing() -> str | None:
    """On a computer without a font for Japanese: Noto Sans JP, usable in this run only, nothing installed into the system; returns
    its family, for the windows to fall back on. None when the computer has one, or the file is missing or damaged (D-033)."""
    if QFontDatabase.families(QFontDatabase.WritingSystem.Japanese):
        return None
    family: str | None = None
    for name in JAPANESE_FONT_FILES:
        font_id = QFontDatabase.addApplicationFont(str(FONT_FOLDER / name))
        if font_id < 0:
            _not_found(name)
        families = QFontDatabase.applicationFontFamilies(font_id) if font_id >= 0 else []
        if family is None and families:
            family = families[0]
    return family
