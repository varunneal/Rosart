Extension of the open source font [Jacques Francois](https://github.com/cyrealtype/Jacques-Francois) to add accents, diacritics, and kerning.

Open [demo.html](demo.html) locally to compare Regular (400), Semibold (600), and Bold (700).

With a Python virtual environment active, install `pip install -r requirements.txt`
and run `sh scripts/build.sh` to rebuild all three weights. To regenerate Semibold and Bold
from the existing Regular fonts, run `python3 scripts/bold.py`. Both use
directional outline expansion and adjusted spacing, with Regular's kerning.
