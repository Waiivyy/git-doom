#!/bin/sh
# Downloads the Freedoom release and puts freedoom1.wad in wad/.
set -eu

VERSION=0.13.0
SHA256=3f9b264f3e3ce503b4fb7f6bdcb1f419d93c7b546f4df3e874dd878db9688f59
URL="https://github.com/freedoom/freedoom/releases/download/v$VERSION/freedoom-$VERSION.zip"

cd "$(dirname "$0")/.."
mkdir -p wad

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

echo "Fetching Freedoom $VERSION"
curl -fsSL -o "$tmp/freedoom.zip" "$URL"

if command -v sha256sum >/dev/null 2>&1; then
    sum=$(sha256sum "$tmp/freedoom.zip" | cut -d' ' -f1)
else
    sum=$(shasum -a 256 "$tmp/freedoom.zip" | cut -d' ' -f1)
fi

if [ "$sum" != "$SHA256" ]; then
    echo "checksum mismatch for freedoom-$VERSION.zip" >&2
    exit 1
fi

unzip -q -j -o "$tmp/freedoom.zip" "freedoom-$VERSION/freedoom1.wad" -d wad
echo "wad/freedoom1.wad ready"
