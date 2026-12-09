#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# build_in_container.sh 2.0.121
# --- Version history ----------------------------------------------------
# v2.0.121: Qt's own translations go into the program folder, so its own buttons come in the chosen language too (D-033)
# v2.0.120: jeepney in the program, which installs an update (D-032)
# v0.0.51: Initial: runs inside the builder image started by build_linux.sh (D-021)
#
# /src is the project (read only), /out receives the program folder, /cache keeps what was fetched once between builds
# (the wheels and Nuitka's own cache).
set -euo pipefail
export PIP_CACHE_DIR=/cache/pip NUITKA_CACHE_DIR=/cache/nuitka

# Only what the build needs is copied, never the whole project folder: it may hold private files.
mkdir -p /work
tar -C /src --exclude='*/__pycache__' -cf - pyproject.toml README.md LICENSE src packaging | tar -C /work -xf -
python3.14 -m venv /work/venv
# Nuitka 4.3 corrupts compiled inner functions with PySide6 and Python 3.14 (startup crash, Nuitka issue 4081); 4.2.2 is
# the last good version. Move on to a newer one only after checking that the issue is fixed.
# The Python packages come from the wheel folder /cache/wheels; only a missing one is fetched, once.
WANTED=(nuitka==4.2.2 ordered-set zstandard)
mkdir -p /cache/wheels
if ! /work/venv/bin/pip install -q --no-index --find-links /cache/wheels /work "${WANTED[@]}" 2>/dev/null; then
    /work/venv/bin/pip download -q --dest /cache/wheels "setuptools>=80"
    /work/venv/bin/pip wheel -q --wheel-dir /cache/wheels /work "${WANTED[@]}"
    rm -f /cache/wheels/chrono_thumbnails-*.whl
    /work/venv/bin/pip install -q --no-index --find-links /cache/wheels /work "${WANTED[@]}"
fi

cd /work
/work/venv/bin/python -m nuitka \
    --mode=standalone \
    --assume-yes-for-downloads \
    --enable-plugin=pyside6 \
    --include-qt-plugins=sensible \
    --include-package=chrono_thumbnails \
    --include-package-data=chrono_thumbnails \
    --include-package=jeepney \
    --include-data-files="/work/venv/lib/python3.14/site-packages/PySide6/Qt/translations/qtbase_*.qm=PySide6/Qt/translations/" \
    --include-distribution-metadata=chrono-thumbnails \
    --output-dir=/out \
    --output-filename=chrono-thumbnails \
    packaging/chrono_thumbnails_main.py
# Nuitka names the folder after the script; the packages expect chrono-thumbnails.dist.
mv /out/chrono_thumbnails_main.dist /out/chrono-thumbnails.dist
