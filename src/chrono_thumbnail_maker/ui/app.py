"""Starts Chrono Thumbnail Maker."""
import sys

from PySide6.QtWidgets import QApplication

from chrono_thumbnail_maker.ui.mainwindow import MainWindow

# --- Version ------------------------------------------------------------
__version__ = "app.py 0.0.1"

# --- Version history ----------------------------------------------------
# v0.0.1: Initial


def main() -> int:
    application = QApplication(sys.argv)
    application.setApplicationName("chrono-thumbnail-maker")
    application.setApplicationDisplayName("Chrono Thumbnail Maker")
    application.setDesktopFileName("chrono-thumbnail-maker")
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
