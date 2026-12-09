#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# update_translations.sh 2.0.124
# --- Version history ----------------------------------------------------
# v2.0.124: Also compiles the qtfix files: Qt's words its own files lack
# v2.0.121: Initial release, taken from Chrono FTP 1.0.71 (Q220, D-033); it also compiles Qt's own words for pt_PT and nb; no python-format mark
#
# Makes src/chrono_thumbnails/translations/chrono-thumbnails.pot from the code: every text marked with _(), N_() or
# ngettext(), in US English, the language the program is written in. A translator opens it in PoEdit (File, New From
# POT), saves the language as src/chrono_thumbnails/translations/<code>.po (nl.po, de.po, pt_PT.po) and PoEdit writes
# <code>.mo beside it, which the program reads. Run this script after texts changed; it also updates each .po with the
# texts that are new, so PoEdit shows them as untranslated, and compiles every .po again. Qt's own words for the two
# languages Qt has none of (translations/qt/qtbase_pt_PT.ts and qtbase_nb.ts), and the words Qt's own files lack (qtfix_*.ts), are
# compiled to .qm with pyside6-lrelease.
# Needs GNU gettext (xgettext, msgmerge, msgfmt): sudo apt install gettext.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FOLDER="$ROOT/src/chrono_thumbnails/translations"
TEMPLATE="$FOLDER/chrono-thumbnails.pot"
LRELEASE="$ROOT/.venv/bin/pyside6-lrelease"

for tool in xgettext msgmerge msgfmt; do
    command -v "$tool" >/dev/null || { echo "$tool is not installed. Install GNU gettext with: sudo apt install gettext" >&2; exit 1; }
done
mkdir -p "$FOLDER"
cd "$ROOT/src"
find chrono_thumbnails -name '*.py' | LC_ALL=C sort | xgettext --language=Python --from-code=UTF-8 --keyword=_ --keyword=N_ \
    --keyword=ngettext:1,2 --add-comments=Translators: --sort-by-file --package-name="Chrono Thumbnails" \
    --msgid-bugs-address="https://github.com/rob-vandenberg/chrono-thumbnails/issues" --output="$TEMPLATE" --files-from=-
sed -i -e 's/^"Content-Type: text\/plain; charset=CHARSET\\n"$/"Content-Type: text\/plain; charset=UTF-8\\n"/' \
    -e '1s/.*/# Chrono Thumbnails: every text of the program in US English, the base of every translation./' \
    -e "2s/.*/# Copyright (C) $(date +%Y) Rob Vandenberg/" \
    -e '/^#, python-format$/d' -e 's/^#, python-format, /#, /' -e 's/^#, \(.*\), python-format$/#, \1/' "$TEMPLATE"
# The program fills its texts in with {fields} only, never with %: a % in a text ("% empty", Qt's "%p%") is no Python format, so
# xgettext's python-format mark is taken off, or msgfmt would refuse a translation that moves the %.
echo "Made $TEMPLATE with $(grep -c '^msgid "' "$TEMPLATE") texts."
shopt -s nullglob
for po in "$FOLDER"/*.po; do
    msgmerge --quiet --update --backup=none "$po" "$TEMPLATE"
    msgfmt --check --output-file="${po%.po}.mo" "$po"
    echo "Compiled $(basename "${po%.po}.mo")."
done
for ts in "$FOLDER"/qt/*.ts; do
    "$LRELEASE" -silent "$ts" -qm "${ts%.ts}.qm"
    echo "Compiled qt/$(basename "${ts%.ts}.qm")."
done
