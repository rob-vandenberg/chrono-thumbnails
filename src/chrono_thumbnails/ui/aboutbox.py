"""The About window (application requirements 16, D-040): CAboutBox, copied unchanged from the shared code into c_about_box.py, given
the program's name, version, first release year, repository, icon and licence file, and tied to the program's scaling, colours,
language, update check and the size and place it keeps."""

import sys
from pathlib import Path

from PySide6.QtCore import QFileInfo
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFileIconProvider, QWidget

from chrono_thumbnails.core.language import N_, _
from chrono_thumbnails.core.programversion import program_version
from chrono_thumbnails.engine import updates
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.c_about_box import CAboutBox, Program
from chrono_thumbnails.ui.programscale import scaled_size, when_scaled
from chrono_thumbnails.ui.themes import colour
from chrono_thumbnails.ui.updatewindows import Updates
from chrono_thumbnails.ui.windowplace import remember_place

# --- Version ------------------------------------------------------------
__version__ = "aboutbox.py 3.1.161"

# --- Version history ----------------------------------------------------
# v3.1.161: Initial release: the About window is CAboutBox (D-040)

PROGRAM = "Chrono Thumbnails"
FIRST_RELEASE_YEAR = 2026
REPOSITORY = "https://github.com/rob-vandenberg/chrono-thumbnails"
PLACE = "about_window"  # its size and place are kept under this key, never its title (2.3)
# CAboutBox asks the program for these three texts; marked here so the translation tools keep them
TEXTS: tuple[str, ...] = (N_("About {program}"), N_("Check for Update"), N_("Close"))

LICENCE_NAME = "LICENSE"
INSTALLED_LICENCE = Path("/usr/share/doc/chrono-thumbnails") / LICENCE_NAME  # packaging/nfpm.yaml
INSTALLED_ICON = Path("/usr/share/icons/hicolor/scalable/apps/chrono-thumbnails.svg")  # packaging/nfpm.yaml, from art/ (G-51)
SOURCE_FOLDER = Path(__file__).resolve().parents[3]  # the project folder, when the program runs from its source


def licence_file() -> Path:
    """The licence of the installation package (application requirements 18.2): beside the program on Windows, in the documentation
    folder on Linux, and the project's own when the program runs from its source."""
    if updates.install_kind() == updates.WINDOWS:
        return Path(sys.argv[0]).resolve().parent / LICENCE_NAME
    if updates.install_kind() in (updates.DEB, updates.RPM):
        return INSTALLED_LICENCE
    return SOURCE_FOLDER / LICENCE_NAME


def program_icon() -> QIcon:
    """The application icon, made from art/chrono-thumbnails.svg (G-51): the project's own when it runs from its source, the one the
    package installed on Linux, the one in the program file on Windows."""
    for path in (SOURCE_FOLDER / "art" / "chrono-thumbnails.svg", INSTALLED_ICON):
        if path.is_file():
            return QIcon(str(path))
    if sys.platform == "win32":
        return QFileIconProvider().icon(QFileInfo(str(Path(sys.argv[0]).resolve())))
    return QIcon()


def about_box(checks: Updates, parent: QWidget | None = None) -> CAboutBox:
    """Section 16: the program's data; its scaling, its group frames' colour (their 4 px rounding is CAboutBox's own) and its
    translation; Check for Update checks as section 11 does, with the answer beside it; the size and place are kept."""
    CAboutBox.setScaling(scaled_size)
    CAboutBox.setFrameColour(lambda: colour("frame"))
    CAboutBox.setTranslation(_)
    box = CAboutBox(Program(display_name=PROGRAM, version=program_version(), first_release_year=FIRST_RELEASE_YEAR,
                            repository_url=REPOSITORY, icon=program_icon(), license_file=licence_file()), parent)
    when_scaled(box, box.rescale)
    languageswitch.notifier().changed.connect(box.retranslate)
    box.checkForUpdateRequested.connect(checks.check_now)
    checks.answered.connect(box.setUpdateAnswer)
    remember_place(box, PLACE)
    return box
