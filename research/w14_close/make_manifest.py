"""make_manifest.py -- write W14_SHA256.txt (sha256 of every delivered file + the zip)."""
import os
import hashlib
import zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
ZIP = os.path.join(BASE, "w14_close.zip")
OUT = os.path.join(BASE, "W14_SHA256.txt")

rows = []
for dirpath, dirnames, filenames in os.walk(BASE):
    dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
    for fn in sorted(filenames):
        p = os.path.join(dirpath, fn)
        if p in (OUT, ZIP):
            continue
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        rel = os.path.relpath(p, BASE).replace(os.sep, "/")
        rows.append((rel, h, os.path.getsize(p)))
rows.sort()

with open(OUT, "w", encoding="utf-8") as fh:
    for rel, h, size in rows:
        fh.write("%s  %-52s (%d bytes)\n" % (h, rel, size))
    if os.path.exists(ZIP):
        fh.write("%s  %-52s (%d bytes)\n"
                 % (hashlib.sha256(open(ZIP, "rb").read()).hexdigest(),
                    "w14_close.zip", os.path.getsize(ZIP)))
        with zipfile.ZipFile(ZIP) as z:
            bad = z.testzip()
        fh.write("\nzip integrity: %s (%d entries)\n"
                 % ("OK" if bad is None else "CORRUPT at " + str(bad),
                    len(zipfile.ZipFile(ZIP).namelist())))
print(len(rows), "files hashed ->", OUT)
