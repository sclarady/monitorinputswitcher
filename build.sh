#!/bin/sh
# Makes the ZIP people download. Needs zip.
set -eu
cd -- "$(dirname -- "$0")"
folder=$(mktemp -d)
trap 'rm -r "$folder"' EXIT
mkdir -p "$folder/Monitor-Input-Switcher" docs/downloads
cp LICENSE README.txt install.sh monitor-input-switcher.py update_now.py updates.py "$folder/Monitor-Input-Switcher/"
rm -f docs/downloads/monitor-input-switcher.zip
(cd "$folder" && zip -qr - Monitor-Input-Switcher) > docs/downloads/monitor-input-switcher.zip
