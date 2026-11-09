#!/usr/bin/env python3
"""build_zip.py -- rebuild Photoreal-256.zip from the contents of pack/ only.

pack.mcmeta must sit at the zip root, so the zip mirrors pack/ exactly:
nothing else (tools/, review/, *.py) may end up inside it.
"""

import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACK = os.path.join(ROOT, "pack")
OUT = os.path.join(ROOT, "Photoreal-256.zip")


def build(out=OUT):
    if not os.path.isfile(os.path.join(PACK, "pack.mcmeta")):
        raise SystemExit("pack/pack.mcmeta missing -- refusing to build")
    tmp = out + ".tmp"
    n = 0
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for dirpath, dirnames, filenames in os.walk(PACK):
            dirnames.sort()
            for f in sorted(filenames):
                full = os.path.join(dirpath, f)
                rel = os.path.relpath(full, PACK).replace(os.sep, "/")
                z.write(full, rel)
                n += 1
    os.replace(tmp, out)
    return n


if __name__ == "__main__":
    count = build(sys.argv[1] if len(sys.argv) > 1 else OUT)
    print(f"wrote {OUT}: {count} files from {PACK}")
