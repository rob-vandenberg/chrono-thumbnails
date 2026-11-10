"""Starts Chrono Thumbnails."""
import sys

from PySide6.QtWidgets import QApplication

from chrono_thumbnails.ui.mainwindow import MainWindow

# --- Version ------------------------------------------------------------
__version__ = "app.py 0.0.2"

# --- Version history ----------------------------------------------------
# v0.0.2: The project is called Chrono Thumbnails
# v0.0.1: Initial


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("chrono-thumbnails")
    application.setApplicationDisplayName("Chrono Thumbnails")
    application.setDesktopFileName("chrono-thumbnails")
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
