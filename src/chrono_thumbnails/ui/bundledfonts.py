"""The fonts that come with Chrono Thumbnails (decision D-020): Noto Sans Mono, the header's default since 2.0.106, and Roboto Mono, the
default before, so a header lined up with spaces looks the same on every computer, whatever fonts are installed. Their license, the SIL
Open Font License 1.1, is in fonts/OFL-NotoSansMono.txt and fonts/OFL.txt."""
from pathlib import Path

from PySide6.QtGui import QFontDatabase

# --- Version ------------------------------------------------------------
__version__ = "bundledfonts.py 2.0.106"

# --- Version history ----------------------------------------------------
# v2.0.106: Noto Sans Mono regular and bold, the header's new default (the owner)
# v0.0.20: Initial: Roboto Mono regular and bold

FONT_FOLDER: Path = Path(__file__).with_name("fonts")
FONT_FILES: tuple[str, ...] = ("NotoSansMono-Regular.ttf", "NotoSansMono-Bold.ttf", "RobotoMono-Regular.ttf", "RobotoMono-Bold.ttf")


def register_bundled_fonts() -> list[str]:
    """Makes the fonts usable in this run; needs a QGuiApplication. Returns the families added. A missing or damaged file is skipped:
    the header then shows in a stand-in font, never a crash."""
    families: list[str] = []
    for name in FONT_FILES:
        font_id = QFontDatabase.addApplicationFont(str(FONT_FOLDER / name))
        if font_id >= 0:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))
    return families
