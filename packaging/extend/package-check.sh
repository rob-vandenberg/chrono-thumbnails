#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# package-check.sh 3.0.138

# --- Version history ----------------------------------------------------
# v3.0.138: Noto Sans, the font of every window, with its licence, is in the program (the owner)
# v2.0.124: The program's own qtfix files, Qt's words its own files lack, are in the program (D-033)
# v2.0.121: The 12 translations, Qt's own translations and Noto Sans JP with its licence are in the program (D-033)
# v2.0.120: jeepney, which installs an update, is in the program (D-032)
# v2.0.116: The program's own OK, Cancel and Close icons, light and dark, are in the installed package
# v2.0.115: The cogwheel beside the profile is in the installed package
# v2.0.114: Initial release: Noto Sans Mono, the default font of the header, and its licence are in the installed package

# Runs in every test container of build.sh, as an ordinary person, after the package is installed (G-18.7).
set -euo pipefail
FONTS=/opt/chrono-thumbnails/chrono_thumbnails/ui/fonts
for file in NotoSansMono-Regular.ttf NotoSansMono-Bold.ttf OFL-NotoSansMono.txt NotoSans-Regular.ttf NotoSans-Bold.ttf NotoSans-Italic.ttf \
        NotoSans-BoldItalic.ttf OFL-NotoSans.txt; do
    [[ -s "$FONTS/$file" ]] || { echo "package-check: $FONTS/$file is missing."; exit 1; }
done
ICONS=/opt/chrono-thumbnails/chrono_thumbnails/ui/resources/icons
for file in cogwheel.svg ok-light.svg ok-dark.svg cancel-light.svg cancel-dark.svg close-light.svg close-dark.svg; do
    [[ -s "$ICONS/$file" ]] || { echo "package-check: $ICONS/$file is missing."; exit 1; }
done
echo "package-check: Noto Sans and Noto Sans Mono with their licences, the cogwheel and the button icons are in the program folder."
grep -q -a "jeepney.io.blocking" /opt/chrono-thumbnails/chrono-thumbnails || { echo "package-check: jeepney, which installs an update, is not in the program."; exit 1; }
echo "package-check: jeepney, which installs an update, is in the program."
PROGRAM=/opt/chrono-thumbnails
TRANSLATIONS=$PROGRAM/chrono_thumbnails/translations
for code in da de en_GB es fr it nl nb pt_PT fi sv ja; do
    [[ -s "$TRANSLATIONS/$code.mo" ]] || { echo "package-check: $TRANSLATIONS/$code.mo is missing."; exit 1; }
done
for file in qt/qtbase_nb.qm qt/qtbase_pt_PT.qm qt/qtfix_da.qm qt/qtfix_es.qm qt/qtfix_fr.qm qt/qtfix_it.qm qt/qtfix_nl.qm qt/qtfix_nb.qm qt/qtfix_pt_PT.qm qt/qtfix_fi.qm qt/qtfix_ja.qm; do
    [[ -s "$TRANSLATIONS/$file" ]] || { echo "package-check: $TRANSLATIONS/$file is missing."; exit 1; }
done
for code in da de es fr it nl fi sv ja; do
    [[ -s "$PROGRAM/PySide6/Qt/translations/qtbase_$code.qm" ]] || { echo "package-check: Qt's own qtbase_$code.qm is missing."; exit 1; }
done
for file in NotoSansJP-Regular.otf NotoSansJP-Bold.otf NotoSansCJK-OFL.txt; do
    [[ -s "$FONTS/$file" ]] || { echo "package-check: $FONTS/$file is missing."; exit 1; }
done
echo "package-check: the 12 translations, Qt's own translations and Noto Sans JP with its licence are in the program folder."
