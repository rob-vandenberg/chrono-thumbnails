"""The fonts that come with Chrono Thumbnails (decision D-020): Roboto Mono, the header's default, so a header lined up with spaces looks
the same on every computer, whatever fonts are installed. Its license, the SIL Open Font License 1.1, is in fonts/OFL.txt."""
from pathlib import Path

from PySide6.QtGui import QFontDatabase

# --- Version ------------------------------------------------------------
__version__ = "bundledfonts.py 0.0.20"

# --- Version history ----------------------------------------------------
# v0.0.20: Initial: Roboto Mono regular and bold

FONT_FOLDER: Path = Path(__file__).with_name("fonts")
FONT_FILES: tuple[str, ...] = ("RobotoMono-Regular.ttf", "RobotoMono-Bold.ttf")


def register_bundled_fonts() -> list[str]:
    """Makes the fonts usable in this run; needs a QGuiApplication. Returns the families added. A missing or damaged file is skipped:
    the header then shows in a stand-in font, never a crash."""
    families: list[str] = []
    for name in FONT_FILES:
        font_id = QFontDatabase.addApplicationFont(str(FONT_FOLDER / name))
        if font_id >= 0:
            families.extend(QFontDatabase.applicationFontFamilies(font_id))
    return families
