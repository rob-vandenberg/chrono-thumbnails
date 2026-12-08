#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# package_linux.sh 1.2.87
# --- Version history ----------------------------------------------------
# v1.2.87: The file names use hyphens: chrono-thumbnails-<version>-amd64.deb, -x86_64.rpm and -x64-setup.exe (the master scripts)
# v0.0.51: Initial: the .deb and .rpm from the program folder (D-021)
#
# Makes dist/chrono-thumbnails-<version>-amd64.deb and -x86_64.rpm from the program folder that packaging/build_linux.sh
# built (it runs that first when the folder is missing or --build is given). Needs nfpm. The version is the one in
# pyproject.toml.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
VERSION="$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml | head -1)"
export VERSION

if [[ "${1:-}" == "--build" || ! -x build/linux/chrono-thumbnails.dist/chrono-thumbnails ]]; then
    packaging/build_linux.sh
fi

mkdir -p dist
nfpm package --config packaging/nfpm.yaml --packager deb --target "dist/chrono-thumbnails-${VERSION}-amd64.deb"
nfpm package --config packaging/nfpm.yaml --packager rpm --target "dist/chrono-thumbnails-${VERSION}-x86_64.rpm"
ls -lh dist/chrono-thumbnails-"${VERSION}"-*
