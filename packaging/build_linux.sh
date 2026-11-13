#!/usr/bin/env bash
# --- Version ------------------------------------------------------------
# build_linux.sh 0.0.51
# --- Version history ----------------------------------------------------
# v0.0.51: Initial: the Linux program folder, built in the Ubuntu 22.04 builder image (D-021)
#
# Builds the Linux program folder of Chrono Thumbnails (Python, Qt and the program in one folder). It is built inside an
# Ubuntu 22.04 container: a program built on an older system also runs on newer ones, not the other way round. The result
# is build/linux/chrono-thumbnails.dist/; packaging/package_linux.sh makes the .deb and .rpm from it. Needs podman.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="$ROOT/build/linux"

# The builder image is made once and kept by podman; again only when its recipe changes (its name carries a checksum).
RECIPE="$(cat "$ROOT/packaging/Containerfile.builder" "$ROOT/packaging/builder_setup.sh" | sha256sum | cut -c1-12)"
IMAGE="localhost/chrono-thumbnails-builder:$RECIPE"
if ! podman image exists "$IMAGE"; then
    echo "Making the builder image once (it downloads Ubuntu's packages and Python 3.14; later builds reuse it)..."
    podman build --tag "$IMAGE" --file "$ROOT/packaging/Containerfile.builder" "$ROOT/packaging"
fi

rm -rf "$OUT"
mkdir -p "$OUT"
podman run --rm \
    --volume "$ROOT:/src:ro,z" \
    --volume "$OUT:/out:z" \
    --volume chrono-thumbnails-build-cache:/cache \
    "$IMAGE" bash /src/packaging/build_in_container.sh
echo "Built: $OUT/chrono-thumbnails.dist"
