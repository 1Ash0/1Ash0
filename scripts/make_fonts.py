#!/usr/bin/env python3
"""One-off: cut static Archivo instances (OFL) from the variable font into scripts/fonts/.
Needs: npm i @fontsource-variable/archivo ; pip install fonttools brotli
Usage: python3 scripts/make_fonts.py /path/to/node_modules
"""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

nm = Path(sys.argv[1])
src = nm / "@fontsource-variable/archivo/files/archivo-latin-wdth-normal.woff2"
out = Path(__file__).resolve().parent / "fonts"
CUTS = {  # name: (wdth, wght)
    "archivo-display": (62, 700),   # name, big numerals, closer
    "archivo-title": (87, 700),     # project titles, thesis
    "archivo-body": (100, 400),     # running text
}
for name, (wdth, wght) in CUTS.items():
    f = TTFont(src)
    instantiateVariableFont(f, {"wdth": wdth, "wght": wght}, inplace=True)
    f.flavor = "woff"
    f.save(out / f"{name}.woff")
    print(name, wdth, wght)
