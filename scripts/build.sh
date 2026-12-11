#!/bin/sh
set -e
cd "$(dirname "$0")/.."
rm -rf fonts
fontmake -g sources/Rosart.glyphs -o ttf --output-dir fonts/ttf
fontmake -g sources/Rosart.glyphs -o otf --output-dir fonts/otf
mkdir -p fonts/webfonts
fonttools ttLib.woff2 compress -o fonts/webfonts/Rosart-Regular.woff2 fonts/ttf/Rosart-Regular.ttf
python3 scripts/bold.py
