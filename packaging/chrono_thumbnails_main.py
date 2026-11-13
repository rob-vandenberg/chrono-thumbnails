import sys

# --- Version ------------------------------------------------------------
__version__ = "chrono_thumbnails_main.py 0.0.51"

# --- Version history ----------------------------------------------------
# v0.0.51: Initial: the start of the packaged program, which Nuitka builds into the chrono-thumbnails executable (D-021)

if __name__ == "__main__":
    from chrono_thumbnails.ui.app import main

    sys.exit(main())
