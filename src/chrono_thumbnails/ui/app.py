"""Starts Chrono Thumbnails."""
import sys

from PySide6.QtWidgets import QApplication

from chrono_thumbnails.ui.bundledfonts import register_bundled_fonts
from chrono_thumbnails.ui.colours import use_fusion_on_windows
from chrono_thumbnails.ui.mainwindow import MainWindow, program_title
from chrono_thumbnails.ui.singlecopy import SingleCopy, socket_name, tell_running_copy

# --- Version ------------------------------------------------------------
__version__ = "app.py 0.0.54"

# --- Version history ----------------------------------------------------
# v0.0.54: On Windows the Fusion style, which can draw dark windows (D-017)
# v0.0.40: The display name holds the version, so the title bar shows the name once
# v0.0.20: The fonts that come with the program are registered first (D-020)
# v0.0.19: One copy at a time: a second start brings the running copy to the front and ends (D-019)
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial


def name_the_application(application: QApplication) -> None:
    """The names the system shows. The display name holds the version: the system adds the display name to every window title
    that does not end with it, so the main window, whose title is the same, shows "Chrono Thumbnails 0.0.40" only once."""
    application.setApplicationName("chrono-thumbnails")
    application.setApplicationDisplayName(program_title())
    application.setDesktopFileName("chrono-thumbnails")


def main() -> int:
    application = QApplication(sys.argv)
    name_the_application(application)
    use_fusion_on_windows(application)  # the Windows style draws only light (D-017)
    if tell_running_copy(socket_name()):
        return 0  # the running Chrono Thumbnails comes to the front instead
    register_bundled_fonts()
    window = MainWindow()
    single_copy = SingleCopy(socket_name(), window.come_forward, application)
    window.show()
    result = application.exec()
    single_copy.close()
    return result


if __name__ == "__main__":
    sys.exit(main())
