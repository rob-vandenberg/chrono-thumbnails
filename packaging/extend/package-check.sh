#!/usr/bin/env bash
#
# SPDX-License-Identifier: AGPL-3.0-only
#
# Chrono Thumbnails, a program that makes thumbnail sheets of video files.
# Copyright (C) 2026 Rob Vandenberg
#
# --- Version ------------------------------------------------------------
# package-check.sh 4.0.162
#
# --- Version history ----------------------------------------------------
# v4.0.162: Initial release: the desktop entry, the icon, ffmpeg, the fonts, the translations, the licences and TLS
#
# This project's own checks of an installed package. build.sh runs it in every bare test container, as an ordinary
# person, after its standard checks (the licence, the libraries, the start). Exit 0 is a pass.
set -u
P=/opt/chrono-thumbnails
need() { [ -s "$1" ] || { echo "package-check: $1 is missing."; exit 1; }; }

need /usr/share/applications/chrono-thumbnails.desktop
need /usr/share/icons/hicolor/scalable/apps/chrono-thumbnails.svg
need /usr/share/metainfo/io.github.rob_vandenberg.chrono_thumbnails.metainfo.xml
for program in ffmpeg ffprobe; do
    command -v $program >/dev/null || { echo "package-check: $program did not come along."; exit 1; }
done
for file in fonts/NotoSansJP-Regular.otf fonts/NotoSansJP-Bold.otf licences/noto-fonts/OFL-NotoSans.txt licences/noto-fonts/OFL-NotoSansMono.txt \
        licences/noto-fonts/NotoSansCJK-OFL.txt licences/roboto-mono-fonts/OFL.txt licences/zlib/zlib.txt licences/libtiff/libtiff.txt licences/libwebp/libwebp.txt \
        licences/qt/LGPL-3.0.txt; do
    need "$P/$file"
done
# Every kind of picture a profile can use: a sheet of JPEG or TIFF (PNG and BMP are Qt's own), a background of WebP
for format in jpeg tiff webp gif; do
    need $P/plugins/imageformats/libq$format.so
done
# The program carries these inside itself, with their names in 16 bits a character.
tr -d '\000' < $P/chrono-thumbnails > /tmp/program-names
for name in NotoSans-Regular.ttf NotoSans-BoldItalic.ttf NotoSansMono-Regular.ttf NotoSansMono-Bold.ttf RobotoMono-Regular.ttf cogwheel.svg \
        ui-theme-dark.json ui-theme-light.json; do
    grep -qaF "$name" /tmp/program-names || { echo "package-check: $name is not in the program."; exit 1; }
done
for code in da de en_GB es fr it nl nb pt_PT fi sv ja; do
    for kind in chrono-thumbnails chrono-cpp-library qtbase; do
        [ "$kind$code" = qtbaseen_GB ] && continue
        grep -qaF "${kind}_$code.qm" /tmp/program-names || { echo "package-check: ${kind}_$code.qm is not in the program."; exit 1; }
    done
done
# Qt's TLS plugin loads OpenSSL only when the program runs, so it is looked for on the system
need $P/plugins/tls/libqopensslbackend.so
[ -e /usr/lib/x86_64-linux-gnu/libssl.so.3 ] || [ -e /usr/lib64/libssl.so.3 ] || [ -e /lib64/libssl.so.3 ] \
    || { echo "package-check: OpenSSL is missing, so the update cannot reach GitHub."; exit 1; }
echo "package-check: ffmpeg, the fonts, the picture formats, the 12 translations, the licences and TLS are there."
