"""Starts Chrono Thumbnails."""
import sys

from PySide6.QtWidgets import QApplication

from chrono_thumbnails.core import language
from chrono_thumbnails.ui import languageswitch
from chrono_thumbnails.ui.bundledfonts import japanese_font_when_missing, register_bundled_fonts, window_font
from chrono_thumbnails.config.settings import load_settings
from chrono_thumbnails.ui.programscale import set_program_scale, usable_scale
from chrono_thumbnails.ui.scaledstyle import use_fusion
from chrono_thumbnails.ui.leaving import after_the_windows
from chrono_thumbnails.ui.mainwindow import MainWindow
from chrono_thumbnails.ui.popupplace import keep_popups_inside
from chrono_thumbnails.ui.singlecopy import SingleCopy, socket_name, tell_running_copy

# --- Version ------------------------------------------------------------
__version__ = "app.py 3.0.138"

# --- Version history ----------------------------------------------------
# v3.0.138: Noto Sans at 10 points is the font of every window, on Linux and Windows (the owner)
# v3.0.134: Every dropdown list and menu opens inside its own window (the owner)
# v2.0.123: Qt gets -nograb at every start, so no open dropdown or menu takes the keyboard of the desktop (L-10)
# v2.0.121: The chosen language, with Qt's own words, before the first window; Noto Sans JP where Japanese has no font (D-033)
# v2.0.120: After an update or a factory reset the program starts again and its process ends at once (D-032)
# v2.0.118: The scaled style, and the stored UI scaling in use before the first window (D-031)
# v2.0.116: Fusion on Linux too, as on Windows (D-030)
# v1.0.75: No display name: only the main window's title carries the program's name and version (D-017)
# v0.0.54: On Windows the Fusion style, which can draw dark windows (D-017)
# v0.0.40: The display name holds the version, so the title bar shows the name once
# v0.0.20: The fonts that come with the program are registered first (D-020)
# v0.0.19: One copy at a time: a second start brings the running copy to the front and ends (D-019)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial


def name_the_application(application: QApplication) -> None:
    """The names the system shows. No display name is given: Qt adds a display name to the title of every window, and the
    program's name and version belong in the main window's title alone (D-017). The main window sets that title itself."""
    application.setApplicationName("chrono-thumbnails")
    application.setApplicationDisplayName("")  # empty on purpose: Qt adds a display name to the title of every window
    application.setDesktopFileName("chrono-thumbnails")


def start_language(application: QApplication, code: object) -> str:
    """The chosen language in use, with Qt's own words in it, and every part of a window ready to change along (D-033). A value that
    is no language code gives US English. Returns the code in use."""
    languageswitch.install()
    language.start(code if isinstance(code, str) and language.valid_code(code) else language.DEFAULT_LANGUAGE)
    languageswitch.install_qt_translation(application, language.in_use())
    return language.in_use()


def qt_arguments(arguments: list[str]) -> list[str]:
    """What Qt is given: the program's own arguments plus -nograb, so on X11 an open dropdown, menu or pop-up never grabs the keyboard
    and mouse of the whole desktop (L-10). sys.argv itself is left as it is: the program reads its own arguments from there."""
    return [*arguments, "-nograb"]


def main() -> int:
    application = QApplication(qt_arguments(sys.argv))
    name_the_application(application)
    use_fusion(application)  # on Windows and Linux alike: the program's own light and dark (D-017, D-030)
    keep_popups_inside(application)  # every dropdown list and menu inside its own window (the owner, 3.0.134)
    if tell_running_copy(socket_name()):
        return 0  # the running Chrono Thumbnails comes to the front instead
    register_bundled_fonts()
    # Noto Sans at 10 points on every computer, the 100 % of the UI scaling; Japanese falls back on Noto Sans JP where the computer
    # has no font for it (the owner, 3.0.138; D-033)
    application.setFont(window_font(japanese_font_when_missing()))
    program = load_settings().program.values
    start_language(application, program.get("language"))  # before the first window, so every text comes in it (D-033)
    set_program_scale(usable_scale(program.get("ui_scale")))  # before the first window (D-031)
    window = MainWindow()
    single_copy = SingleCopy(socket_name(), window.come_forward, application)
    window.show()
    window.updates.start()  # the automatic check for updates; never in a test, which builds its own windows (D-032)
    result = application.exec()
    single_copy.close()
    after_the_windows()  # an update or a factory reset: start again, and end the process at once (D-032)
    return result


if __name__ == "__main__":
    sys.exit(main())
